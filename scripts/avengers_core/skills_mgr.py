"""Mark-to-install skill manager backed by .hq/skills.toml + SHA-256 lockfile."""

import hashlib
import os
import tomllib

from .contracts import ToolResult, resolve_state_dir


def _discover_hq_skills(hq_root: str) -> dict[str, str]:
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


def skill_op(
    repo_root: str, hq_root: str, sub: str, name: str | None = None
) -> ToolResult:
    catalog = _discover_hq_skills(hq_root)
    state_dir = resolve_state_dir(repo_root)
    toml_path = os.path.join(state_dir, "skills.toml")
    enabled = _load_enabled(toml_path, list(catalog.keys()))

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
        if not name or name not in catalog:
            return ToolResult(ok=False, error_code="UNKNOWN_SKILL", data=name)
        return ToolResult(ok=True, data={"skill": name, "min_uplift_pp": 5.0})

    return ToolResult(ok=False, error_code="UNKNOWN_SUBCMD", data=sub)
