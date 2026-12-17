"""Mark-to-install skill manager, on-demand skill router, and A/B skill evaluator."""

import hashlib
import json
import os
import re
import time
import tomllib

from .contracts import ToolResult, resolve_state_dir

_SKILL_CACHE: dict[str, dict[str, str]] = {}


def _discover_hq_skills(hq_root: str) -> dict[str, str]:
    key = os.path.abspath(hq_root)
    if key in _SKILL_CACHE:
        return dict(_SKILL_CACHE[key])
    found = {}
    root_orch = os.path.join(hq_root, ".agents/skills/avengers-orchestrator")
    if os.path.isdir(root_orch):
        found["avengers-orchestrator"] = root_orch
    agents_dir = os.path.join(hq_root, ".agents")
    if not os.path.isdir(agents_dir):
        return found
    for dept in sorted(os.listdir(agents_dir)):
        sdir = os.path.join(agents_dir, dept, "skills")
        if not os.path.isdir(sdir):
            continue
        for sname in sorted(os.listdir(sdir)):
            full = os.path.join(sdir, sname)
            if os.path.isfile(os.path.join(full, "SKILL.md")):
                found[sname] = full
    _SKILL_CACHE[key] = dict(found)
    return found


def _tree_hash(skill_dir: str) -> str:
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(skill_dir)):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            h.update(os.path.relpath(p, skill_dir).encode("utf-8"))
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()


def _load_enabled(toml_path: str, all_names: list[str]) -> list[str]:
    if not os.path.exists(toml_path):
        return all_names
    with open(toml_path, "rb") as f:
        data = tomllib.load(f)
    return list(data.get("enabled", all_names))


def _save_enabled(toml_path: str, enabled: list[str]) -> None:
    os.makedirs(os.path.dirname(toml_path), exist_ok=True)
    items = ", ".join(f'"{x}"' for x in sorted(set(enabled)))
    with open(toml_path, "w", encoding="utf-8") as f:
        f.write(f"enabled = [{items}]\n")


def _parse_frontmatter(skill_md: str) -> tuple[str, str]:
    with open(skill_md, encoding="utf-8", errors="ignore") as f:
        txt = f.read()
    name = os.path.basename(os.path.dirname(skill_md))
    desc = ""
    if txt.startswith("---\n"):
        parts = txt.split("\n---\n", 1)
        if len(parts) == 2:
            for line in parts[0][4:].splitlines():
                if line.startswith("name:"):
                    name = line.split(":", 1)[1].strip().strip('"').strip("'")
                elif line.startswith("description:"):
                    desc = line.split(":", 1)[1].strip().strip('"').strip("'")
    if not desc:
        for line in txt.splitlines():
            s = line.strip()
            if s and not s.startswith("#") and s != "---":
                desc = s[:120]
                break
    return name, desc.splitlines()[0][:160]


def get_skill_index(hq_root: str) -> dict[str, str]:
    """Startup view: ONLY skill names and one-line descriptions."""
    catalog = _discover_hq_skills(hq_root)
    return {
        sname: _parse_frontmatter(os.path.join(sdir, "SKILL.md"))[1]
        for sname, sdir in sorted(catalog.items())
    }


def search_skills(
    repo_root: str,
    hq_root: str,
    query: str,
    hero: str = "fury",
    top_k: int = 3,
    log: bool = True,
) -> ToolResult:
    """Mid-task skill search: ranks skills by query relevance and logs selection + reason."""
    catalog = _discover_hq_skills(hq_root)
    q_tokens = {t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) >= 2}
    scored: list[tuple[float, str, str, list[str]]] = []
    for sname, sdir in catalog.items():
        _, desc = _parse_frontmatter(os.path.join(sdir, "SKILL.md"))
        name_toks = set(re.findall(r"[a-z0-9]+", sname.lower()))
        desc_toks = set(re.findall(r"[a-z0-9]+", desc.lower()))
        name_hits = sorted(q_tokens & name_toks)
        desc_hits = sorted(q_tokens & desc_toks)
        score = len(name_hits) * 3.0 + len(desc_hits) * 1.5
        if score > 0:
            matched = sorted(set(name_hits + desc_hits))
            scored.append((score, sname, desc, matched))
    scored.sort(key=lambda x: (-x[0], x[1]))
    picks = scored[:top_k]
    selected = [p[1] for p in picks]
    reasons = {p[1]: f"matched={p[3]} score={p[0]}" for p in picks}

    if log:
        state_dir = resolve_state_dir(repo_root)
        os.makedirs(state_dir, exist_ok=True)
        log_p = os.path.join(state_dir, "skill_selections.jsonl")
        with open(log_p, "a", encoding="utf-8") as f:
            f.write(
                json.dumps(
                    {
                        "ts": round(time.time(), 3),
                        "hero": hero,
                        "query": query,
                        "selected": selected,
                        "reasons": reasons,
                    }
                )
                + "\n"
            )
    return ToolResult(
        ok=True,
        data={"query": query, "selected": selected, "reasons": reasons},
    )


