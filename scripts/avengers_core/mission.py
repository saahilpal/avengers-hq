"""Single-prompt autonomous mission runner (`avengers run "<prompt>"` + `--resume`)."""

import json
import os
import subprocess
import sys
import uuid
from fnmatch import fnmatch

from .contracts import ToolResult, resolve_state_dir
from .memory_coala import memory_op
from .quarantine import safe_git_cmd
from .security_verify import cmd_verify
from .skills_mgr import _discover_hq_skills
from .swarm import merge_worker, spawn_worker

HERO_PATHS = {
    "fury": ".agents/leadership/agents/fury.md",
    "nick-fury": ".agents/leadership/agents/fury.md",
    "stark": ".agents/forge/agents/stark.md",
    "iron-man": ".agents/forge/agents/stark.md",
    "thor": ".agents/forge/agents/thor.md",
    "loki": ".agents/chaos/agents/loki.md",
    "widow": ".agents/chaos/agents/widow.md",
    "black-widow": ".agents/chaos/agents/widow.md",
    "punisher": ".agents/chaos/agents/punisher.md",
    "hulk": ".agents/chaos/agents/hulk.md",
    "spiderman": ".agents/research/agents/spiderman.md",
    "spider-man": ".agents/research/agents/spiderman.md",
    "strange": ".agents/research/agents/strange.md",
    "doctor-strange": ".agents/research/agents/strange.md",
    "cap": ".agents/product/agents/cap.md",
    "captain-america": ".agents/product/agents/cap.md",
    "shuri": ".agents/design/agents/shuri.md",
    "wanda": ".agents/design/agents/wanda.md",
    "scarlet-witch": ".agents/design/agents/wanda.md",
    "vision": ".agents/archive/agents/vision.md",
    "xavier": ".agents/archive/agents/xavier.md",
    "professor-x": ".agents/archive/agents/xavier.md",
    "wong": ".agents/archive/agents/wong.md",
    "daredevil": ".agents/assurance/agents/daredevil.md",
    "hawkeye": ".agents/assurance/agents/hawkeye.md",
    "panther": ".agents/assurance/agents/panther.md",
    "black-panther": ".agents/assurance/agents/panther.md",
}


def _jarvis_assist(hq_root: str, prompt: str) -> tuple[bool, str]:
    r = subprocess.run(
        [
            sys.executable,
            os.path.join(hq_root, "scripts/jarvis-lite.py"),
            prompt[:4000],
        ],
        check=False,
        text=True,
        capture_output=True,
    )
    if r.returncode == 0 and r.stdout.strip():
        return True, r.stdout.strip()[:1200]
    return False, ""


def compile_context_capsule(
    repo_root: str, hq_root: str, mission_id: str, node: dict
) -> str:
    """Write isolated Context Capsule: ONLY Hero .md + <=3 SKILL.md + top 5 CoALA memories."""
    state_dir = resolve_state_dir(repo_root)
    cap_dir = os.path.join(state_dir, "capsules", mission_id)
    os.makedirs(cap_dir, exist_ok=True)
    cap_path = os.path.join(cap_dir, f"{node['id']}.md")

    hero = node["hero"]
    hero_rel = HERO_PATHS.get(hero, ".agents/forge/agents/thor.md")
    hero_full = os.path.join(hq_root, hero_rel)
    parts = [f"# Context Capsule: {mission_id} / {node['id']} ({hero})\n"]
    if os.path.exists(hero_full):
        with open(hero_full, encoding="utf-8") as f:
            parts.append(f.read()[:2500])

    catalog = _discover_hq_skills(hq_root)
    for sname in node.get("skills", [])[:3]:
        sdir = catalog.get(sname)
        if sdir and os.path.exists(os.path.join(sdir, "SKILL.md")):
            with open(os.path.join(sdir, "SKILL.md"), encoding="utf-8") as f:
                parts.append(f"\n## Skill: {sname}\n" + f.read()[:2000])

    mem = memory_op(repo_root, "list", hero)
    entries = (mem.data or {}).get("entries", [])[:5]
    if entries:
        parts.append(
            "\n## Top CoALA Memories\n"
            + "\n".join(f"- {e[2]} (score={e[3]})" for e in entries)
        )

    with open(cap_path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts) + "\n")
    return cap_path


def plan_mission_dag(
    prompt: str, mission_id: str | None = None, tier: str = "auto"
) -> dict:
    mid = mission_id or f"m-{uuid.uuid4().hex[:8]}"
    low = prompt.lower()
    if tier == "auto":
        if any(
            k in low
            for k in ("summarize", "docstring", "fixture", "boilerplate", "format")
        ):
            tier = "0_jarvis"
        elif any(k in low for k in ("swarm", "parallel", "fullstack", "multi-service")):
            tier = "2_swarm"
        else:
            tier = "1_single"

    nodes = [
        {
            "id": "n1",
            "hero": "thor" if tier != "0_jarvis" else "jarvis-lite",
            "skills": ["tdd-synap-build", "python-craft"],
            "write_globs": ["*"],
            "acceptance_cmds": ["avengers verify"],
            "depends_on": [],
            "status": "pending",
        }
    ]
    return {
        "mission_id": mid,
        "prompt": prompt,
        "tier": tier,
        "max_depth": 4,
        "nodes": nodes,
    }


