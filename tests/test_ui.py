from datetime import datetime, timezone
from pathlib import Path

from launchlens.schemas import GeneratedArtifact
from launchlens.ui import (
    artifact_filename,
    project_name_from_source,
    save_artifact,
)


def _artifact(**overrides) -> GeneratedArtifact:
    base = {
        "artifact_type": "architecture",
        "source": "https://github.com/trinay126/PromptPilot",
        "model": "test-model",
        "content": "# Architecture\n\nSome text.",
        "files_analyzed": 43,
        "lines_analyzed": 7766,
        "elapsed_ms": 2057.77,
        "created_at": datetime(2026, 11, 29, 14, 30, tzinfo=timezone.utc),
    }
    base.update(overrides)
    return GeneratedArtifact(**base)


def test_project_name_from_github_url() -> None:
    assert (
        project_name_from_source("https://github.com/trinay126/PromptPilot")
        == "PromptPilot"
    )
    assert (
        project_name_from_source("https://github.com/trinay126/PromptPilot.git")
        == "PromptPilot"
    )
    assert (
        project_name_from_source(
            "https://github.com/trinay126/PromptPilot/tree/main"
        )
        == "PromptPilot"
    )


def test_project_name_from_local_path(tmp_path: Path) -> None:
    assert project_name_from_source(str(tmp_path)) == tmp_path.name


def test_artifact_filename_is_descriptive() -> None:
    name = artifact_filename(_artifact())
    assert name == "PromptPilot-architecture-2026-11-29.md"


def test_save_artifact_to_default_downloads(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    artifact = _artifact()

    saved = save_artifact(artifact)

    assert saved == tmp_path / "Downloads" / "PromptPilot-architecture-2026-11-29.md"
    assert saved.exists()
    assert "Some text." in saved.read_text(encoding="utf-8")


def test_save_artifact_to_custom_file(tmp_path: Path) -> None:
    target = tmp_path / "custom" / "out.md"
    artifact = _artifact()

    saved = save_artifact(artifact, target)

    assert saved == target
    assert saved.read_text(encoding="utf-8").startswith("# Architecture")


def test_save_artifact_to_custom_directory(tmp_path: Path) -> None:
    artifact = _artifact()

    saved = save_artifact(artifact, tmp_path)

    assert saved == tmp_path / "PromptPilot-architecture-2026-11-29.md"
    assert saved.exists()
