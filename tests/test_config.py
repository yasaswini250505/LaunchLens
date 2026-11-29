import pytest

from launchlens.config import ConfigStore
from launchlens.errors import ConfigurationError
from launchlens.schemas import AppConfig


def test_config_round_trip(tmp_path) -> None:
    store = ConfigStore(tmp_path / "config.json")
    store.save(
        AppConfig(
            api_key="groq-key",
            github_token="github-token",
            model="test-model",
            timeout_seconds=12,
            max_file_chars=1000,
        )
    )

    loaded = store.load()

    assert loaded.api_key == "groq-key"
    assert loaded.github_token == "github-token"
    assert loaded.model == "test-model"
    assert loaded.timeout_seconds == 12
    assert loaded.max_file_chars == 1000


def test_config_falls_back_to_environment(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "env-groq-key")
    monkeypatch.setenv("GITHUB_TOKEN", "env-github-token")
    monkeypatch.setenv("LAUNCHLENS_MODEL", "env-model")
    monkeypatch.setenv("LAUNCHLENS_TIMEOUT_SECONDS", "33")
    monkeypatch.setenv("LAUNCHLENS_MAX_FILE_CHARS", "2000")
    monkeypatch.setenv("LAUNCHLENS_MAX_CONTEXT_CHARS", "15000")

    store = ConfigStore(tmp_path / "missing.json")

    assert store.api_key() == "env-groq-key"
    assert store.github_token() == "env-github-token"
    assert store.load().model == "env-model"
    assert store.load().timeout_seconds == 33
    assert store.load().max_file_chars == 2000
    assert store.load().max_context_chars == 15000


def test_invalid_environment_number_is_reported(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("LAUNCHLENS_TIMEOUT_SECONDS", "not-a-number")
    store = ConfigStore(tmp_path / "missing.json")

    with pytest.raises(ConfigurationError, match="invalid LaunchLens"):
        store.load()
