"""Retry utilities for LLM calls."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, TypeVar

T = TypeVar("T")


@dataclass(slots=True)
class RetryConfig:
    max_retries: int = 3
    backoff_seconds: float = 1.5
    multiplier: float = 2.0


class RetryHandler:
    def __init__(self, config: RetryConfig | None = None) -> None:
        self.config = config or RetryConfig()

    def run(self, func: Callable[[], T]) -> T:
        last_error: Exception | None = None
        delay = self.config.backoff_seconds
        for attempt in range(self.config.max_retries + 1):
            try:
                return func()
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if attempt >= self.config.max_retries:
                    break
                time.sleep(delay)
                delay *= self.config.multiplier
        assert last_error is not None
        raise last_error
