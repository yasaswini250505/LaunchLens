import subprocess

import pytest

from launchlens.errors import SourceError
from launchlens.sources import SourceResolver


def test_local_folder_is_resolved(project) -> None:
    resolved = SourceResolver().resolve(str(project))
    assert resolved.root == project.resolve()
    assert resolved.temporary is False
    resolved.cleanup()


def test_missing_source_is_rejected(tmp_path) -> None:
    with pytest.raises(SourceError, match="existing folder"):
        SourceResolver().resolve(str(tmp_path / "does-not-exist"))


def test_clone_error_redacts_github_token(monkeypatch) -> None:
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(
            args=args,
            returncode=1,
            stdout="",
            stderr=(
                "fatal: unable to access "
                "'https://x-access-token:super-secret@github.com/owner/repo.git'"
            ),
        )

    monkeypatch.setattr("launchlens.sources.subprocess.run", fake_run)

    with pytest.raises(SourceError) as error:
        SourceResolver("super-secret").resolve(
            "https://github.com/owner/repo"
        )

    assert "super-secret" not in str(error.value)
    assert "***" in str(error.value)
