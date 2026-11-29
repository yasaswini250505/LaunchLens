# LaunchLens

**Turn any project into a portfolio story.**

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](#license)
[![Tests](https://img.shields.io/badge/tests-60%20passing-brightgreen.svg)](#testing)

LaunchLens is a **Groq-powered CLI** that reads a local folder or a GitHub
repository and generates polished career artifacts — READMEs, architecture
explanations, pitch scripts, resume bullets, interview Q&A, roadmaps, changelogs,
contributing guides, deployment docs, testing strategies, and API documentation.

It is built for students, internship applicants, open-source contributors, and
developers preparing for technical interviews.

---

## ✨ Features

| Feature | Description |
| --- | --- |
| 🔍 **Smart scanning** | Reads source, config, docs, and manifests — excludes secrets, `.git`, `node_modules`, build output |
| 🛡️ **Secret protection** | `.env`, private keys, certificates, and credential files are never sent to the API |
| 📦 **Bounded context** | Each file capped at 25K chars; total prompt budgeted to fit model limits automatically |
| 🤖 **11 artifact types** | `readme`, `architecture`, `pitch`, `resume`, `interview`, `roadmap`, `changelog`, `contributing`, `deploy`, `testing`, `api` |
| 🚫 **Anti-hallucination** | Prompts explicitly instruct the model to only reference files that exist in the snapshot |
| ⚡ **Streaming** | Token-by-token output with `--stream` via SSE |
| 💾 **Auto-save** | Every artifact is automatically saved to `~/Downloads/` with a descriptive filename |
| 🌐 **HTML export** | Export any artifact as styled HTML with `--format` |
| 📋 **JSON mode** | Clean machine-readable output with `--json` for scripts and CI |
| 📊 **Benchmarking** | Compare latency across Groq models with `--model` and `--rounds` |
| 💬 **Interactive chat** | Multi-turn Q&A about a project with conversation history (`chat`) |
| 📊 **Project stats** | Extended statistics: languages, CI, tests, README, Dockerfile, LICENSE |
| 🔁 **Retries & timeouts** | Automatic retry on transient HTTP failures; configurable timeout |
| 🪟 **Windows release** | PyInstaller executable built via GitHub Actions on tag push |

---

## 🏗️ Architecture

```text
 Local folder or GitHub URL
            │
            ▼
      ┌─────────────┐
      │SourceResolver│  ← local dir or shallow git clone to temp workspace
      └──────┬──────┘
             ▼
      ┌─────────────┐
      │ProjectScanner│  ← filters secrets, caps file sizes, counts languages
      └──────┬──────┘
             ▼
      ┌─────────────┐
      │ProjectSnapshot│ ← bounded, prioritized context (Pydantic model)
      └──────┬──────┘
             ▼
      ┌─────────────┐
      │ build_prompt │  ← artifact instructions + guardrails + context
      └──────┬──────┘
             ▼
      ┌─────────────┐
      │  GroqClient  │  ← REST (chat/completions) or SSE streaming
      │  + retries   │     with httpx, Pydantic validation, timeouts
      └──────┬──────┘
             ▼
   Plain text to terminal  +  auto-saved to ~/Downloads/
   or JSON with --json  +  HTML export
```

---

## 🚀 Quick Start

### Requirements

- Python 3.11+
- Git (for GitHub URL sources)
- A [Groq API key](https://console.groq.com/keys)

### Installation

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
launchlens --help
```

**Windows PowerShell:**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
launchlens --help
```

> Never commit `.venv/`, `.env`, or a real API key.

### Configuration

```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

```dotenv
GROQ_API_KEY=your-key-here
GITHUB_TOKEN=              # optional, for private repos
LAUNCHLENS_MODEL=openai/gpt-oss-20b
LAUNCHLENS_TIMEOUT_SECONDS=60
LAUNCHLENS_MAX_FILE_CHARS=25000
LAUNCHLENS_MAX_CONTEXT_CHARS=20000
```

Or save the key in the per-user config:

```bash
launchlens set-key                  # prompts securely for the key
launchlens set-model openai/gpt-oss-20b
launchlens config                   # view current settings (key masked)
launchlens models                   # list available Groq models
```

Config file locations:

| OS | Path |
| --- | --- |
| Linux | `~/.config/launchlens/config.json` |
| macOS | `~/Library/Application Support/launchlens/config.json` |
| Windows | `%APPDATA%\launchlens\config.json` |

---

## 📖 Commands

| Command | Alias | Description |
| --- | --- | --- |
| `launchlens inspect SOURCE` | `insp` | Analyze project structure (no API call) |
| `launchlens stats SOURCE` | — | Extended project statistics |
| `launchlens generate KIND SOURCE` | `gen` | Generate a career artifact |
| `launchlens export KIND SOURCE` | — | Generate + export as styled HTML |
| `launchlens benchmark SOURCE` | `bench` | Compare model latency |
| `launchlens chat SOURCE` | — | Interactive Q&A about the project |
| `launchlens list` | `ls` | List saved artifacts in `~/Downloads` |
| `launchlens open NAME` | — | Open a saved artifact with default app |
| `launchlens clean [--days N] [--dry-run]` | — | Remove old saved artifacts |
| `launchlens config` | — | Show current configuration (key masked) |
| `launchlens models` | — | List available Groq models |
| `launchlens set-key` | — | Save Groq API key locally |
| `launchlens set-model MODEL` | — | Set default model |

`SOURCE` = local directory path or `https://github.com/owner/repo` URL.
Add `--ref BRANCH` to analyze a specific branch.

### Available artifact kinds

`readme` · `architecture` · `pitch` · `resume` · `interview` · `roadmap`
· `changelog` · `contributing` · `deploy` · `testing` · `api`

---

## 📖 Usage

### Inspect a project

```bash
launchlens insp ./my-project
launchlens --json insp ./my-project
launchlens insp https://github.com/psf/requests --ref main
```

`inspect` performs no Groq request. It reports file paths, line counts, language
counts, and any files that were truncated at the configured character limit.

### Show project stats

```bash
launchlens stats ./my-project
launchlens --json stats https://github.com/psf/requests
```

Reports total files, lines, bytes, languages, project features (tests, README,
Dockerfile, CI, LICENSE), largest files, and truncated files.

### Generate portfolio artifacts

```bash
launchlens gen readme ./my-project
launchlens gen architecture ./my-project
launchlens gen pitch ./my-project --stream
launchlens gen resume ./my-project > resume-bullets.txt
launchlens gen interview ./my-project
launchlens gen roadmap https://github.com/yourname/your-project --ref main
launchlens gen changelog ./my-project
launchlens gen contributing ./my-project
launchlens gen deploy ./my-project
launchlens gen testing ./my-project
launchlens gen api ./my-project
```

Stream tokens to the terminal:

```bash
launchlens gen pitch ./my-project --stream
launchlens gen architecture https://github.com/yourname/your-project --stream
```

### Auto-save to Downloads

Every generation is **automatically saved** to `~/Downloads/` with a descriptive name:

```text
~/Downloads/PromptPilot-architecture-2026-11-29.md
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
launchlens open PromptPilot-readme-2026-11-29.md   # open with default app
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

Type your question, or `:q` to quit. Each answer uses the full project snapshot
and remembers previous turns.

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

## 🧪 Testing

```bash
python -m pytest                          # run all tests
python -m pytest --cov=launchlens --cov-report=term-missing   # with coverage
```

60 tests covering source resolution, scanner policy, HTTP transport (via `respx`),
SSE streaming, benchmarking, prompts, config, extras, UI, CLI, artifact export,
project stats, and saved-artifact management. No Groq quota spent.

---

## 📁 Project Structure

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
    └── release-windows.yml     # CI: test + build + release on tag push
```

---

## 🔒 Security & Responsible Use

- LaunchLens reads project files and sends **bounded** contents to Groq.
- Secret files (`.env`, keys, certs, credentials) and generated directories are **excluded before sending** — but this is a safety net, not a guarantee.
- Always get permission before analyzing private or proprietary code.
- Store API keys in `.env` or the local config — **never in source code**.
- GitHub tokens are redacted from error messages.
- Do not embed a shared API key in a distributed executable.

---

## 🛠️ Tech Stack

| Layer | Technology |
| --- | --- |
| CLI framework | [Typer](https://typer.tiangolo.com/) |
| HTTP client | [httpx](https://www.python-httpx.org/) |
| Validation | [Pydantic v2](https://docs.pydantic.dev/) |
| Terminal UI | [Rich](https://rich.readthedocs.io/) |
| Config | [python-dotenv](https://github.com/theskumar/python-dotenv) |
| LLM API | [Groq](https://console.groq.com/) (OpenAI-compatible) |
| Testing | [pytest](https://pytest.org/) + [respx](https://lundberg.github.io/respx/) |
| Packaging | [PyInstaller](https://pyinstaller.org/) |

---

## 🪟 Windows Release

Push a version tag to build and attach a Windows executable:

```bash
git tag v1.0.0
git push origin v1.0.0
```

The GitHub Actions workflow runs tests on Python 3.11–3.13, builds
`launchlens.exe` with PyInstaller, and attaches the ZIP + checksums to the
release. The executable still needs a Groq key at runtime.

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

> *Built to make the work behind a project as visible as the project itself.*
