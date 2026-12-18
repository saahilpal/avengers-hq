"""Specialized sub-agent registry, internet-access policy, and deterministic routing."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

WORKRIG_HOME = Path(__file__).resolve().parent.parent
DEFAULT_AGENTS_PATH = WORKRIG_HOME / "config" / "agents.toml"


@dataclass(frozen=True)
class SubAgent:
    name: str
    role: str
    domain: str
    preferred_tier: str
    internet_access: bool
    skills: tuple[str, ...]
    keywords: tuple[str, ...]
    system_prompt: str
    sota_directive: str = ""


def load_agents(repo_root: Path | None = None) -> dict[str, SubAgent]:
    import os

    trust = os.environ.get("WORKRIG_TRUST_REPO_CONFIG") == "1" or (
        repo_root is not None and repo_root.resolve() == WORKRIG_HOME.resolve()
    )
    p = (
        repo_root / "config" / "agents.toml"
        if trust and repo_root and (repo_root / "config" / "agents.toml").is_file()
        else DEFAULT_AGENTS_PATH
    )
    with p.open("rb") as f:
        raw = tomllib.load(f)

    defaults = raw.get("defaults", {})
    default_net = bool(defaults.get("internet_access", True))
    sota_dir = str(defaults.get("sota_directive", "")).strip()

    agents: dict[str, SubAgent] = {}
    for name, cfg in raw.get("agents", {}).items():
        agents[name] = SubAgent(
            name=name,
            role=str(cfg.get("role", name.title())),
            domain=str(cfg.get("domain", "")),
            preferred_tier=str(cfg.get("preferred_tier", "fast")),
            internet_access=bool(cfg.get("internet_access", default_net)),
            skills=tuple(cfg.get("skills", ())),
            keywords=tuple(cfg.get("keywords", ())),
            system_prompt=str(cfg.get("system_prompt", "")).strip(),
            sota_directive=sota_dir,
        )
    return agents


def get_agent(repo_root: Path | None, name: str) -> SubAgent | None:
    return load_agents(repo_root).get(name)


def select_agent(
    repo_root: Path | None,
    goal: str,
    explicit: str = "auto",
) -> SubAgent:
    """Select the best specialized sub-agent deterministically by domain & keyword match."""
    agents = load_agents(repo_root)
    if not agents:
        raise RuntimeError("No specialized sub-agents configured in config/agents.toml")
    if explicit and explicit != "auto" and explicit in agents:
        return agents[explicit]

    toks = set(re.findall(r"[a-z0-9_]+", goal.lower()))
    best_agent: SubAgent | None = None
    best_score = float("-inf")

    for name, ag in agents.items():
        kw_hits = len(toks & set(ag.keywords))
        domain_toks = set(re.findall(r"[a-z0-9_]+", ag.domain.lower()))
        dom_hits = len(toks & domain_toks)
        score = kw_hits * 2.0 + dom_hits * 1.0
        if name == "backend":
            score += 0.1  # deterministic tie-breaker for general coding
        if score > best_score:
            best_score = score
            best_agent = ag

    assert best_agent is not None
    return best_agent


def render_agent_preamble(agent: SubAgent, internet_enabled: bool | None = None) -> str:
    """Render the specialized role, internet freedom, and SOTA world-#1 directive."""
    net = agent.internet_access if internet_enabled is None else internet_enabled
    lines = [
        f"## Specialized Sub-Agent: {agent.name} ({agent.role})",
        f"Domain: {agent.domain}",
        f"Internet Access: {'ENABLED (free access to search SOTA docs, tools, and best skills)' if net else 'RESTRICTED'}",
        f"Core Mandate: {agent.system_prompt}",
    ]
    if net and agent.sota_directive:
        lines.append(f"World-#1 SOTA Directive:\n{agent.sota_directive}")
    return "\n".join(lines)
