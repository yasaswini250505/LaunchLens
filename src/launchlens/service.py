from __future__ import annotations

from collections.abc import Callable
from time import perf_counter

from launchlens.benchmark import BenchmarkResult, BenchmarkRunner
from launchlens.client import GroqClient
from launchlens.config import ConfigStore
from launchlens.errors import ConfigurationError
from launchlens.extras import project_stats
from launchlens.prompts import ArtifactKind, build_prompt
from launchlens.schemas import ChatMessage, GeneratedArtifact, ProjectSnapshot
from launchlens.scanner import ProjectScanner
from launchlens.sources import ResolvedSource, SourceResolver


class LaunchLensService:
    def __init__(self, config_store: ConfigStore | None = None) -> None:
        self.config_store = config_store or ConfigStore()
        self.config = self.config_store.load()

    def resolve_and_scan(
        self, source: str, ref: str | None = None
    ) -> tuple[ResolvedSource, ProjectSnapshot]:
        resolved = SourceResolver(self.config_store.github_token()).resolve(
            source, ref
        )
        try:
            snapshot = ProjectScanner(self.config.max_file_chars).scan(
                resolved.root, resolved.display_name
            )
            return resolved, snapshot
        except Exception:
            resolved.cleanup()
            raise

    def _client(self, model: str | None = None, max_tokens: int | None = None) -> GroqClient:
        key = self.config_store.api_key()
        if not key or not key.strip():
            raise ConfigurationError(
                "Set GROQ_API_KEY or run launchlens set-key."
            )
        return GroqClient(
            key, model or self.config.model, self.config.timeout_seconds,
            max_tokens=max_tokens,
        )

    def generate(
        self,
        source: str,
        kind: ArtifactKind,
        model: str | None = None,
        ref: str | None = None,
        max_tokens: int | None = None,
    ) -> GeneratedArtifact:
        resolved, snapshot = self.resolve_and_scan(source, ref)
        started = perf_counter()
        try:
            context = snapshot.render_context(self.config.max_context_chars)
            with self._client(model, max_tokens) as client:
                response = client.complete(
                    build_prompt(kind, context, self.config.max_context_chars),
                    max_tokens=max_tokens,
                )
            return GeneratedArtifact(
                artifact_type=kind,
                source=source,
                model=response.model,
                content=response.text,
                files_analyzed=len(snapshot.files),
                lines_analyzed=snapshot.total_lines,
                elapsed_ms=(perf_counter() - started) * 1000,
            )
        finally:
            resolved.cleanup()

    def stream_generate(
        self,
        source: str,
        kind: ArtifactKind,
        on_token: Callable[[str], None] | None = None,
        model: str | None = None,
        ref: str | None = None,
        max_tokens: int | None = None,
    ) -> GeneratedArtifact:
        resolved, snapshot = self.resolve_and_scan(source, ref)
        started = perf_counter()
        try:
            context = snapshot.render_context(self.config.max_context_chars)
            with self._client(model, max_tokens) as client:
                text = client.stream(
                    build_prompt(kind, context, self.config.max_context_chars),
                    on_token=on_token,
                    max_tokens=max_tokens,
                )
            return GeneratedArtifact(
                artifact_type=kind,
                source=source,
                model=model or self.config.model,
                content=text,
                files_analyzed=len(snapshot.files),
                lines_analyzed=snapshot.total_lines,
                elapsed_ms=(perf_counter() - started) * 1000,
            )
        finally:
            resolved.cleanup()

    def benchmark(
        self,
        source: str,
        kind: ArtifactKind,
        models: list[str],
        rounds: int,
        ref: str | None = None,
    ) -> list[BenchmarkResult]:
        resolved, snapshot = self.resolve_and_scan(source, ref)
        try:
            key = self.config_store.api_key()
            if not key or not key.strip():
                raise ConfigurationError(
                    "Set GROQ_API_KEY before benchmarking."
                )
            context = snapshot.render_context(self.config.max_context_chars)
            prompt = build_prompt(kind, context, self.config.max_context_chars)
            runner = BenchmarkRunner(
                lambda model: GroqClient(
                    key, model, self.config.timeout_seconds
                )
            )
            return runner.run(models, prompt, rounds)
        finally:
            resolved.cleanup()

    def stats(self, source: str, ref: str | None = None) -> dict[str, object]:
        """Resolve, scan, and return extended project statistics."""
        resolved, snapshot = self.resolve_and_scan(source, ref)
        try:
            return project_stats(snapshot)
        finally:
            resolved.cleanup()

    def chat(
        self,
        source: str,
        model: str | None = None,
        ref: str | None = None,
        max_tokens: int | None = None,
    ) -> None:
        """Interactive Q&A about a project (keeps conversation history)."""
        resolved, snapshot = self.resolve_and_scan(source, ref)
        context = snapshot.render_context(self.config.max_context_chars)
        system_prompt = (
            "You are LaunchLens, a senior engineer helping the user understand "
            "their project. Answer ONLY from the project snapshot below. "
            "If something is not in the snapshot, say you don't have enough "
            "information. Be concise and technical.\n\n"
            f"Project snapshot:\n{context}"
        )
        messages: list[ChatMessage] = [
            ChatMessage(role="system", content=system_prompt)
        ]
        print(
            f"[LaunchLens chat] {snapshot.project_name}\n"
            "Type your question, or :q to quit.\n"
        )
        try:
            while True:
                try:
                    user_input = input("You: ").strip()
                except EOFError:
                    print()
                    break
                if not user_input:
                    continue
                if user_input in (":q", ":quit", "exit"):
                    break
                messages.append(
                    ChatMessage(role="user", content=user_input)
                )
                # Trim history to stay within the prompt limit.
                budget = max(0, self.config.max_context_chars - 2000)
                while len(messages) > 2 and sum(
                    len(m.content) for m in messages
                ) > budget:
                    messages.pop(1)
                with self._client(model) as client:
                    response = client.chat(messages, max_tokens=max_tokens)
                answer = response.text
                print(f"\nLaunchLens: {answer}\n")
                messages.append(
                    ChatMessage(role="assistant", content=answer)
                )
        finally:
            resolved.cleanup()
