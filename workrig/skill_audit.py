"""Static provenance/security audit for local SKILL.md playbooks."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SkillAudit:
    name: str
    path: str
    duplicate: bool
    network: bool
    shell: bool
    secret_access: bool
    license_status: str


def _frontmatter(text: str, key: str) -> str:
    match = re.search(rf"^{key}:\s*(.+)$", text, re.MULTILINE)
    return match.group(1).strip().strip('"') if match else ""


def audit_skills(root: Path) -> list[SkillAudit]:
    results: list[SkillAudit] = []
    seen: set[str] = set()
    for path in sorted((root / "skills").glob("*/SKILL.md")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        name = _frontmatter(text, "name") or path.parent.name
        duplicate = name in seen or name != path.parent.name
        seen.add(name)
        lowered = text.lower()
        results.append(
            SkillAudit(
                name,
                str(path.relative_to(root)),
                duplicate,
                bool(re.search(r"https?://|curl\b|requests\b", lowered)),
                bool(re.search(r"\b(sh|bash|zsh|shell|exec|subprocess)\b", lowered)),
                bool(
                    re.search(r"secret|token|password|api[_ -]?key|credential", lowered)
                ),
                "unknown",
            )
        )
    return results


def approved(audit: SkillAudit) -> bool:
    return (
        audit.license_status in {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause"}
        and not audit.duplicate
    )
