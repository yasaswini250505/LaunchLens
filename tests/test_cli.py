import json
from pathlib import Path

from typer.testing import CliRunner

from launchlens.cli import app

runner = CliRunner()


def test_inspect_json_output(project, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))

    result = runner.invoke(app, ["--json", "inspect", str(project)])

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["project_name"] == project.name
    assert payload["files"] == 2
    assert "main.py" in payload["file_paths"]


def test_generate_rejects_unknown_kind(project) -> None:
    result = runner.invoke(app, ["generate", "bogus", str(project)])

    assert result.exit_code == 2
    assert "unsupported artifact kind" in result.output


def test_benchmark_rejects_unknown_kind(project) -> None:
    result = runner.invoke(
        app,
        [
            "benchmark",
            str(project),
            "--kind",
            "bogus",
            "--model",
            "test-model",
        ],
    )

    assert result.exit_code == 2
    assert "unsupported artifact kind" in result.output


def test_short_aliases_are_registered() -> None:
    for alias in ("insp", "gen", "bench"):
        result = runner.invoke(app, [alias, "--help"])
        assert result.exit_code == 0, f"alias '{alias}' missing"


def test_generate_alias_rejects_unknown_kind(project) -> None:
    result = runner.invoke(app, ["gen", "bogus", str(project)])

    assert result.exit_code == 2
    assert "unsupported artifact kind" in result.output


def test_generate_saves_to_downloads(
    project, tmp_path, monkeypatch, config_store
) -> None:
    from launchlens.schemas import ChatResponse
    from launchlens.service import LaunchLensService

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def complete(self, prompt: str) -> ChatResponse:
            return ChatResponse(
                id="1",
                model="test-model",
                choices=[
                    {
                        "message": {
                            "role": "assistant",
                            "content": "Generated content here.",
                        }
                    }
                ],
            )

    monkeypatch.setattr(
        LaunchLensService, "_client", lambda self, model=None: FakeClient()
    )

    result = runner.invoke(app, ["gen", "pitch", str(project)])

    assert result.exit_code == 0, result.output
    assert "Saved" in result.output
    saved_files = list((tmp_path / "home" / "Downloads").glob("*.md"))
    assert len(saved_files) == 1
    assert "Generated content here." in saved_files[0].read_text(encoding="utf-8")


def test_generate_no_save_skips_file(
    project, tmp_path, monkeypatch, config_store
) -> None:
    from launchlens.schemas import ChatResponse
    from launchlens.service import LaunchLensService

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def complete(self, prompt: str) -> ChatResponse:
            return ChatResponse(
                id="1",
                model="test-model",
                choices=[
                    {
                        "message": {
                            "role": "assistant",
                            "content": "Generated content here.",
                        }
                    }
                ],
            )

    monkeypatch.setattr(
        LaunchLensService, "_client", lambda self, model=None: FakeClient()
    )

    result = runner.invoke(app, ["gen", "pitch", str(project), "--no-save"])

    assert result.exit_code == 0, result.output
    assert "Saved" not in result.output
    downloads = tmp_path / "home" / "Downloads"
    assert not downloads.exists() or not list(downloads.glob("*.md"))


def test_generate_output_to_custom_path(
    project, tmp_path, monkeypatch, config_store
) -> None:
    from launchlens.schemas import ChatResponse
    from launchlens.service import LaunchLensService

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def complete(self, prompt: str) -> ChatResponse:
            return ChatResponse(
                id="1",
                model="test-model",
                choices=[
                    {
                        "message": {
                            "role": "assistant",
                            "content": "Custom path content.",
                        }
                    }
                ],
            )

    monkeypatch.setattr(
        LaunchLensService, "_client", lambda self, model=None: FakeClient()
    )

    target = tmp_path / "my-output.md"
    result = runner.invoke(
        app, ["gen", "readme", str(project), "-o", str(target)]
    )

    assert result.exit_code == 0, result.output
    assert target.exists()
    assert "Custom path content." in target.read_text(encoding="utf-8")
