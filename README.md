# LaunchLens

**Turn any project into a portfolio story.**

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](#license)
[![Tests](https://img.shields.io/badge/tests-38%20passing-brightgreen.svg)](#testing)

LaunchLens is a **Groq-powered CLI** that reads a local folder or a GitHub
repository and generates polished career artifacts — READMEs, architecture
explanations, pitch scripts, resume bullets, interview Q&A, and roadmaps.

It is built for students, internship applicants, open-source contributors, and
developers preparing for technical interviews.

---

## ✨ Features

| Feature | Description |
| --- | --- |
| 🔍 **Smart scanning** | Reads source, config, docs, and manifests — excludes secrets, `.git`, `node_modules`, build output |
| 🛡️ **Secret protection** | `.env`, private keys, certificates, and credential files are never sent to the API |
| 📦 **Bounded context** | Each file capped at 25K chars; total prompt budgeted to fit model limits automatically |
| 🤖 **6 artifact types** | `readme`, `architecture`, `pitch`, `resume`, `interview`, `roadmap` |
| 🚫 **Anti-hallucination** | Prompts explicitly instruct the model to only reference files that exist in the snapshot |
| ⚡ **Streaming** | Token-by-token output with `--stream` via SSE |
| 💾 **Auto-save** | Every artifact is automatically saved to `~/Downloads/` with a descriptive filename |
| 📋 **JSON mode** | Clean machine-readable output with `--json` for scripts and CI |
| 📊 **Benchmarking** | Compare latency across Groq models with `--model` and `--rounds` |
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
   or JSON with --json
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

Or save the key in the per-user config (so you don't need `.env`):

```bash
launchlens set-key                  # prompts securely for the key
launchlens set-model openai/gpt-oss-20b
```

Config file locations:

| OS | Path |
| --- | --- |
| Linux | `~/.config/launchlens/config.json` |
| macOS | `~/Library/Application Support/launchlens/config.json` |
| Windows | `%APPDATA%\launchlens\config.json` |

---

## 📖 Usage

### Commands

| Command | Alias | Description |
| --- | --- | --- |
| `launchlens inspect SOURCE` | `launchlens insp` | Analyze project structure (no API call) |
| `launchlens generate KIND SOURCE` | `launchlens gen` | Generate a career artifact |
| `launchlens benchmark SOURCE` | `launchlens bench` | Compare model latency |
| `launchlens set-key` | — | Save Groq API key locally |
| `launchlens set-model MODEL` | — | Set default model |

`SOURCE` = local directory path or `https://github.com/owner/repo` URL.
Add `--ref BRANCH` to target a specific branch.

### Generate artifacts

```bash
# Full command
launchlens generate architecture https://github.com/trinay126/PromptPilot --ref main

# Short alias — same thing
launchlens gen architecture https://github.com/trinay126/PromptPilot --ref main

# Local project
launchlens gen readme ./my-project
launchlens gen pitch ./my-project --stream
```

**Available kinds:** `readme` · `architecture` · `pitch` · `resume` · `interview` · `roadmap`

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

### Output options

```bash
launchlens gen architecture ./my-app               # plain text, full output, auto-saved
launchlens gen architecture ./my-app --stream      # stream tokens live
launchlens --json gen pitch ./my-app               # machine-readable JSON
launchlens gen readme ./my-app -m openai/gpt-oss-120b   # use a different model
```

### Inspect without spending API quota

```bash
launchlens insp ./my-project
launchlens --json insp https://github.com/psf/requests | jq '.languages'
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

### JSON output example

```json
{
  "artifact_type": "resume",
  "source": "./expense-tracker",
  "model": "openai/gpt-oss-20b",
  "content": "• Built a Python CLI that ...",
  "files_analyzed": 18,
  "lines_analyzed": 1432,
  "elapsed_ms": 638.4,
  "created_at": "2026-11-29T14:30:00Z"
}
```

---

## 🧪 Testing

```bash
python -m pytest                          # run all tests
python -m pytest --cov=launchlens --cov-report=term-missing   # with coverage
```

38 tests covering source resolution, scanner policy, HTTP transport (via `respx`),
SSE streaming, benchmarking, prompts, config, UI, and CLI. No Groq quota spent.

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
│   ├── client.py               # Groq REST/SSE client with retries & timeouts
│   ├── benchmark.py            # model latency comparison
│   ├── config.py               # ConfigStore: file + env var loading
│   ├── ui.py                   # terminal output, JSON, auto-save to Downloads
│   ├── constants.py            # limits, supported extensions, sensitive patterns
│   ├── decorators.py           # @timed, @retry_api
│   └── errors.py               # typed exceptions
├── tests/                      # 38 tests (pytest + respx)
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
