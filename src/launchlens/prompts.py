from typing import Final, Literal

from launchlens.constants import DEFAULT_MAX_CONTEXT_CHARS, MAX_PROMPT_CHARS

ArtifactKind = Literal[
    "readme", "pitch", "resume", "interview", "roadmap", "architecture",
    "changelog", "contributing", "deploy", "testing", "api",
]

INSTRUCTIONS: dict[ArtifactKind, str] = {
    "readme": (
        "Write a polished README with value proposition, features, "
        "architecture, setup, usage, and roadmap. Do not invent dependencies."
    ),
    "pitch": (
        "Write a compelling 60-second spoken project pitch for an internship "
        "interview. Explain problem, solution, technical decisions, and impact."
    ),
    "resume": (
        "Write four concise resume bullets using strong engineering verbs. "
        "Mention concrete technologies only when visible in the snapshot."
    ),
    "interview": (
        "Create ten likely technical interview questions and model answers "
        "based only on the visible project."
    ),
    "roadmap": (
        "Create a prioritized roadmap with quick wins, reliability work, "
        "security work, and ambitious next features."
    ),
    "architecture": (
        "Explain the architecture, data flow, important modules, concurrency "
        "choices, and trade-offs in an interview-friendly format."
    ),
    "changelog": (
        "Write a CHANGELOG.md in Keep a Changelog format. Group changes into "
        "Added, Changed, Fixed, and Removed based only on what is visible in "
        "the project snapshot."
    ),
    "contributing": (
        "Write a CONTRIBUTING.md with setup instructions, coding style, branch "
        "naming, commit message conventions, PR process, and code of conduct "
        "pointer — all inferred from the visible project structure."
    ),
    "deploy": (
        "Write step-by-step deployment instructions covering local development, "
        "environment variables, Docker if a Dockerfile exists, and production "
        "checklist. Base every step on files actually present in the snapshot."
    ),
    "testing": (
        "Create a testing strategy document: what test frameworks are used, "
        "how to run tests, what areas are covered, and what is missing. "
        "Only reference test files and patterns visible in the snapshot."
    ),
    "api": (
        "Generate API documentation listing every public function, class, CLI "
        "command, and endpoint with its signature, parameters, return values, "
        "and a short description — derived only from visible source code."
    ),
}

ARTIFACT_KINDS: Final[frozenset[str]] = frozenset(INSTRUCTIONS)
TRUNCATION_NOTE = "\n\n[Project snapshot truncated to fit the model context.]"


def build_prompt(
    kind: ArtifactKind,
    context: str,
    max_context_chars: int = DEFAULT_MAX_CONTEXT_CHARS,
) -> str:
    if kind not in INSTRUCTIONS:
        raise ValueError(f"unsupported artifact kind: {kind}")
    prefix = (
        "You are LaunchLens, a senior engineer and technical storyteller.\n"
        "Never claim that a file, dependency, metric, or feature exists unless "
        "it appears in the project snapshot.\n"
        f"Task: {INSTRUCTIONS[kind]}\n\nProject snapshot:\n"
    )
    # Reserve room for the prefix so the total prompt never exceeds
    # MAX_PROMPT_CHARS (the ChatMessage.content validation limit).
    budget = min(max_context_chars, MAX_PROMPT_CHARS - len(prefix))
    if len(context) > budget:
        keep = max(0, budget - len(TRUNCATION_NOTE))
        context = context[:keep] + TRUNCATION_NOTE
    return prefix + context
