"""Cheap goal-to-diff acceptance checks that prevent unrelated edits passing tests."""

from __future__ import annotations

import re


def required_identifiers(goal: str) -> list[str]:
    identifiers = re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(", goal)
    if identifiers:
        return identifiers
    return []


def accepts(goal: str, diff_text: str, loc_delta: int) -> bool:
    if loc_delta <= 0:
        return False
    identifiers = required_identifiers(goal)
    return not identifiers or any(re.search(rf"\b{re.escape(identifier)}\b", diff_text, re.IGNORECASE) for identifier in identifiers)

