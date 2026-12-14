from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse

from rich.console import Console
from rich.table import Table

from launchlens.benchmark import BenchmarkResult
from launchlens.schemas import GeneratedArtifact

console = Console()


def emit_json(value: object) -> None:
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    elif isinstance(value, list):
        value = [
            item.to_dict() if hasattr(item, "to_dict") else item for item in value
        ]
    print(json.dumps(value, indent=2, default=str))


def show_artifact(artifact: GeneratedArtifact) -> None:
    """Print the artifact as plain text — no box, no wrapping, no limit."""
    console.print(
        f"[bold cyan]{artifact.artifact_type.upper()} — {artifact.source}"
        "[/bold cyan]\n"
    )
    print(artifact.content)
    print()
    console.print(
        f"[dim]Files: {artifact.files_analyzed} | "
        f"Lines: {artifact.lines_analyzed} | "
        f"Time: {artifact.elapsed_ms:.2f} ms[/dim]"
    )


def _sanitize_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-")
    return cleaned or "project"


def project_name_from_source(source: str) -> str:
    """Derive a clean project name from a GitHub URL or local path."""
    parsed = urlparse(source.strip())
    if parsed.netloc == "github.com":
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 2:
            return _sanitize_name(parts[1].removesuffix(".git"))
    path = Path(source).expanduser()
    name = path.resolve().name if path.exists() else path.name
    return _sanitize_name(name or source)


def artifact_filename(artifact: GeneratedArtifact) -> str:
    """Build a descriptive filename, e.g. PromptPilot-architecture-2026-11-29.md."""
    name = project_name_from_source(artifact.source)
    date = artifact.created_at.strftime("%Y-%m-%d")
    return f"{name}-{artifact.artifact_type}-{date}.md"


def save_artifact(
    artifact: GeneratedArtifact, output: Path | None = None
) -> Path:
    """Save the artifact to disk. Defaults to ~/Downloads with a good name."""
    if output is None:
        from launchlens.extras import downloads_dir

        target = downloads_dir() / artifact_filename(artifact)
    else:
        target = Path(output).expanduser()
        if target.is_dir():
            target = target / artifact_filename(artifact)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(artifact.content + "\n", encoding="utf-8")
    return target


def show_benchmark(results: list[BenchmarkResult]) -> None:
    table = Table(title="LaunchLens model benchmark")
    for column in ("Model", "Success", "Average", "Median", "P95"):
        table.add_column(column)
    for item in results:
        table.add_row(
            item.model,
            f"{item.successful}/{item.rounds}",
            f"{item.average_ms:.2f} ms",
            f"{item.median_ms:.2f} ms",
            f"{item.p95_ms:.2f} ms",
        )
    console.print(table)
