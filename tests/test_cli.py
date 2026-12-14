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

        def complete(self, prompt: str, max_tokens: int | None = None) -> ChatResponse:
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
        LaunchLensService, "_client", lambda self, model=None, max_tokens=None: FakeClient()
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

        def complete(self, prompt: str, max_tokens: int | None = None) -> ChatResponse:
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
        LaunchLensService, "_client", lambda self, model=None, max_tokens=None: FakeClient()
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

        def complete(self, prompt: str, max_tokens: int | None = None) -> ChatResponse:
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
        LaunchLensService, "_client", lambda self, model=None, max_tokens=None: FakeClient()
    )

    target = tmp_path / "my-output.md"
    result = runner.invoke(
        app, ["gen", "readme", str(project), "-o", str(target)]
    )

    assert result.exit_code == 0, result.output
    assert target.exists()
    assert "Custom path content." in target.read_text(encoding="utf-8")


# ── new artifact kinds via gen ─────────────────────────────────────────────

def test_gen_changelog_saves(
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

        def complete(self, prompt: str, max_tokens: int | None = None) -> ChatResponse:
            return ChatResponse(
                id="1",
                model="test-model",
                choices=[
                    {
                        "message": {
                            "role": "assistant",
                            "content": "## CHANGELOG\n\n### Added\n- Initial release",
                        }
                    }
                ],
            )

    monkeypatch.setattr(
        LaunchLensService, "_client", lambda self, model=None, max_tokens=None: FakeClient()
    )

    result = runner.invoke(app, ["gen", "changelog", str(project)])
    assert result.exit_code == 0, result.output
    assert "Saved" in result.output
    saved_files = list((tmp_path / "home" / "Downloads").glob("*.md"))
    assert len(saved_files) == 1
    assert "CHANGELOG" in saved_files[0].read_text(encoding="utf-8")


def test_gen_deploy_saves(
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

        def complete(self, prompt: str, max_tokens: int | None = None) -> ChatResponse:
            return ChatResponse(
                id="1",
                model="test-model",
                choices=[
                    {
                        "message": {
                            "role": "assistant",
                            "content": "# Deployment\n\nRun: python app.py",
                        }
                    }
                ],
            )

    monkeypatch.setattr(
        LaunchLensService, "_client", lambda self, model=None, max_tokens=None: FakeClient()
    )

    result = runner.invoke(app, ["gen", "deploy", str(project)])
    assert result.exit_code == 0, result.output
    saved_files = list((tmp_path / "home" / "Downloads").glob("*.md"))
    assert len(saved_files) == 1
    assert "Deployment" in saved_files[0].read_text(encoding="utf-8")


# ── stats ──────────────────────────────────────────────────────────────────

def test_stats_output(
    project, tmp_path, monkeypatch, config_store
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    result = runner.invoke(app, ["stats", str(project)])
    assert result.exit_code == 0, result.output
    assert project.name in result.output
    assert "Files:" in result.output


def test_stats_json(
    project, tmp_path, monkeypatch, config_store
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    import json

    result = runner.invoke(app, ["--json", "stats", str(project)])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["total_files"] == 2


# ── config ─────────────────────────────────────────────────────────────────

def test_config_shows_settings(tmp_path, monkeypatch, config_store) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    result = runner.invoke(app, ["config"])
    assert result.exit_code == 0, result.output
    assert "model:" in result.output
    assert "max_context_chars:" in result.output


# ── models ─────────────────────────────────────────────────────────────────

def test_models_output(tmp_path, monkeypatch, config_store) -> None:
    import respx
    import httpx

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    with respx.mock:
        route = respx.get("https://api.groq.com/openai/v1/models")
        route.return_value = httpx.Response(
            200,
            json={
                "data": [
                    {"id": "openai/gpt-oss-120b"},
                    {"id": "openai/gpt-oss-20b"},
                ]
            },
        )
        result = runner.invoke(app, ["models"])
    assert result.exit_code == 0, result.output
    assert "openai/gpt-oss-120b" in result.output
    assert "openai/gpt-oss-20b" in result.output


# ── list / ls ──────────────────────────────────────────────────────────────

def test_list_artifacts_empty(tmp_path, monkeypatch, config_store) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0, result.output
    assert "No saved artifacts" in result.output


def test_ls_is_alias_for_list(tmp_path, monkeypatch, config_store) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    r1 = runner.invoke(app, ["list"])
    r2 = runner.invoke(app, ["ls"])
    assert r1.exit_code == 0
    assert r2.exit_code == 0
    assert r1.output == r2.output


# ── export ─────────────────────────────────────────────────────────────────

def test_export_html_saves(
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

        def complete(self, prompt: str, max_tokens: int | None = None) -> ChatResponse:
            return ChatResponse(
                id="1",
                model="test-model",
                choices=[
                    {
                        "message": {
                            "role": "assistant",
                            "content": "# Exported README\n\nHello world",
                        }
                    }
                ],
            )

    monkeypatch.setattr(
        LaunchLensService, "_client", lambda self, model=None, max_tokens=None: FakeClient()
    )

    result = runner.invoke(app, ["export", "readme", str(project)])
    assert result.exit_code == 0, result.output
    assert "Exported" in result.output
    html_files = list((tmp_path / "home" / "Downloads").glob("*.html"))
    assert len(html_files) == 1
    assert "<h1>Exported README</h1>" in html_files[0].read_text(encoding="utf-8")


# ── clean ──────────────────────────────────────────────────────────────────

def test_clean_dry_run(tmp_path, monkeypatch, config_store) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    result = runner.invoke(app, ["clean", "--dry-run", "--days", "0"])
    assert result.exit_code == 0, result.output
    assert "Would remove" in result.output
