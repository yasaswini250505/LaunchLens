from __future__ import annotations

from pathlib import Path
from typing import cast

import typer
from pydantic import ValidationError
from rich import print as rprint

from launchlens.errors import LaunchLensError
from launchlens.extras import (
    clean_saved_artifacts,
    downloads_dir,
    export_html,
    list_saved_artifacts,
    open_file,
)
from launchlens.prompts import ARTIFACT_KINDS, ArtifactKind
from launchlens.service import LaunchLensService
from launchlens.ui import (
    artifact_filename,
    console,
    emit_json,
    project_name_from_source,
    save_artifact,
    show_artifact,
    show_benchmark,
)

app = typer.Typer(
    name="launchlens",
    help="Turn a project into a portfolio story.",
    no_args_is_help=True,
)


@app.callback()
def root(
    ctx: typer.Context,
    json_output: bool = typer.Option(
        False, "--json", help="Emit one JSON document."
    ),
) -> None:
    ctx.ensure_object(dict)
    ctx.obj["json"] = json_output


def is_json(ctx: typer.Context) -> bool:
    return bool(ctx.obj and ctx.obj.get("json"))


def handle_error(ctx: typer.Context, error: Exception) -> None:
    if is_json(ctx):
        emit_json({"error": str(error), "type": type(error).__name__})
    else:
        console.print(f"[bold red]Error:[/bold red] {error}")
    raise typer.Exit(code=1) from error


def validate_kind(kind: str) -> ArtifactKind:
    normalized = kind.strip().lower()
    if normalized not in ARTIFACT_KINDS:
        allowed = ", ".join(sorted(ARTIFACT_KINDS))
        raise typer.BadParameter(
            f"unsupported artifact kind '{kind}'. Choose one of: {allowed}"
        )
    return cast(ArtifactKind, normalized)


# ── inspect ────────────────────────────────────────────────────────────────

@app.command()
def inspect(
    ctx: typer.Context,
    source: str = typer.Argument(...),
    ref: str | None = typer.Option(None, "--ref"),
) -> None:
    """Inspect a local folder or GitHub repository without calling Groq."""
    try:
        resolved, snapshot = LaunchLensService().resolve_and_scan(source, ref)
        try:
            payload = {
                "source": source,
                "project_name": snapshot.project_name,
                "files": len(snapshot.files),
                "lines": snapshot.total_lines,
                "languages": snapshot.languages,
                "file_paths": [item.path for item in snapshot.files],
                "truncated_files": [
                    item.path for item in snapshot.files if item.truncated
                ],
            }
            if is_json(ctx):
                emit_json(payload)
            else:
                console.print(payload)
        finally:
            resolved.cleanup()
    except (LaunchLensError, ValidationError) as error:
        handle_error(ctx, error)


# ── generate ───────────────────────────────────────────────────────────────

@app.command()
def generate(
    ctx: typer.Context,
    kind: str = typer.Argument(
        ..., help="readme, pitch, resume, interview, roadmap, architecture, changelog, contributing, deploy, testing, api"
    ),
    source: str = typer.Argument(...),
    ref: str | None = typer.Option(None, "--ref"),
    model: str | None = typer.Option(None, "--model", "-m"),
    stream: bool = typer.Option(False, "--stream/--no-stream"),
    output: Path | None = typer.Option(
        None, "--output", "-o", help="Save to this file or directory."
    ),
    no_save: bool = typer.Option(
        False, "--no-save", help="Do not auto-save to ~/Downloads."
    ),
    max_tokens: int = typer.Option(
        None, "--max-tokens", "-t", help="Max completion tokens (default 4096)."
    ),
) -> None:
    """Generate a portfolio artifact from a local folder or GitHub URL."""
    artifact_kind = validate_kind(kind)
    try:
        service = LaunchLensService()
        if stream:
            if is_json(ctx):
                artifact = service.stream_generate(
                    source, artifact_kind, model=model, ref=ref
                )
            else:
                console.print(
                    f"[bold cyan]Streaming {artifact_kind} for {source}"
                    "[/bold cyan]\n"
                )
                print("LaunchLens: ", end="", flush=True)
                artifact = service.stream_generate(
                    source,
                    artifact_kind,
                    on_token=lambda token: print(token, end="", flush=True),
                    model=model,
                    ref=ref,
                )
                print("\n")
        else:
            artifact = service.generate(
                source, artifact_kind, model=model, ref=ref, max_tokens=max_tokens
            )

        if is_json(ctx):
            emit_json(artifact)
        else:
            if not stream:
                show_artifact(artifact)
            if not no_save:
                saved = save_artifact(artifact, output)
                console.print(f"[green]Saved → {saved}[/green]")
    except (LaunchLensError, ValidationError) as error:
        handle_error(ctx, error)


# ── export ─────────────────────────────────────────────────────────────────

