import pytest

from launchlens.constants import DEFAULT_MAX_CONTEXT_CHARS, MAX_PROMPT_CHARS
from launchlens.prompts import ARTIFACT_KINDS, build_prompt


def test_prompt_contains_guardrail_and_context() -> None:
    prompt = build_prompt("pitch", "Project: demo\n--- main.py ---\nprint('hi')")

    assert "Never claim" in prompt
    assert "60-second spoken project pitch" in prompt
    assert "Project: demo" in prompt


def test_all_documented_artifact_kinds_are_supported() -> None:
    assert ARTIFACT_KINDS == {
        "readme",
        "pitch",
        "resume",
        "interview",
        "roadmap",
        "architecture",
        "changelog",
        "contributing",
        "deploy",
        "testing",
        "api",
    }


def test_unknown_kind_is_rejected() -> None:
    with pytest.raises(ValueError, match="unsupported artifact kind"):
        build_prompt("unknown", "Project: demo")


def test_large_context_is_bounded() -> None:
    prompt = build_prompt(
        "architecture", "x" * (DEFAULT_MAX_CONTEXT_CHARS * 2)
    )

    assert len(prompt) <= MAX_PROMPT_CHARS
    assert "truncated to fit the model context" in prompt


def test_prompt_stays_within_limit_when_context_budget_is_max() -> None:
    prompt = build_prompt(
        "architecture", "x" * MAX_PROMPT_CHARS, max_context_chars=MAX_PROMPT_CHARS
    )

    assert len(prompt) <= MAX_PROMPT_CHARS
    assert "truncated to fit the model context" in prompt


def test_new_artifact_kinds_have_instructions() -> None:
    for kind in ("changelog", "contributing", "deploy", "testing", "api"):
        prompt = build_prompt(kind, "Project: demo\n--- main.py ---\nprint('hi')")
        assert len(prompt) > 0
        assert "Project: demo" in prompt


def test_changelog_uses_keep_a_changelog_format() -> None:
    prompt = build_prompt(
        "changelog", "Project: demo\n--- CHANGELOG.md ---\n# Changelog"
    )
    assert "Keep a Changelog" in prompt


def test_deploy_mentions_docker() -> None:
    prompt = build_prompt(
        "deploy",
        "Project: demo\n--- Dockerfile ---\nFROM python:3.11\n--- app.py ---\nprint('hi')",
    )
    assert "Docker" in prompt


def test_testing_references_tests() -> None:
    prompt = build_prompt(
        "testing",
        "Project: demo\n--- tests/test_app.py ---\ndef test_hello():\n    pass",
    )
    assert "testing" in prompt.lower()


def test_api_documents_public_functions() -> None:
    prompt = build_prompt(
        "api",
        "Project: demo\n--- main.py ---\ndef greet(name: str) -> str:\n    return f\"Hi {name}\"",
    )
    assert "greet" in prompt or "function" in prompt.lower()