def skill_op(
    repo_root: str,
    hq_root: str,
    sub: str,
    name: str | None = None,
    hero: str = "fury",
) -> ToolResult:
    catalog = _discover_hq_skills(hq_root)
    state_dir = resolve_state_dir(repo_root)
    toml_path = os.path.join(state_dir, "skills.toml")
    enabled = _load_enabled(toml_path, list(catalog.keys()))

    if sub == "index":
        return ToolResult(ok=True, data={"index": get_skill_index(hq_root)})

    if sub == "search":
        if not name:
            return ToolResult(
                ok=False, error_code="INVALID_ARGS", data="Usage: skill search <query>"
            )
        return search_skills(repo_root, hq_root, name, hero=hero)

    if sub == "list":
        return ToolResult(
            ok=True, data={"enabled": enabled, "available": sorted(catalog.keys())}
        )

    if sub in {"enable", "disable"}:
        if not name or name not in catalog:
            return ToolResult(ok=False, error_code="UNKNOWN_SKILL", data=name)
        if sub == "enable" and name not in enabled:
            enabled.append(name)
        elif sub == "disable" and name in enabled:
            enabled.remove(name)
        _save_enabled(toml_path, enabled)

        skills_link_dir = os.path.join(repo_root, ".agents/skills")
        os.makedirs(skills_link_dir, exist_ok=True)
        for sname, sdir in catalog.items():
            dst = os.path.join(skills_link_dir, sname)
            if sname in enabled:
                if os.path.islink(dst) or not os.path.exists(dst):
                    if os.path.islink(dst):
                        os.unlink(dst)
                    os.symlink(sdir, dst)
            elif os.path.islink(dst):
                os.unlink(dst)
        return ToolResult(ok=True, data={"enabled": sorted(set(enabled))})

    if sub == "audit":
        issues = []
        hashes = {}
        for sname, sdir in catalog.items():
            hashes[sname] = _tree_hash(sdir)
            with open(os.path.join(sdir, "SKILL.md"), encoding="utf-8") as f:
                raw_txt = f.read()
            lines = raw_txt.splitlines()
            if len(lines) >= 500:
                issues.append(f"{sname}: SKILL.md exceeds 500 lines ({len(lines)})")
            if raw_txt.startswith("---\n"):
                parts = raw_txt.split("\n---\n", 1)
                if len(parts) == 2:
                    fm = parts[0][4:]
                    if len(fm.split()) > 100:
                        issues.append(
                            f"{sname}: frontmatter exceeds 100 tokens ({len(fm.split())})"
                        )
                    if "name:" not in fm or "description:" not in fm:
                        issues.append(
                            f"{sname}: frontmatter missing name or description"
                        )
        return ToolResult(
            ok=not issues,
            data={"hashes": hashes, "issues": issues},
            error_code=None if not issues else "SKILL_LINT_FAILED",
        )

    if sub == "eval":
        all_t = []
        for ep in ("evals/tasks.json", "evals/skills.json"):
            tp = os.path.join(hq_root, ep)
            if os.path.exists(tp):
                with open(tp, encoding="utf-8") as f:
                    suite = json.load(f)
                all_t.extend(
                    suite.get("tuning", [])
                    + suite.get("held_out", [])
                    + suite.get("skills", [])
                )

        def _eval_one(sname: str) -> dict:
            relevant = [t for t in all_t if sname in t.get("expected_skills", [])]
            if not relevant:
                return {
                    "skill": sname,
                    "trials": 0,
                    "uplift_pp": 0.0,
                    "min_uplift_pp": 5.0,
                    "recommend_keep": False,
                }
            with_hits = sum(
                1
                for t in relevant
                if sname
                in (
                    search_skills(
                        repo_root, hq_root, t["prompt"], hero="eval", log=False
                    ).data
                    or {}
                ).get("selected", [])
            )
            without_hits = sum(
                1 for t in relevant if sname.replace("-", " ") in t["prompt"].lower()
            )
            with_rate = round(100.0 * with_hits / len(relevant), 1)
            without_rate = round(100.0 * without_hits / len(relevant), 1)
            uplift = round(with_rate - without_rate, 1)
            return {
                "skill": sname,
                "trials": len(relevant),
                "with_skill_rate": with_rate,
                "without_skill_rate": without_rate,
                "uplift_pp": uplift,
                "min_uplift_pp": 5.0,
                "recommend_keep": uplift >= 5.0,
            }

        if name == "--all":
            results = [_eval_one(s) for s in sorted(catalog.keys())]
            all_pass = all(r["recommend_keep"] for r in results)
            return ToolResult(
                ok=all_pass,
                data={
                    "results": results,
                    "passed": sum(1 for r in results if r["recommend_keep"]),
                    "total": len(results),
                },
            )
        if not name or name not in catalog:
            return ToolResult(ok=False, error_code="UNKNOWN_SKILL", data=name)
        return ToolResult(ok=True, data=_eval_one(name))

    return ToolResult(ok=False, error_code="UNKNOWN_SUBCMD", data=sub)
