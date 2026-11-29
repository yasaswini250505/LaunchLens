from __future__ import annotations

import functools
import time
from collections.abc import Callable
from typing import ParamSpec, TypeVar

from launchlens.errors import APIError

P = ParamSpec("P")
R = TypeVar("R")

RETRYABLE_STATUS_CODES = frozenset({408, 429, 500, 502, 503, 504})


def timed(function: Callable[P, R]) -> Callable[P, R]:
    """Record the last call duration in milliseconds on the wrapper."""

    @functools.wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        started = time.perf_counter()
        try:
            return function(*args, **kwargs)
        finally:
            wrapper.last_duration_ms = (time.perf_counter() - started) * 1000

    wrapper.last_duration_ms = 0.0
    return wrapper


def retry_api(attempts: int = 3):
    """Retry transient Groq API failures with a short linear backoff."""

    if attempts < 1:
        raise ValueError("attempts must be at least 1")

    def decorator(function: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(function)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            for attempt in range(attempts):
                try:
                    return function(*args, **kwargs)
                except APIError as error:
                    if (
                        error.status_code not in RETRYABLE_STATUS_CODES
                        or attempt == attempts - 1
                    ):
                        raise
                    time.sleep(0.2 * (attempt + 1))
            raise RuntimeError("unreachable")

        return wrapper

    return decorator
