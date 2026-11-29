from __future__ import annotations

from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from launchlens.constants import (
    DEFAULT_MAX_CONTEXT_CHARS,
    DEFAULT_MAX_FILE_CHARS,
    DEFAULT_MODEL,
    DEFAULT_TIMEOUT,
    MAX_FILE_CONTEXT_CHARS,
    MAX_PROMPT_CHARS,
    MAX_SNAPSHOT_FILES,
)


class ProjectFile(BaseModel):
    path: str = Field(min_length=1)
    extension: str
    lines: int = Field(ge=0)
    size_bytes: int = Field(ge=0)
    content: str = Field(min_length=1)
    truncated: bool = False


_SOURCE_PREFIXES = (
    "src/",
    "app/",
    "lib/",
    "pkg/",
    "internal/",
    "cmd/",
    "core/",
)
_DOCUMENT_NAMES = frozenset({"readme", "readme.md", "readme.rst", "readme.txt"})
_MANIFEST_NAMES = frozenset({
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    "package.json",
    "go.mod",
    "cargo.toml",
    "pom.xml",
    "build.gradle",
    "makefile",
    "dockerfile",
})
_KEY_FILE_ORDER = (
    "main.py",
    "app.py",
    "cli.py",
    "api.py",
    "services.py",
    "service.py",
    "core.py",
    "models.py",
    "schemas.py",
    "client.py",
    "clients.py",
    "config.py",
    "settings.py",
    "ui.py",
    "routes.py",
    "handlers.py",
    "workers.py",
    "utils.py",
    "benchmark.py",
    "async_client.py",
)


def _context_rank(item: ProjectFile) -> tuple[int, int, str]:
    path = item.path.lower()
    name = PurePosixPath(path).name
    if name in _DOCUMENT_NAMES:
        return (0, 0, path)
    if path.startswith(_SOURCE_PREFIXES):
        if name in _KEY_FILE_ORDER:
            return (1, _KEY_FILE_ORDER.index(name), path)
        return (3, 0, path)
    if name in _MANIFEST_NAMES:
        return (2, 0, path)
    if path.startswith(("tests/", "test/")):
        return (5, 0, path)
    if path.startswith((".github/", "scripts/", "docs/", "examples/")):
        return (6, 0, path)
    return (4, 0, path)


class ProjectSnapshot(BaseModel):
    source: str
    project_name: str
    files: list[ProjectFile] = Field(min_length=1, max_length=MAX_SNAPSHOT_FILES)
    languages: dict[str, int]
    total_lines: int = Field(ge=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def render_context(
        self, max_chars: int = DEFAULT_MAX_CONTEXT_CHARS
    ) -> str:
        """Build a bounded, code-first context for the model."""
        language_text = ", ".join(
            f"{key}: {value}" for key, value in self.languages.items()
        )
        header = (
            f"Project: {self.project_name}\n"
            f"Languages: {language_text}\n"
            f"Total lines: {self.total_lines}"
        )
        if max_chars <= len(header):
            return header[:max_chars]

        sections = [header]
        used = len(header)
        omitted = 0

        for item in sorted(self.files, key=_context_rank):
            prefix = f"\n--- {item.path} ---\n"
            available = max_chars - used - len(prefix) - 120
            if available < 200:
                omitted += 1
                continue

            content = item.content[
                : min(len(item.content), MAX_FILE_CONTEXT_CHARS, available)
            ]
            section = prefix + content
            if len(content) < len(item.content):
                marker = (
                    f"\n[... {len(item.content) - len(content)} "
                    "characters omitted ...]"
                )
                if len(section) + len(marker) <= max_chars - used:
                    section += marker
            sections.append(section)
            used += len(section)

        if omitted:
            note = f"\n\n[Context budget reached: {omitted} files omitted.]"
            if used + len(note) <= max_chars:
                sections.append(note)

        return "".join(sections)

    @property
    def context(self) -> str:
        return self.render_context()


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=MAX_PROMPT_CHARS)

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("content cannot be blank")
        return value


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str = Field(default=DEFAULT_MODEL, min_length=2)
    messages: list[ChatMessage] = Field(min_length=1)
    temperature: float = Field(default=0.2, ge=0, le=2)
    max_completion_tokens: int = Field(default=1200, gt=0, le=8192)
    stream: bool = False


class ChoiceMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    role: str
    content: str


class Choice(BaseModel):
    model_config = ConfigDict(extra="ignore")

    index: int = 0
    message: ChoiceMessage
    finish_reason: str | None = None


class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    model: str
    choices: list[Choice] = Field(min_length=1)

    @property
    def text(self) -> str:
        return self.choices[0].message.content.strip()


class AppConfig(BaseModel):
    api_key: str | None = None
    github_token: str | None = None
    model: str = DEFAULT_MODEL
    timeout_seconds: float = Field(default=DEFAULT_TIMEOUT, gt=0, le=300)
    max_file_chars: int = Field(
        default=DEFAULT_MAX_FILE_CHARS, ge=500, le=100_000
    )
    max_context_chars: int = Field(
        default=DEFAULT_MAX_CONTEXT_CHARS, ge=1_000, le=MAX_PROMPT_CHARS
    )


class GeneratedArtifact(BaseModel):
    artifact_type: str
    source: str
    model: str
    content: str
    files_analyzed: int = Field(ge=0)
    lines_analyzed: int = Field(ge=0)
    elapsed_ms: float = Field(ge=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
