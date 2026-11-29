from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from launchlens.constants import (
    IGNORED_PARTS,
    IMPORTANT_FILENAMES,
    MAX_SNAPSHOT_FILES,
    SENSITIVE_BASENAMES,
    SENSITIVE_SUFFIXES,
    SUPPORTED_EXTENSIONS,
)
from launchlens.errors import SourceError
from launchlens.schemas import ProjectFile, ProjectSnapshot

_SENSITIVE_LOWER = frozenset(item.lower() for item in SENSITIVE_BASENAMES)


class ProjectScanner:
    """Read useful project files while excluding generated and sensitive material."""

    def __init__(self, max_file_chars: int = 25_000) -> None:
        self.max_file_chars = max_file_chars

    @staticmethod
    def _is_sensitive(path: Path) -> bool:
        name = path.name.lower()
        if name in _SENSITIVE_LOWER:
            return True
        if path.suffix.lower() in SENSITIVE_SUFFIXES:
            return True
        return name.startswith(".env") and name != ".env.example"

    @staticmethod
    def _is_candidate(path: Path) -> bool:
        return (
            path.name in IMPORTANT_FILENAMES
            or path.suffix.lower() in SUPPORTED_EXTENSIONS
        )

    def _read(self, path: Path, root: Path) -> ProjectFile:
        try:
            original = path.read_text(encoding="utf-8", errors="replace")
            size_bytes = path.stat().st_size
        except OSError as error:
            raise SourceError(f"cannot read {path}: {error}") from error

        content = original[: self.max_file_chars] or " "
        extension = path.suffix.lower() or "[no extension]"
        if path.name == ".env.example":
            extension = ".env.example"
        return ProjectFile(
            path=path.relative_to(root).as_posix(),
            extension=extension,
            lines=original.count("\n") + (1 if original else 0),
            size_bytes=size_bytes,
            content=content,
            truncated=len(content) < len(original),
        )

    def _collect_paths(self, root: Path) -> list[Path]:
        paths: list[Path] = []
        for current, directory_names, file_names in os.walk(
            root, onerror=lambda _error: None
        ):
            directory_names[:] = [
                name
                for name in directory_names
                if name not in IGNORED_PARTS and not name.endswith(".egg-info")
            ]
            current_path = Path(current)
            for name in file_names:
                path = current_path / name
                if path.is_symlink():
                    continue
                if self._is_candidate(path) and not self._is_sensitive(path):
                    paths.append(path)
        return paths

    def scan(
        self, root: Path, project_name: str | None = None
    ) -> ProjectSnapshot:
        if not root.exists() or not root.is_dir():
            raise SourceError(f"not a directory: {root}")

        paths = self._collect_paths(root)
        if not paths:
            raise SourceError("no supported project files found")
        if len(paths) > MAX_SNAPSHOT_FILES:
            raise SourceError(
                f"project has {len(paths)} supported files; "
                f"the limit is {MAX_SNAPSHOT_FILES}. Inspect a subdirectory instead."
            )

        paths.sort()
        files: list[ProjectFile] = []
        with ThreadPoolExecutor(
            max_workers=min(8, len(paths)), thread_name_prefix="lens-scan"
        ) as pool:
            futures = {pool.submit(self._read, path, root): path for path in paths}
            for future in as_completed(futures):
                files.append(future.result())

        files.sort(key=lambda item: item.path)
        languages: dict[str, int] = {}
        for item in files:
            languages[item.extension] = languages.get(item.extension, 0) + 1

        return ProjectSnapshot(
            source=str(root),
            project_name=project_name or root.name,
            files=files,
            languages=languages,
            total_lines=sum(item.lines for item in files),
        )
