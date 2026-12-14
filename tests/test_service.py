from launchlens.schemas import ChatResponse


class FakeClient:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def complete(self, prompt: str, max_tokens: int | None = None) -> ChatResponse:
        self.prompts.append(prompt)
        return ChatResponse(
            id="1",
            model="test-model",
            choices=[
                {
                    "message": {
                        "role": "assistant",
                        "content": "A polished pitch.",
                    }
                }
            ],
        )

    def stream(self, prompt: str, on_token=None, max_tokens: int | None = None) -> str:
        self.prompts.append(prompt)
        if on_token:
            on_token("A polished ")
            on_token("pitch.")
        return "A polished pitch."


def test_generate_returns_artifact(service, project, monkeypatch) -> None:
    client = FakeClient()
    monkeypatch.setattr(service, "_client", lambda self, model=None, max_tokens=None: client)

    artifact = service.generate(str(project), "pitch")

    assert artifact.artifact_type == "pitch"
    assert artifact.model == "test-model"
    assert artifact.content == "A polished pitch."
    assert artifact.files_analyzed == 2
    assert "Project: " in client.prompts[0]
    assert "--- main.py ---" in client.prompts[0]


def test_stream_generate_forwards_tokens(service, project, monkeypatch) -> None:
    client = FakeClient()
    monkeypatch.setattr(service, "_client", lambda self, model=None, max_tokens=None: client)
    tokens: list[str] = []

    artifact = service.stream_generate(
        str(project), "pitch", on_token=tokens.append
    )

    assert tokens == ["A polished ", "pitch."]
    assert artifact.content == "A polished pitch."
    assert artifact.artifact_type == "pitch"