def enforce_write_globs(
    repo_root: str, base_ref: str, write_globs: list[str]
) -> tuple[bool, list[str]]:
    diff = safe_git_cmd(repo_root, "diff", "--name-only", f"{base_ref}..HEAD")
    porcelain = safe_git_cmd(repo_root, "status", "--porcelain")
    changed = {ln.strip() for ln in diff.stdout.splitlines() if ln.strip()}
    for ln in porcelain.stdout.splitlines():
        if len(ln) > 3:
            changed.add(ln[3:].strip().split(" -> ")[-1])
    violations = [
        f for f in sorted(changed) if not any(fnmatch(f, g) for g in write_globs)
    ]
    return len(violations) == 0, violations


def assurance_review(repo_root: str, hq_root: str) -> dict:
    dirty = safe_git_cmd(repo_root, "status", "--porcelain").stdout.strip()
    if dirty:
        return {
            "verdict": "VETO",
            "blocking_issues": [f"Dirty working tree during Assurance: {dirty[:120]}"],
        }
    ver = cmd_verify(repo_root, hq_root)
    if not ver.ok:
        return {"verdict": "VETO", "blocking_issues": [f"{ver.error_code}: {ver.data}"]}
    return {"verdict": "APPROVE", "blocking_issues": []}


def _save_mission(state_dir: str, dag: dict) -> str:
    mdir = os.path.join(state_dir, "missions")
    os.makedirs(mdir, exist_ok=True)
    p = os.path.join(mdir, f"{dag['mission_id']}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(dag, f, indent=2)
    return p


def run_mission(
    repo_root: str,
    hq_root: str,
    prompt: str,
    resume_id: str | None = None,
    node_cmds: dict[str, str] | None = None,
    tier: str = "auto",
) -> ToolResult:
    state_dir = resolve_state_dir(repo_root)
    if resume_id:
        mpath = os.path.join(state_dir, "missions", f"{resume_id}.json")
        if not os.path.exists(mpath):
            return ToolResult(ok=False, error_code="MISSION_NOT_FOUND", data=resume_id)
        with open(mpath, encoding="utf-8") as f:
            dag = json.load(f)
    else:
        dag = plan_mission_dag(prompt, tier=tier)

    jarvis_calls = 0
    total_nodes = len(dag["nodes"])
    # Stage 1: Jarvis-Lite Pre-Plan Repo Map
    repo_files = safe_git_cmd(repo_root, "ls-files").stdout[:2000]
    ok_j, map_summary = _jarvis_assist(
        hq_root,
        f"Summarize repo structure for mission '{dag['prompt']}':\n{repo_files}",
    )
    if ok_j:
        jarvis_calls += 1
        dag["repo_map_summary"] = map_summary

    base_head = safe_git_cmd(repo_root, "rev-parse", "HEAD").stdout.strip() or "HEAD"

    for node in dag["nodes"]:
        if node.get("status") in {"done", "NO_OP"}:
            continue
        cap_path = compile_context_capsule(repo_root, hq_root, dag["mission_id"], node)
        node["capsule"] = cap_path
        cmd = (node_cmds or {}).get(node["id"])

        if cmd == "NO_OP":
            node["status"] = "NO_OP"
            _save_mission(state_dir, dag)
            continue
        if cmd == "BLOCKED":
            node["status"] = "BLOCKED"
            _save_mission(state_dir, dag)
            return ToolResult(
                ok=False,
                error_code="SPEC_CONFLICT",
                data={"mission_id": dag["mission_id"], "node": node["id"]},
            )

        if cmd:
            sp = spawn_worker(repo_root, f"{dag['mission_id']}-{node['id']}", cmd)
            if not sp.ok:
                node["status"] = "failed"
                _save_mission(state_dir, dag)
                return ToolResult(ok=False, error_code=sp.error_code, data=sp.data)
            wt_dir = os.path.join(
                repo_root, ".worktrees", f"{dag['mission_id']}-{node['id']}"
            )
            ok_g, viol = enforce_write_globs(wt_dir, base_head, node["write_globs"])
            if not ok_g:
                node["status"] = "failed"
                _save_mission(state_dir, dag)
                return ToolResult(
                    ok=False, error_code="WRITE_GLOB_VIOLATION", data=viol
                )
            mg = merge_worker(repo_root, f"{dag['mission_id']}-{node['id']}")
            if not mg.ok:
                return mg
        elif dag["tier"] == "0_jarvis":
            ok_sub, out_sub = _jarvis_assist(hq_root, dag["prompt"])
            if ok_sub:
                jarvis_calls += 1
                node["output"] = out_sub

        node["status"] = "done"
        _save_mission(state_dir, dag)

    review = assurance_review(repo_root, hq_root)
    dag["assurance"] = review
    _save_mission(state_dir, dag)
    if review["verdict"] != "APPROVE":
        return ToolResult(ok=False, error_code="ASSURANCE_VETO", data=review)

    return ToolResult(
        ok=True,
        data={
            "mission_id": dag["mission_id"],
            "tier": dag["tier"],
            "jarvis_calls": jarvis_calls,
            "total_nodes": total_nodes,
            "verdict": "APPROVE",
        },
    )
