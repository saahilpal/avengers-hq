"""Reversible, diffable personal setup pack installer."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

PROFILES = {
    "minimal": ["conductor.md", "executor.md", "tester.md"],
    "full": ["conductor.md", "researcher.md", "architect.md", "executor.md", "reviewer.md", "security.md", "tester.md", "ops.md"],
    "security": ["conductor.md", "architect.md", "executor.md", "reviewer.md", "security.md", "tester.md"],
}


def install(root: Path, profile: str) -> Path:
    if profile not in PROFILES:
        raise ValueError(f"unknown profile: {profile}")
    source = root / "agents"
    target = root / ".workrig" / "setup" / profile
    target.mkdir(parents=True, exist_ok=True)
    for filename in PROFILES[profile]:
        source_file = source / filename
        if not source_file.is_file():
            raise FileNotFoundError(source_file)
        shutil.copy2(source_file, target / filename)
    skills_target = target / "skills"
    skills_target.mkdir(exist_ok=True)
    for skill in ("verification-before-completion", "tdd-blueprint", "security-audit"):
        source_skill = root / "skills" / skill / "SKILL.md"
        if source_skill.is_file():
            destination = skills_target / skill
            destination.mkdir(exist_ok=True)
            shutil.copy2(source_skill, destination / "SKILL.md")
    config_target = target / "config"
    config_target.mkdir(exist_ok=True)
    for filename in ("model_routes.toml", "policy.toml"):
        source_config = root / "config" / filename
        if source_config.is_file():
            shutil.copy2(source_config, config_target / filename)
    manifest = {"profile": profile, "agents": PROFILES[profile], "version": "1"}
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for client in ("claude", "codex", "agy"):
        client_dir = target / client
        client_dir.mkdir(exist_ok=True)
        (client_dir / "WORKRIG.md").write_text("Use the workrig Conductor as the only user-facing voice.\n", encoding="utf-8")
    return target


def remove(root: Path, profile: str) -> bool:
    target = root / ".workrig" / "setup" / profile
    if not target.is_dir():
        return False
    shutil.rmtree(target)
    return True

