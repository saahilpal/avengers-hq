"""Deterministic token-budget helpers for bounded prompts and tool output."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Budget:
    input_tokens: int
    output_tokens: int

    @property
    def total(self) -> int:
        return self.input_tokens + self.output_tokens


def estimate_tokens(text: str) -> int:
    return max(1, (len(text) + 3) // 4)


def prune_text(text: str, max_tokens: int) -> str:
    if max_tokens < 1:
        return ""
    max_chars = max_tokens * 4
    if len(text) <= max_chars:
        return text
    marker = "\n...[truncated]...\n"
    available = max(0, max_chars - len(marker))
    head = available * 2 // 3
    tail = available - head
    return f"{text[:head]}{marker}{text[-tail:] if tail else ''}"


def fit_prompt(static_prefix: str, dynamic_context: str, budget: Budget) -> str:
    available = max(1, budget.input_tokens - estimate_tokens(static_prefix + "\n"))
    return static_prefix + "\n" + prune_text(dynamic_context, available)

