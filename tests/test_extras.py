import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from launchlens.extras import (
    clean_saved_artifacts,
    export_html,
    list_saved_artifacts,
    project_stats,
)
from launchlens.schemas import GeneratedArtifact, ProjectFile, ProjectSnapshot


def _snapshot() -> ProjectSnapshot:
    files = [
        ProjectFile(
            path="src/main.py",
            extension=".py",
            lines=10,
            size_bytes=300,
            content="print('hi')",
            truncated=False,
        ),
        ProjectFile(
            path="tests/test_main.py",
            extension=".py",
            lines=5,
            size_bytes=120,
            content="def test(): pass",
            truncated=False,
        ),
        ProjectFile(
            path="README.md",
            extension=".md",
            lines=3,
            size_bytes=80,
            content="# Demo",
            truncated=False,
        ),
        ProjectFile(
            path=".github/workflows/ci.yml",
            extension=".yml",
            lines=8,
            size_bytes=200,
            content="name: ci",
            truncated=False,
        ),
        ProjectFile(
            path="Dockerfile",
            extension="dockerfile",
            lines=4,
            size_bytes=90,
            content="FROM python:3.11",
            truncated=True,
        ),
    ]
    return ProjectSnapshot(
        source="https://github.com/user/demo",
        project_name="demo",
        files=files,
        languages={".py": 2, ".md": 1, ".yml": 1, "dockerfile": 1},
        total_lines=30,
    )


def test_project_stats_counts() -> None:
    stats = project_stats(_snapshot())
    assert stats["total_files"] == 5
    assert stats["total_lines"] == 30
    assert stats["has_tests"] is True
    assert stats["has_readme"] is True
    assert stats["has_ci"] is True
    assert stats["has_dockerfile"] is True
    assert stats["has_license"] is False
    assert len(stats["truncated_files"]) == 1
    assert stats["truncated_files"][0] == "Dockerfile"


def test_list_saved_artifacts(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("a")
    (tmp_path / "b.md").write_text("b")
    (tmp_path / "c.txt").write_text("c")
    files = list_saved_artifacts(tmp_path)
    names = [f.name for f in files]
    assert "a.md" in names and "b.md" in names
    assert "c.txt" not in names


def test_clean_saved_artifacts_dry_run(tmp_path: Path) -> None:
    old_file = tmp_path / "old.md"
    old_file.write_text("old")
    old_file.stat().st_mtime  # touch
    import os
    old_time = datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp()
    os.utime(old_file, (old_time, old_time))

    removed = clean_saved_artifacts(days=30, directory=tmp_path, dry_run=True)
    assert len(removed) == 1
    assert old_file.exists()  # dry run should not delete


def test_clean_saved_artifacts_for_real(tmp_path: Path) -> None:
    old_file = tmp_path / "old.md"
    old_file.write_text("old")
    import os
    old_time = datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp()
    os.utime(old_file, (old_time, old_time))

    removed = clean_saved_artifacts(days=30, directory=tmp_path, dry_run=False)
    assert len(removed) == 1
    assert not old_file.exists()


def test_export_html_creates_file(tmp_path: Path) -> None:
    artifact = GeneratedArtifact(
        artifact_type="readme",
        source="https://github.com/user/demo",
        model="test-model",
        content="# Hello\n\nThis is **bold** and `code`.\n\n- item 1\n- item 2",
        files_analyzed=2,
        lines_analyzed=10,
        elapsed_ms=100.0,
    )
    target = tmp_path / "out" / "page.html"
    saved = export_html(artifact, target)
    assert saved == target
    assert saved.exists()
    content = saved.read_text(encoding="utf-8")
    assert "<title>" in content
    assert "<h1>Hello</h1>" in content
    assert "<strong>bold</strong>" in content
    assert "<code>code</code>" in content
    assert "<li>item 1</li>" in content


def test_export_html_to_directory(tmp_path: Path) -> None:
    artifact = GeneratedArtifact(
        artifact_type="pitch",
        source="https://github.com/user/demo",
        model="test-model",
        content="# Pitch",
        files_analyzed=1,
        lines_analyzed=1,
        elapsed_ms=1.0,
    )
    target = export_html(artifact, tmp_path)
    assert target == tmp_path / "demo-pitch-2026-01-01.html" or target.suffix == ".html"
    assert target.exists()


def test_export_html_to_default_downloads(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    artifact = GeneratedArtifact(
        artifact_type="readme",
        source="https://github.com/user/demo",
        model="test-model",
        content="# Hello",
        files_analyzed=1,
        lines_analyzed=1,
        elapsed_ms=1.0,
        created_at=datetime(2026, 11, 29, 14, 30, tzinfo=timezone.utc),
    )
    target = export_html(artifact)
    assert target == tmp_path / "Downloads" / "demo-readme-2026-11-29.html"
    assert target.exists()