@app.command()
def export(
    ctx: typer.Context,
    kind: str = typer.Argument(
        ..., help="readme, pitch, resume, interview, roadmap, architecture, changelog, contributing, deploy, testing, api"
    ),
    source: str = typer.Argument(...),
    ref: str | None = typer.Option(None, "--ref"),
    model: str | None = typer.Option(None, "--model", "-m"),
    output: Path | None = typer.Option(
        None, "--output", "-o", help="Save HTML to this file or directory."
    ),
    no_save: bool = typer.Option(
        False, "--no-save", help="Do not save; print HTML to stdout."
    ),
) -> None:
    """Generate an artifact and export it as styled HTML."""
    artifact_kind = validate_kind(kind)
    try:
        service = LaunchLensService()
        artifact = service.generate(
            source, artifact_kind, model=model, ref=ref
        )
        if is_json(ctx):
            emit_json(artifact)
        else:
            saved = export_html(artifact, output)
            if not no_save:
                console.print(f"[green]Exported → {saved}[/green]")
            else:
                print(saved.read_text(encoding="utf-8"))
    except (LaunchLensError, ValidationError) as error:
        handle_error(ctx, error)


# ── stats ──────────────────────────────────────────────────────────────────

@app.command()
def stats(
    ctx: typer.Context,
    source: str = typer.Argument(...),
    ref: str | None = typer.Option(None, "--ref"),
) -> None:
    """Show extended project statistics (files, lines, languages, CI, tests…)."""
    try:
        report = LaunchLensService().stats(source, ref)
        if is_json(ctx):
            emit_json(report)
        else:
            _print_stats(report)
    except (LaunchLensError, ValidationError) as error:
        handle_error(ctx, error)


def _print_stats(report: dict[str, object]) -> None:
    console.print(f"[bold cyan]{report.get('project')}[/bold cyan]\n")
    console.print(
        f"Files: {report.get('total_files')} | "
        f"Lines: {report.get('total_lines')} | "
        f"Bytes: {report.get('total_bytes')}"
    )
    by_lang = report.get("by_language", {})
    if by_lang:
        console.print("\n[bold]By language:[/bold]")
        for lang, info in sorted(by_lang.items(), key=lambda kv: -kv[1]["lines"]):
            console.print(
                f"  {lang}: {info['files']} files, "
                f"{info['lines']} lines, {info['bytes']} bytes"
            )
    checks = [
        ("Has tests", report.get("has_tests")),
        ("Has README", report.get("has_readme")),
        ("Has Dockerfile", report.get("has_dockerfile")),
        ("Has CI", report.get("has_ci")),
        ("Has LICENSE", report.get("has_license")),
    ]
    if any(v for _, v in checks):
        console.print("\n[bold]Project features:[/bold]")
        for name, present in checks:
            status = "✓" if present else "✗"
            console.print(f"  {status} {name}")
    if report.get("truncated_files"):
        console.print(f"\n[dim]Truncated files ({len(report['truncated_files'])}):[/dim]")
        for path in report["truncated_files"][:10]:
            console.print(f"  - {path}")


# ── list / ls ──────────────────────────────────────────────────────────────

@app.command("list")
def list_artifacts(
    ctx: typer.Context,
    limit: int = typer.Option(20, "--limit", "-n", help="Max number to show."),
) -> None:
    """List saved artifacts in ~/Downloads, newest first."""
    try:
        files = list_saved_artifacts()
        if is_json(ctx):
            emit_json(
                [
                    {
                        "path": str(f),
                        "name": f.name,
                        "size": f.stat().st_size,
                        "modified": f.stat().st_mtime,
                    }
                    for f in files[:limit]
                ]
            )
        else:
            if not files:
                console.print("[dim]No saved artifacts found.[/dim]")
                return
            console.print(
                f"[bold cyan]Saved artifacts[/bold cyan] "
                f"(showing {min(len(files), limit)} of {len(files)})\n"
            )
            for f in files[:limit]:
                kind = f.name.split("-")[-2] if "-" in f.name else "?"
                console.print(f"  {f.name}  [dim]({kind}, {f.stat().st_size} bytes)[/dim]")
    except Exception as error:
        handle_error(ctx, error)


@app.command("ls")
def ls_artifacts(
    ctx: typer.Context,
    limit: int = typer.Option(20, "--limit", "-n"),
) -> None:
    """Alias for `list`."""
    list_artifacts(ctx, limit=limit)


# ── open ───────────────────────────────────────────────────────────────────

@app.command()
def open_artifact(
    name: str = typer.Argument(..., help="Artifact filename (e.g. PromptPilot-readme-2026-11-29.md)."),
) -> None:
    """Open a saved artifact with the default application."""
    try:
        downloads = downloads_dir()
        target = downloads / name
        if not target.is_file():
            # Fall back to fuzzy match
            matches = [
                f for f in list_saved_artifacts() if f.name == name or name in f.name
            ]
            if len(matches) == 1:
                target = matches[0]
            elif len(matches) > 1:
                raise LaunchLensError(
                    f"Multiple matches for '{name}': "
                    + ", ".join(m.name for m in matches)
                )
            else:
                raise LaunchLensError(f"Artifact not found: {name}")
        open_file(target)
        console.print(f"[green]Opened → {target}[/green]")
    except LaunchLensError as error:
        handle_error(ctx, error)
    except Exception as error:
        handle_error(ctx, error)


