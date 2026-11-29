from launchlens.scanner import ProjectScanner


def test_scanner_counts_files_and_languages(project) -> None:
    snapshot = ProjectScanner().scan(project)
    assert snapshot.project_name == project.name
    assert len(snapshot.files) == 2
    assert snapshot.languages[".py"] == 1
    assert all(not item.path.startswith("/") for item in snapshot.files)


def test_scanner_includes_important_files_and_excludes_secrets(tmp_path) -> None:
    (tmp_path / "Dockerfile").write_text("FROM python:3.11\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("httpx\n", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("Design notes\n", encoding="utf-8")
    (tmp_path / ".env").write_text("GROQ_API_KEY=secret\n", encoding="utf-8")
    (tmp_path / ".env.example").write_text(
        "GROQ_API_KEY=\n", encoding="utf-8"
    )
    (tmp_path / "client.pem").write_text("certificate\n", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "ignored.js").write_text(
        "ignored\n", encoding="utf-8"
    )

    snapshot = ProjectScanner().scan(tmp_path)
    paths = {item.path for item in snapshot.files}

    assert "Dockerfile" in paths
    assert "requirements.txt" in paths
    assert "notes.txt" in paths
    assert ".env.example" in paths
    assert ".env" not in paths
    assert "client.pem" not in paths
    assert "node_modules/ignored.js" not in paths


def test_scanner_truncates_large_files(tmp_path) -> None:
    (tmp_path / "large.py").write_text("x = 1\n" * 100, encoding="utf-8")

    snapshot = ProjectScanner(max_file_chars=50).scan(tmp_path)

    assert snapshot.files[0].truncated is True
    assert len(snapshot.files[0].content) == 50


def test_scanner_uses_supplied_project_name(tmp_path) -> None:
    (tmp_path / "main.py").write_text("print('hi')\n", encoding="utf-8")

    snapshot = ProjectScanner().scan(tmp_path, project_name="hello-world")

    assert snapshot.project_name == "hello-world"


def test_snapshot_context_is_bounded_and_code_first(tmp_path) -> None:
    (tmp_path / "README.md").write_text("readme\n" * 50, encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "print('main')\n" * 1000, encoding="utf-8"
    )
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_main.py").write_text(
        "assert True\n" * 1000, encoding="utf-8"
    )

    snapshot = ProjectScanner(max_file_chars=50_000).scan(tmp_path)
    context = snapshot.render_context(3_000)

    assert len(context) <= 3_000
    assert "README.md" in context
    assert "src/main.py" in context
    assert "tests/test_main.py" not in context
