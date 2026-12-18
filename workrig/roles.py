"""Minimal core handoff contracts layered over the domain-agent registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .tools import validate_json


@dataclass(frozen=True)
class CoreRole:
    name: str
    preferred_tier: str
    token_budget: int
    output_schema: dict[str, Any]


ROLES = {
    "router": CoreRole("router", "fast", 1200, {"type": "object", "required": ["agent", "confidence"], "properties": {"agent": {"type": "string"}, "confidence": {"type": "number"}}}),
    "planner": CoreRole("planner", "fast", 2500, {"type": "object", "required": ["steps", "risks", "verify"], "properties": {"steps": {"type": "array"}, "risks": {"type": "array"}, "verify": {"type": "string"}}}),
    "executor": CoreRole("executor", "fast", 6000, {"type": "object", "required": ["status", "files_changed"], "properties": {"status": {"type": "string", "enum": ["passed", "blocked", "escalate"]}, "files_changed": {"type": "array"}}}),
    "reviewer": CoreRole("reviewer", "frontier", 3000, {"type": "object", "required": ["approved", "findings"], "properties": {"approved": {"type": "boolean"}, "findings": {"type": "array"}}}),
}


def validate_handoff(role: str, artifact: dict[str, Any]) -> None:
    if role not in ROLES:
        raise ValueError(f"unknown core role: {role}")
    validate_json(artifact, ROLES[role].output_schema)