# ── clean ──────────────────────────────────────────────────────────────────

@app.command()
def clean(
    days: int = typer.Option(30, "--days", "-d", help="Remove artifacts older than N days."),
    dry_run: bool = typer.Option(False, "--dry-run", help="List what would be removed without deleting."),
) -> None:
    """Remove old saved artifacts from ~/Downloads."""
    try:
        removed = clean_saved_artifacts(days=days, dry_run=dry_run)
        action = "Would remove" if dry_run else "Removed"
        console.print(f"[cyan]{action}[/cyan] {len(removed)} artifact(s) older than {days} days.")
        for f in removed:
            console.print(f"  {f}")
    except Exception as error:
        handle_error(ctx, error)


# ── config ─────────────────────────────────────────────────────────────────

@app.command()
def config() -> None:
    """Show current LaunchLens configuration (secrets masked)."""
    try:
        cfg = LaunchLensService().config
        key = cfg.api_key or ""
        masked = (key[:4] + "…" + key[-4:]) if len(key) > 8 else "***"
        lines = [
            f"model: {cfg.model}",
            f"timeout_seconds: {cfg.timeout_seconds}",
            f"max_file_chars: {cfg.max_file_chars}",
            f"max_context_chars: {cfg.max_context_chars}",
            f"api_key: {masked}",
        ]
        console.print("\n".join(lines))
    except (LaunchLensError, ValidationError) as error:
        handle_error(ctx, error)


# ── models ─────────────────────────────────────────────────────────────────

@app.command()
def models(
    ctx: typer.Context,
) -> None:
    """List available Groq models."""
    try:
        service = LaunchLensService()
        with service._client() as client:
            model_ids = client.list_models()
        if is_json(ctx):
            emit_json(model_ids)
        else:
            console.print(f"[bold cyan]Groq models ({len(model_ids)})[/bold cyan]\n")
            for m in model_ids:
                console.print(f"  {m}")
    except (LaunchLensError, ValidationError) as error:
        handle_error(ctx, error)


# ── chat ───────────────────────────────────────────────────────────────────

@app.command()
def chat(
    ctx: typer.Context,
    source: str = typer.Argument(...),
    ref: str | None = typer.Option(None, "--ref"),
    model: str | None = typer.Option(None, "--model", "-m"),
    max_tokens: int = typer.Option(
        None, "--max-tokens", "-t", help="Max completion tokens (default 4096)."
    ),
) -> None:
    """Interactive Q&A about a project (keeps conversation history)."""
    try:
        LaunchLensService().chat(source, model=model, ref=ref, max_tokens=max_tokens)
    except (LaunchLensError, ValidationError) as error:
        handle_error(ctx, error)


# ── benchmark ──────────────────────────────────────────────────────────────

@app.command()
def benchmark(
    ctx: typer.Context,
    source: str = typer.Argument(...),
    kind: str = typer.Option("pitch", "--kind"),
    models: list[str] = typer.Option(..., "--model", "-m"),
    rounds: int = typer.Option(3, "--rounds", min=1, max=20),
    ref: str | None = typer.Option(None, "--ref"),
) -> None:
    """Compare model latency for the same project artifact prompt."""
    artifact_kind = validate_kind(kind)
    try:
        results = LaunchLensService().benchmark(
            source, artifact_kind, models, rounds, ref
        )
        if is_json(ctx):
            emit_json(results)
        else:
            show_benchmark(results)
    except (LaunchLensError, ValidationError, ValueError) as error:
        handle_error(ctx, error)


# ── set-key ────────────────────────────────────────────────────────────────

@app.command("set-key")
def set_key(
    api_key: str | None = typer.Option(None, prompt=True, hide_input=True),
) -> None:
    """Save a Groq API key in the local LaunchLens configuration."""
    if not api_key or not api_key.strip():
        raise typer.BadParameter("API key is required")
    service = LaunchLensService()
    service.config.api_key = api_key.strip()
    service.config_store.save(service.config)
    console.print("[green]Groq key saved locally.[/green]")


# ── set-model ──────────────────────────────────────────────────────────────

@app.command("set-model")
def set_model(model: str = typer.Argument(...)) -> None:
    """Set the default Groq model."""
    service = LaunchLensService()
    service.config.model = model.strip()
    service.config_store.save(service.config)
    console.print(f"[green]Default model set to {model}.[/green]")


# ── Short aliases ──────────────────────────────────────────────────────────

app.command("insp")(inspect)
app.command("gen")(generate)
app.command("bench")(benchmark)
app.command("open")(open_artifact)
app.command("ls")(list_artifacts)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
