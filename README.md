# LaunchLens

**Turn any project into a portfolio story.**  
_A Groq-powered CLI that reads any local folder or GitHub repository and generates polished career artifacts — READMEs, pitches, resumes, interview Q&A, roadmaps, changelogs, contributing guides, deployment docs, testing strategies, and API documentation._

[![PyPI version](https://img.shields.io/pypi/v/launchlens.svg?color=blue)](https://pypi.org/project/launchlens/)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](#license)
[![Tests: 60 passing](https://img.shields.io/badge/tests-60%20passing-brightgreen.svg)](#testing)
[![Platform: Windows · Linux · macOS](https://img.shields.io/badge/platform-windows%20%7C%20linux%20%7C%20macos-lightgrey.svg)](#installation)

---

## 🎯 What is LaunchLens?

LaunchLens scans your project, builds a **bounded, secret-safe snapshot**, and uses **Groq** to generate the career artifacts you need — whether you're applying to internships, contributing to open source, or shipping a side project. It turns the work behind your code into something interview-ready.

> Built for **students, internship applicants, open-source contributors, and developers preparing for technical interviews.**

---

## 🚀 Quick start

### Install

<details>
<summary><b>macOS / Linux</b></summary>

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
launchlens --help
```
</details>

<details>
<summary><b>Windows PowerShell</b></summary>

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
launchlens --help
```
</details>

<details>
<summary><b>From PyPI (released)</b></summary>

```bash
pip install launchlens
launchlens --help
```
</details>

> Never commit `.venv/`, `.env`, or a real API key.

### Configure (one-time)

```bash
launchlens set-key          # securely save your Groq API key
launchlens set-model openai/gpt-oss-20b   # choose a default model
launchlens config           # view settings (key masked)
launchlens models           # list available Groq models
```

You'll need a [Groq API key](https://console.groq.com/keys) for AI-generated artifacts. `inspect` and `stats` work without one.

---

## ✨ Features

<table>
  <tr>
    <td><b>🔍 Smart scanning</b></td>
    <td>Reads source, config, docs, and manifests — excludes secrets, <code>.git</code>, <code>node_modules</code>, and build output.</td>
  </tr>
  <tr>
    <td><b>🛡️ Secret protection</b></td>
    <td><code>.env</code>, private keys, certificates, and credential files are never sent to the API.</td>
  </tr>
  <tr>
    <td><b>📦 Bounded context</b></td>
    <td>Each file capped at 25K chars; total prompt budgeted to fit model limits automatically.</td>
  </tr>
  <tr>
    <td><b>🤖 11 artifact types</b></td>
    <td><code>readme</code> · <code>architecture</code> · <code>pitch</code> · <code>resume</code> · <code>interview</code> · <code>roadmap</code> · <code>changelog</code> · <code>contributing</code> · <code>deploy</code> · <code>testing</code> · <code>api</code></td>
  </tr>
  <tr>
    <td><b>🚫 Anti-hallucination</b></td>
    <td>Prompts instruct the model to reference only files that exist in the snapshot.</td>
  </tr>
  <tr>
    <td><b>⚡ Streaming</b></td>
    <td>Token-by-token output with <code>--stream</code> via SSE.</td>
  </tr>
  <tr>
    <td><b>💾 Auto-save</b></td>
    <td>Every artifact saved to <code>~/Downloads/</code> with a descriptive filename.</td>
  </tr>
  <tr>
    <td><b>🌐 HTML export</b></td>
    <td>Export any artifact as styled HTML.</td>
  </tr>
  <tr>
    <td><b>📋 JSON mode</b></td>
    <td>Machine-readable output with <code>--json</code> for scripts and CI.</td>
  </tr>
  <tr>
    <td><b>📊 Benchmarking</b></td>
    <td>Compare latency across Groq models with <code>--model</code> and <code>--rounds</code>.</td>
  </tr>
  <tr>
    <td><b>💬 Interactive chat</b></td>
    <td>Multi-turn Q&amp;A about a project with conversation history (<code>chat</code>).</td>
  </tr>
  <tr>
    <td><b>📈 Project stats</b></td>
    <td>Extended statistics: languages, CI, tests, README, Dockerfile, LICENSE.</td>
  </tr>
  <tr>
    <td><b>🔁 Retries & timeouts</b></td>
    <td>Automatic retry on transient HTTP failures; configurable timeout.</td>
  </tr>
  <tr>
    <td><b>🪟 Cross-platform releases</b></td>
    <td>Windows + Linux executables via GitHub Actions on every tag push.</td>
  </tr>
</table>

---

## 📖 Commands

Replace anything in angle brackets with a real value. `<source>` is a local folder path or a `https://github.com/owner/repo` URL. Use `--ref BRANCH` for a specific branch.

| Command | Alias | Description |
|---|---|---|
| `launchlens inspect <source>` | `insp` | Analyze project structure (no API call) |
| `launchlens stats <source>` | — | Extended project statistics |
| `launchlens generate <kind> <source>` | `gen` | Generate a career artifact |
| `launchlens export <kind> <source>` | — | Generate + export as styled HTML |
| `launchlens benchmark <source>` | `bench` | Compare model latency |
| `launchlens chat <source>` | — | Interactive Q&amp;A about the project |
| `launchlens list` | `ls` | List saved artifacts in `~/Downloads` |
| `launchlens open <name>` | — | Open a saved artifact with the default app |
| `launchlens clean [--days N] [--dry-run]` | — | Remove old saved artifacts |
| `launchlens config` | — | Show current configuration (key masked) |
| `launchlens models` | — | List available Groq models |
| `launchlens set-key` | — | Save Groq API key locally |
| `launchlens set-model <model>` | — | Set default model |

### Quick examples

```bash
# No API key needed
launchlens inspect ./my-project
launchlens stats https://github.com/trinay126/AgentForge
launchlens stats ./my-project --ref main

# Needs a Groq key (run `launchlens set-key` first)
launchlens gen pitch ./my-project
launchlens gen pitch https://github.com/trinay126/AgentForge --stream
launchlens export readme ./my-project -o my-readme.html
launchlens chat https://github.com/trinay126/AgentForge

# Saved artifacts
launchlens list
launchlens open my-project-pitch-2026-11-29.md
launchlens clean --dry-run

# Configuration
launchlens set-key
launchlens set-model openai/gpt-oss-20b
launchlens config
launchlens models
```

---

## 📖 Usage

### Inspect a project (no API key)

```bash
launchlens insp ./my-project
launchlens --json insp ./my-project
launchlens insp https://github.com/psf/requests --ref main
```

Reports file paths, line counts, language counts, and any files truncated at the character limit.

### Show project stats

```bash
launchlens stats ./my-project
launchlens --json stats https://github.com/psf/requests
```

Reports total files, lines, bytes, languages, project features (tests, README, Dockerfile, CI, LICENSE), largest files, and truncated files.

### Generate portfolio artifacts

```bash
launchlens gen readme   ./my-project
launchlens gen architecture ./my-project
launchlens gen pitch    ./my-project --stream
launchlens gen resume   ./my-project > resume-bullets.txt
launchlens gen interview ./my-project
launchlens gen roadmap  https://github.com/yourname/your-project --ref main
launchlens gen changelog ./my-project
launchlens gen contributing ./my-project
launchlens gen deploy   ./my-project
launchlens gen testing  ./my-project
launchlens gen api      ./my-project
```

Stream tokens to the terminal:

```bash
launchlens gen pitch ./my-project --stream
launchlens gen architecture https://github.com/yourname/your-project --stream
```

### Auto-save to Downloads

Every generation is **automatically saved** to `~/Downloads/` with a descriptive name:

```text
~/Downloads/my-project-architecture-2026-11-29.md
~/Downloads/my-project-readme-2026-11-29.md
```

Control the output location:

```bash
launchlens gen pitch ./my-app -o my-pitch.md      # custom file
launchlens gen pitch ./my-app -o ~/Documents/      # custom directory
launchlens gen pitch ./my-app --no-save            # skip auto-save
```

List saved artifacts:

```bash
launchlens list            # newest first, last 20
launchlens ls -n 50        # alias, last 50
launchlens open my-project-readme-2026-11-29.md   # open with default app
```

Clean old artifacts:

```bash
launchlens clean           # remove artifacts older than 30 days
launchlens clean --days 7  # remove artifacts older than 7 days
launchlens clean --dry-run # preview what would be removed
```

### Export as HTML

```bash
launchlens export readme ./my-app -o my-readme.html
launchlens export pitch ./my-app -o ~/Documents/   # saves as demo-pitch-YYYY-MM-DD.html
launchlens export architecture ./my-app --no-save  # print HTML to stdout
```

### Interactive chat

Ask questions about your project in a multi-turn conversation:

```bash
launchlens chat ./my-project
launchlens chat https://github.com/psf/requests --ref main
launchlens chat ./my-project -m openai/gpt-oss-120b
```

Type your question, or `:q` to quit. Each answer uses the full project snapshot and remembers previous turns.

### JSON for automation

```bash
launchlens --json gen pitch ./my-app > pitch.json
launchlens --json gen readme ./my-app --stream > readme.json
launchlens --json inspect ./my-app | jq '.languages'
launchlens --json stats ./my-app
launchlens --json models
```

### Benchmark models

```bash
launchlens bench ./my-project \
  --kind pitch \
  --model openai/gpt-oss-20b \
  --model openai/gpt-oss-120b \
  --rounds 3
```

Reports success count, average, median, and p95 latency per model.

---

## 🏗️ How it works

```text
Local folder or GitHub URL
            │
            ▼
   ┌───────────────┐
   │ SourceResolver │  ← local dir or shallow git clone to temp workspace
   └──────┬────────┘
          │
          ▼
   ┌───────────────┐
   │ ProjectScanner │  ← filters secrets, caps file sizes, counts languages
   └──────┬────────┘
          │
          ▼
   ┌───────────────┐
   │ ProjectSnapshot │  ← bounded, prioritized context (Pydantic model)
   └──────┬────────┘
          │
          ▼
   ┌───────────────┐
   │ build_prompt   │  ← artifact instructions + guardrails + context
   └──────┬────────┘
          │
          ▼
   ┌───────────────┐
   │ GroqClient     │  ← REST + SSE streaming, retries, timeouts
   └──────┬────────┘
          │
          ▼
   Terminal output  →  auto-saved to ~/Downloads/
   JSON mode        →  HTML export
```

---

## 📁 Project structure

```text
launchlens/
├── pyproject.toml              # package metadata, entry point, dev deps
├── README.md
├── .env.example                # template for environment config
├── src/launchlens/
│   ├── __main__.py             # python -m launchlens
│   ├── cli.py                  # Typer CLI: commands, aliases, options
│   ├── service.py              # orchestration: resolve → scan → prompt → generate
│   ├── sources.py              # local dir + GitHub clone resolution
│   ├── scanner.py              # file collection, secret exclusion, truncation
│   ├── schemas.py              # Pydantic models: snapshot, request, response, config
│   ├── prompts.py              # artifact instructions + bounded prompt builder
│   ├── client.py               # Groq REST/SSE client with retries, chat, list_models
│   ├── benchmark.py            # model latency comparison
│   ├── config.py               # ConfigStore: file + env var loading
│   ├── ui.py                   # terminal output, JSON, auto-save to Downloads
│   ├── extras.py               # stats, HTML export, saved-artifact list/clean/open
│   ├── constants.py            # limits, supported extensions, sensitive patterns
│   ├── decorators.py           # @timed, @retry_api
│   └── errors.py               # typed exceptions
├── tests/                      # 60 tests (pytest + respx)
├── scripts/
│   └── build_windows.ps1       # PyInstaller build for Windows releases
└── .github/workflows/
    ├── release-windows.yml     # CI: test + build + release on tag push
    ├── codeql-analysis.yml     # static security analysis
    └── secret-scanning.yml     # secret leak detection
```

---

## 🔒 Security & responsible use

- LaunchLens reads project files and sends **bounded** contents to Groq.
- Secret files (`.env`, keys, certs, credentials) and generated directories are **excluded before sending** — but this is a safety net, not a guarantee.
- Always get permission before analyzing private or proprietary code.
- Store API keys in `.env` or the local config — **never in source code**.
- GitHub tokens are redacted from error messages.
- Do not embed a shared API key in a distributed executable.

---

## 🛠️ Tech stack

| Layer | Technology |
|---|---|
| CLI framework | [Typer](https://typer.tiangolo.com/) |
| HTTP client | [httpx](https://www.python-httpx.org/) |
| Validation | [Pydantic v2](https://docs.pydantic.dev/) |
| Terminal UI | [Rich](https://rich.readthedocs.io/) |
| Config | [python-dotenv](https://github.com/theskumar/python-dotenv) |
| LLM API | [Groq](https://console.groq.com/) (OpenAI-compatible) |
| Testing | [pytest](https://pytest.org/) + [respx](https://lundberg.github.io/respx/) |
| Packaging | [PyInstaller](https://pyinstaller.org/) |

---

## 🧪 Testing

```bash
python -m pytest                          # run all tests
python -m pytest --cov=launchlens --cov-report=term-missing   # with coverage
```

60 tests covering source resolution, scanner policy, HTTP transport (via `respx`), SSE streaming, benchmarking, prompts, config, extras, UI, CLI, artifact export, project stats, and saved-artifact management. No Groq quota spent.

---

## 🪟 Cross-platform release

Push a version tag to build and attach executables for Windows and Linux:

```bash
git tag v1.0.3
git push origin v1.0.3
```

The GitHub Actions workflow runs tests on Python 3.11–3.13, builds `launchlens.exe` (Windows) and `launchlens` (Linux) with PyInstaller, and attaches ZIP archives + checksums to the release. The executable still needs a Groq key at runtime.

---

## 📜 Release notes

### v1.0.3 — Latest
- Professional README rewrite with badges, feature table, and usage examples
- Fixed artifact output truncation: raised default `max_completion_tokens` from 1200 to 4096
- Added `--max-tokens` / `-t` flag to `gen` and `chat` commands
- Fixed `chat` command NameError (missing `ctx` parameter)
- Cross-platform Windows + Linux releases via PyInstaller
- 11 artifact kinds, 13 commands, 60 passing tests

### v1.0.2
- Fixed secret scanning action tag (TruffleHog)
- Added Linux release builds alongside Windows
- Added CodeQL security analysis
- 11 artifact kinds, 13 commands, 60 passing tests

### v1.0.1
- Added 5 new artifact kinds and 8 new commands
- Improved scanner policy and secret exclusion

### v1.0.0
- Initial public release
- Groq-powered artifact generation
- CLI with Typer + Rich terminal UI
- Auto-save, streaming, JSON mode, HTML export
- Windows release via PyInstaller

---

## 📜 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Run tests (`python -m pytest`)
4. Commit your changes (`git commit -m 'Add amazing feature'`)
5. Push to the branch (`git push origin feature/amazing-feature`)
6. Open a Pull Request

---

## 🙋‍♂️ Support

- Open an issue on GitHub for bugs or feature requests
- Check existing issues before filing a new one
- Read [CONTRIBUTING](CONTRIBUTING.md) for contribution guidelines

---

> *Built to make the work behind a project as visible as the project itself.*
