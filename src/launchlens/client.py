from __future__ import annotations

import json
from collections.abc import Callable

import httpx

from launchlens.constants import GROQ_BASE_URL
from launchlens.decorators import retry_api, timed
from launchlens.errors import APIError, ResponseError
from launchlens.schemas import ChatMessage, ChatRequest, ChatResponse


class GroqClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout_seconds: float = 60.0,
        base_url: str = GROQ_BASE_URL,
        max_tokens: int | None = None,
    ) -> None:
        if not api_key.strip():
            raise ValueError("Groq API key cannot be blank")
        self.model = model
        self.max_tokens = max_tokens
        self.http = httpx.Client(
            base_url=base_url,
            timeout=httpx.Timeout(timeout_seconds),
            headers={
                "Authorization": f"Bearer {api_key.strip()}",
                "Content-Type": "application/json",
            },
        )

    def __enter__(self) -> "GroqClient":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.http.close()

    def _request(
        self, prompt: str, stream: bool = False, max_tokens: int | None = None
    ) -> ChatRequest:
        effective_max = max_tokens or self.max_tokens
        kwargs: dict = {}
        if effective_max is not None:
            kwargs["max_completion_tokens"] = effective_max
        return ChatRequest(
            model=self.model,
            messages=[
                ChatMessage(
                    role="system",
                    content="You are LaunchLens, a precise technical storyteller.",
                ),
                ChatMessage(role="user", content=prompt),
            ],
            stream=stream,
            **kwargs,
        )

    def _request_messages(
        self, messages: list[ChatMessage], stream: bool = False,
        max_tokens: int | None = None,
    ) -> ChatRequest:
        effective_max = max_tokens or self.max_tokens
        kwargs: dict = {}
        if effective_max is not None:
            kwargs["max_completion_tokens"] = effective_max
        return ChatRequest(
            model=self.model, messages=messages, stream=stream, **kwargs,
        )

    @timed
    @retry_api()
    def complete(
        self, prompt: str, max_tokens: int | None = None
    ) -> ChatResponse:
        try:
            response = self.http.post(
                "/chat/completions",
                json=self._request(prompt, False, max_tokens).model_dump(),
            )
        except httpx.TimeoutException as error:
            raise APIError("Groq request timed out") from error
        except httpx.HTTPError as error:
            raise APIError(f"network error: {error}") from error

        if response.is_error:
            raise APIError(
                f"Groq returned HTTP {response.status_code}: "
                f"{response.text[:400]}",
                response.status_code,
            )
        try:
            return ChatResponse.model_validate(response.json())
        except (ValueError, TypeError) as error:
            raise ResponseError("unexpected Groq response JSON") from error

    @timed
    @retry_api()
    def chat(
        self, messages: list[ChatMessage], max_tokens: int | None = None
    ) -> ChatResponse:
        """Multi-turn conversation: send full message history."""
        try:
            response = self.http.post(
                "/chat/completions",
                json=self._request_messages(messages, False, max_tokens).model_dump(),
            )
        except httpx.TimeoutException as error:
            raise APIError("Groq request timed out") from error
        except httpx.HTTPError as error:
            raise APIError(f"network error: {error}") from error

        if response.is_error:
            raise APIError(
                f"Groq returned HTTP {response.status_code}: "
                f"{response.text[:400]}",
                response.status_code,
            )
        try:
            return ChatResponse.model_validate(response.json())
        except (ValueError, TypeError) as error:
            raise ResponseError("unexpected Groq response JSON") from error

    @retry_api()
    def list_models(self) -> list[str]:
        """Fetch available model IDs from Groq."""
        try:
            response = self.http.get("/models")
        except httpx.TimeoutException as error:
            raise APIError("Groq request timed out") from error
        except httpx.HTTPError as error:
            raise APIError(f"network error: {error}") from error

        if response.is_error:
            raise APIError(
                f"Groq returned HTTP {response.status_code}: "
                f"{response.text[:400]}",
                response.status_code,
            )
        data = response.json()
        models = data.get("data", [])
        return sorted(
            m["id"] for m in models if isinstance(m, dict) and "id" in m
        )

    def stream(
        self,
        prompt: str,
        on_token: Callable[[str], None] | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Read Groq Server-Sent Events and yield text deltas through a callback."""
        chunks: list[str] = []
        try:
            with self.http.stream(
                "POST",
                "/chat/completions",
                json=self._request(prompt, True, max_tokens).model_dump(),
            ) as response:
                if response.is_error:
                    response.read()
                    raise APIError(
                        f"Groq returned HTTP {response.status_code}: "
                        f"{response.text[:400]}",
                        response.status_code,
                    )
                for line in response.iter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    payload = line.removeprefix("data:").strip()
                    if payload == "[DONE]":
                        break
                    try:
                        event = json.loads(payload)
                    except json.JSONDecodeError as error:
                        raise ResponseError("malformed SSE JSON") from error
                    choices = event.get("choices", [])
                    delta = choices[0].get("delta", {}) if choices else {}
                    token = delta.get("content") or ""
                    if token:
                        chunks.append(token)
                        if on_token:
                            on_token(token)
        except httpx.TimeoutException as error:
            raise APIError("Groq streaming request timed out") from error
        except httpx.HTTPError as error:
            raise APIError(f"streaming network error: {error}") from error
        return "".join(chunks)
