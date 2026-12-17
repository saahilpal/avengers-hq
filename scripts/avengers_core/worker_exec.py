"""Real-world worker executor: runs inside an isolated worktree using wired LLM or CLI harness."""

import json
import os
import re
import sys

from .contracts import ToolResult
from .llm_wire import chat_completion, probe_secret
from .quarantine import safe_git_cmd, safe_rel_path


def _load_wire_config() -> dict:
    p = os.path.expanduser("~/.config/avengers/wire.json")
    if os.path.isfile(p):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            pass
    return {
        "adapter": "openai",
        "base_url": "http://127.0.0.1:11434/v1",
        "model": "qwen2.5:3b",
        "env_key": None,
    }


def run_llm_worker(work_dir: str, capsule_path: str, goal: str) -> ToolResult:
    """Use wired LLM to propose minimal JSON file edits, apply safely, and commit in worktree."""
    cfg = _load_wire_config()
    api_key = probe_secret(cfg.get("env_key"))
    files = safe_git_cmd(work_dir, "ls-files").stdout.splitlines()[:40]
    snippets = []
    for rel in files[:6]:
        if rel.endswith((".py", ".js", ".ts", ".md")) and os.path.isfile(
            os.path.join(work_dir, rel)
        ):
            with open(
                os.path.join(work_dir, rel), encoding="utf-8", errors="ignore"
            ) as f:
                snippets.append(f"### {rel}\n{f.read()[:1500]}")

    prompt = (
        f"You are a coding Hero inside an isolated Git worktree.\n"
        f"Goal: {goal}\n"
        f"Files:\n" + "\n".join(snippets) + "\n\n"
        'Respond ONLY with valid JSON: {"edits": [{"path": "relative/file.py", "content": "full file content"}], "commit_msg": "short msg"}.'
    )
    res = chat_completion(
        adapter_kind=cfg.get("adapter", "openai"),
        base_url=cfg.get("base_url", "http://127.0.0.1:11434/v1"),
        model=cfg.get("model", "qwen2.5:3b"),
        api_key=api_key,
        prompt=prompt,
        max_tokens=1200,
        timeout=60,
    )
    if not res.ok:
        return res
    raw = (res.data or {}).get("text", "").strip()
    m = re.search(r"\{[\s\S]*\}", raw)
    if not m:
        return ToolResult(ok=False, error_code="WORKER_BAD_JSON", data=raw[:300])
    try:
        plan = json.loads(m.group(0))
    except json.JSONDecodeError as exc:
        return ToolResult(ok=False, error_code="WORKER_BAD_JSON", data=str(exc))

    edits = plan.get("edits") or []
    for ed in edits:
        rel = str(ed.get("path", ""))
        if not rel:
            continue
        full = safe_rel_path(work_dir, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(str(ed.get("content", "")))
        safe_git_cmd(work_dir, "add", rel)
    if edits:
        msg = str(plan.get("commit_msg") or "Apply Hero edit")[:72]
        safe_git_cmd(work_dir, "commit", "-m", msg)
    return ToolResult(ok=True, data={"applied": len(edits), "capsule": capsule_path})


def main() -> int:
    if len(sys.argv) < 4:
        print("Usage: worker_exec.py <work_dir> <capsule_path> <goal>", file=sys.stderr)
        return 1
    res = run_llm_worker(sys.argv[1], sys.argv[2], sys.argv[3])
    print(res.to_json())
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
