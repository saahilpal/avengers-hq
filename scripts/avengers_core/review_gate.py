"""Independent fresh-context Hero Review Gate (`daredevil`, `hawkeye`, `panther`)."""

import json
import os
import re
import shlex
import subprocess

from .board_cas import send_typed_message
from .contracts import ToolResult, resolve_state_dir, sign_payload, truncate_head_tail
from .deslop import run_deslop
from .llm_wire import chat_completion, probe_secret
from .quarantine import safe_git_cmd
from .security_verify import check_frozen_and_ratchet, cmd_audit, cmd_verify


def run_independent_review(
    repo_root: str,
    hq_root: str,
    task_id: str,
    impl_hero: str,
    reviewer_hero: str = "daredevil",
    target_dir: str | None = None,
    checker_cmd: str | None = None,
    write_globs: list[str] | None = None,
    base_ref: str = "HEAD~1",
    require_diff: bool = False,
    llm_judge: bool = False,
) -> ToolResult:
    """Run fresh-context independent review (reviewer != implementer) and write SHA-bound receipt."""
    if not re.match(r"^[A-Za-z0-9._-]+$", task_id):
        return ToolResult(ok=False, error_code="INVALID_TASK_ID", data=task_id)
    if reviewer_hero.lower() == impl_hero.lower():
        return ToolResult(
            ok=False,
            error_code="REVIEWER_CONFLICT",
            data=f"Reviewer '{reviewer_hero}' cannot be the same Hero as implementer '{impl_hero}'.",
        )

    work_dir = target_dir or repo_root
    rev_h = safe_git_cmd(work_dir, "rev-parse", "HEAD")
    commit_sha = rev_h.stdout.strip() if rev_h.returncode == 0 else ""
    blocking: list[str] = []
    proof: list[str] = []
    if not commit_sha:
        blocking.append("Unable to resolve HEAD commit SHA")
    elif require_diff:
        base_sha = safe_git_cmd(work_dir, "rev-parse", base_ref).stdout.strip()
        if base_sha and base_sha == commit_sha:
            blocking.append(f"EMPTY_DIFF_FAIL: commit_sha equals base_ref ({base_ref})")

    dirty = safe_git_cmd(work_dir, "status", "--porcelain").stdout.strip()
    if dirty:
        blocking.append(f"Dirty working tree during review: {dirty[:120]}")

    if write_globs:
        from .mission import enforce_write_globs

        ok_g, viol = enforce_write_globs(work_dir, base_ref, write_globs)
        if not ok_g:
            blocking.append(f"Write glob violation: {viol}")
        else:
            proof.append("write_globs rc=0")

    frz = check_frozen_and_ratchet(work_dir, base_ref=base_ref)
    if not frz.ok:
        blocking.append(
            f"frozen/ratchet failed ({frz.error_code}): {str(frz.data)[:250]}"
        )
    else:
        proof.append("frozen_ratchet rc=0")

    if checker_cmd:
        try:
            parts = shlex.split(checker_cmd)
            if not parts:
                blocking.append("checker_cmd is empty")
            else:
                chk = subprocess.run(
                    parts,
                    cwd=work_dir,
                    check=False,
                    text=True,
                    capture_output=True,
                    timeout=120,
                )
                if chk.returncode != 0:
                    blocking.append(
                        f"checker_cmd failed (rc={chk.returncode}): {(chk.stdout + chk.stderr)[:300]}"
                    )
                else:
                    proof.append("checker_cmd rc=0")
        except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
            blocking.append(f"checker_cmd error: {exc}")
    else:
        ver = cmd_verify(work_dir, hq_root)
        if not ver.ok:
            blocking.append(f"verify failed ({ver.error_code}): {str(ver.data)[:300]}")
        else:
            proof.append("avengers verify rc=0")

    aud = cmd_audit(work_dir)
    if not aud.ok:
        blocking.append(f"audit failed ({aud.error_code}): {aud.data}")
    else:
        proof.append("avengers audit rc=0")

    slop = run_deslop(work_dir)
    if not slop.ok:
        blocking.append(f"de-slop failed ({slop.error_code}): {slop.data}")
    else:
        proof.append("avengers de-slop rc=0")

    if not blocking and llm_judge and require_diff:
        diff_txt = safe_git_cmd(work_dir, "diff", f"{base_ref}..HEAD").stdout
        if diff_txt.strip():
            capped_diff, _ = truncate_head_tail(diff_txt, max_chars=6000)
            wire_p = os.path.expanduser("~/.config/avengers/wire.json")
            cfg = {
                "adapter": "openai",
                "base_url": "http://127.0.0.1:11434/v1",
                "model": "qwen2.5:3b",
                "env_key": None,
            }
            if os.path.isfile(wire_p):
                try:
                    with open(wire_p, encoding="utf-8") as wf:
                        cfg = json.load(wf)
                except (OSError, json.JSONDecodeError):
                    pass
            j_prompt = (
                f"You are {reviewer_hero}, a skeptical fresh-context reviewer.\n"
                f"Proof: {proof}\nDiff:\n{capped_diff}\n\n"
                "Score 0..2 each for spec_alignment, edge_case_coverage, test_meaningfulness, maintainability_anti_slop.\n"
                'Respond ONLY JSON: {"scores": {"spec_alignment": 2, "edge_case_coverage": 2, "test_meaningfulness": 2, "maintainability_anti_slop": 2}, "blocking": []}'
            )
            jr = chat_completion(
                adapter_kind=cfg.get("adapter", "openai"),
                base_url=cfg.get("base_url", "http://127.0.0.1:11434/v1"),
                model=cfg.get("model", "qwen2.5:3b"),
                api_key=probe_secret(cfg.get("env_key")),
                prompt=j_prompt,
                max_tokens=400,
                timeout=30,
            )
            if jr.ok:
                m_j = re.search(r"\{[\s\S]*\}", (jr.data or {}).get("text", ""))
                if m_j:
                    try:
                        jobj = json.loads(m_j.group(0))
                        sc = jobj.get("scores") or {}
                        vals = [
                            int(sc.get(k, 0))
                            for k in (
                                "spec_alignment",
                                "edge_case_coverage",
                                "test_meaningfulness",
                                "maintainability_anti_slop",
                            )
                        ]
                        if min(vals) < 1 or sum(vals) < 6:
                            blocking.append(
                                f"LLM judge rubric failed ({sum(vals)}/8): {jobj.get('blocking', [])}"
                            )
                        else:
                            proof.append(f"llm_judge {sum(vals)}/8")
                    except (ValueError, TypeError, json.JSONDecodeError):
                        pass

    verdict = "APPROVE" if not blocking else "VETO"
    receipt = sign_payload(
        {
            "task_id": task_id,
            "verdict": verdict,
            "reviewer": reviewer_hero,
            "impl_hero": impl_hero,
            "commit_sha": commit_sha,
            "blocking_issues": blocking,
            "proof_checked": proof,
            "fresh_context": True,
        }
    )

    state_dir = resolve_state_dir(repo_root)
    rdir = os.path.join(state_dir, "reviews")
    os.makedirs(rdir, exist_ok=True)
    rpath = os.path.join(rdir, f"{task_id}.json")
    with open(rpath, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=2)

    if verdict != "APPROVE":
        send_typed_message(
            repo_root,
            from_hero=reviewer_hero,
            to_hero=impl_hero,
            msg_type="blocker",
            task_id=task_id,
            body=f"Review VETO by {reviewer_hero}: {'; '.join(blocking)}",
            reply_needed=True,
        )
        return ToolResult(ok=False, error_code="ASSURANCE_VETO", data=receipt)

    return ToolResult(ok=True, data=receipt)
