"""Deterministic verification suite for workrig Phase 1."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from workrig.blackboard import create_run, get_run_briefing, update_run, upsert_subtask
from workrig.context_slice import build_context_slice
from workrig.lessons import (
    add_lesson,
    load_lessons,
    promote_lesson,
    prune_lessons,
    search_lessons,
)
from workrig.orchestrator import (
    audit_skills,
    orchestrate_parallel,
    orchestrate_run,
    select_skills,
)
from workrig.policy_hook import (
    CircuitBreaker,
    build_clean_env,
    check_post_turn_diff_gate,
    check_pre_tool_use,
    consume_pause_receipt,
    issue_pause_receipt,
    snapshot_protected_tests,
)
from workrig.runner import (
    RunAttempt,
    build_cli_command,
    run_cascade,
    wrap_sandbox_and_unattended,
    write_claude_hook_settings,
)
from workrig.worktree import (
    apply_hashline_edit,
    branch_port,
    create_pre_ref,
    create_worktree,
    format_hashlines,
    git,
    rollback_run,
    shadow_snapshot,
)


def _init_repo(tmp: Path) -> None:
    for c in (
        ["git", "init"],
        ["git", "config", "user.email", "t@example.com"],
        ["git", "config", "user.name", "Tester"],
    ):
        subprocess.run(c, cwd=str(tmp), check=True, capture_output=True)
    (tmp / "app.py").write_text(
        "class Item:\n    pass\n\ndef add(a, b):\n    return a + b\n", encoding="utf-8"
    )
    (tmp / "caller.py").write_text(
        "from app import add\n\n\ndef run():\n    return add(1, 2)\n", encoding="utf-8"
    )
    (tmp / "tests").mkdir()
    (tmp / "tests" / "test_app.py").write_text(
        "import unittest\n\nfrom app import add\n\n\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(1, 2), 3)\n",
        encoding="utf-8",
    )
    (tmp / ".worktreeinclude").write_text(".env.local\n", encoding="utf-8")
    (tmp / ".env.local").write_text("LOCAL_FLAG=1\n", encoding="utf-8")
    subprocess.run(
        ["git", "add", "app.py", "caller.py", "tests/test_app.py", ".worktreeinclude"],
        cwd=str(tmp),
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "commit", "-m", "init"], cwd=str(tmp), check=True, capture_output=True
    )


class WorkrigPhase1Tests(unittest.TestCase):
    def test_1_worktree_isolation_and_shadow_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            wt = create_worktree(tmp, "wr-01", "st-01")
            self.assertTrue((wt / ".env.local").is_file())
            self.assertFalse((wt / ".env.local").is_symlink())
            port_txt = (wt / ".worktree-port").read_text(encoding="utf-8").strip()
            self.assertEqual(int(port_txt), branch_port("workrig/wr-01-st-01"))
            snap = shadow_snapshot(wt, "wr-01", turn=1)
            self.assertTrue(snap.startswith("turn-1:"))

    def test_2_context_slice_bounds(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            # Add enough lines in repo so slice falls within 150-400 lines
            (tmp / "extra.py").write_text(
                "\n".join(f"x_{i} = {i}" for i in range(180)) + "\n", encoding="utf-8"
            )
            sl = build_context_slice(tmp, "Fix add in app.py", target_files=["app.py"])
            lines = sl.splitlines()
            self.assertGreaterEqual(len(lines), 150)
            self.assertLessEqual(len(lines), 400)

    def test_3_policy_pretool_and_post_turn_gate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            protected = snapshot_protected_tests(tmp)
            self.assertIn("tests/test_app.py", protected)

            # PreToolUse blocks pre-existing test edits & forbidden commands
            ok1, _ = check_pre_tool_use(
                {"tool_input": {"path": "tests/test_app.py"}}, tmp, protected
            )
            self.assertFalse(ok1)
            ok2, _ = check_pre_tool_use(
                {"tool_input": {"command": "git push --force origin main"}},
                tmp,
                protected,
            )
            self.assertFalse(ok2)
            # PreToolUse allows adding a NEW test file
            ok_new, _ = check_pre_tool_use(
                {"tool_input": {"path": "tests/test_new.py"}}, tmp, protected
            )
            self.assertTrue(ok_new)

            # Exit code 2 check via subprocess
            p = subprocess.run(
                [sys.executable, "-m", "workrig.policy_hook"],
                input=json.dumps({"tool_input": {"command": "git reset --hard"}}),
                cwd=str(tmp),
                env={
                    **os.environ,
                    "PYTHONPATH": str(ROOT),
                    "WORKRIG_WORKTREE": str(tmp),
                },
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertEqual(p.returncode, 2)

            # Post-turn diff gate blocks modifying pre-existing test
            (tmp / "tests" / "test_app.py").write_text(
                "assert True\n", encoding="utf-8"
            )
            g_ok, g_msg, _ = check_post_turn_diff_gate(tmp, protected)
            self.assertFalse(g_ok)
            self.assertIn("HARD_DENY", g_msg)

            # Restore and verify >30% net file deletion triggers PAUSE_BEFORE
            git(tmp, "checkout", "--", "tests/test_app.py")
            (tmp / "app.py").unlink()
            (tmp / "caller.py").unlink()
            d_ok, d_msg, _ = check_post_turn_diff_gate(tmp, protected)
            self.assertFalse(d_ok)
            self.assertIn("PAUSE_BEFORE", d_msg)

    def test_4_clean_env_strips_secrets_keeps_cli_auth(self) -> None:
        old = os.environ.copy()
        try:
            os.environ["AWS_SECRET_ACCESS_KEY"] = "secret123"
            os.environ["DATABASE_URL"] = "postgres://user:pass@host/db"
            os.environ["MY_API_KEY"] = "tok123"
            clean = build_clean_env()
            self.assertNotIn("AWS_SECRET_ACCESS_KEY", clean)
            self.assertNotIn("DATABASE_URL", clean)
            self.assertNotIn("MY_API_KEY", clean)
            self.assertIn("HOME", clean)
            self.assertIn("PATH", clean)
            if shutil.which("agy"):
                r = subprocess.run(
                    ["agy", "--version"],
                    env=clean,
                    check=False,
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(r.returncode, 0, r.stderr)
            if shutil.which("codex"):
                r = subprocess.run(
                    ["codex", "--version"],
                    env=clean,
                    check=False,
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(r.returncode, 0, r.stderr)
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_5_cold_restart_cascade_and_r1_review(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            pre = create_pre_ref(tmp, "wr-cas")
            create_run(tmp, "wr-cas", "Add mul", "auto", "seatbelt", pre)
            wt = create_worktree(tmp, "wr-cas", "st-01")
            seen_prompts: list[str] = []

            def fake_runner(
                tier: str, cli: str, model: str, prompt: str, timeout_s: int
            ) -> RunAttempt:
                seen_prompts.append(prompt)
                if tier == "fast":
                    return RunAttempt(
                        False, tier, cli, model, "", "TIMEOUT", 124, 1.0, timed_out=True
                    )
                return RunAttempt(
                    True,
                    tier,
                    cli,
                    model,
                    "APPROVE\n- clean",
                    "",
                    0,
                    0.5,
                    timed_out=False,
                )

            attempts = run_cascade(
                tmp,
                wt,
                "wr-cas",
                "code",
                lambda mode, rejected: f"mode={mode};rejected={rejected}",
                runner_override=fake_runner,
            )
            self.assertEqual([a.tier for a in attempts], ["fast", "frontier"])
            self.assertTrue(attempts[-1].ok)
            self.assertIn("fast/", seen_prompts[1])

            # Orchestrator R=1 review integration
            def ok_orch_runner(
                tier: str, cli: str, model: str, prompt: str, timeout_s: int
            ) -> RunAttempt:
                if tier != "review":
                    (
                        wt_target := next(iter((tmp / ".worktrees").glob("wr-*-st-01")))
                        / "tests"
                        / "test_extra.py"
                    ).write_text(
                        "import unittest\n\n\nclass E(unittest.TestCase):\n    def test_ok(self):\n        self.assertEqual(2, 2)\n",
                        encoding="utf-8",
                    )
                    self.assertTrue(wt_target.is_file())
                return RunAttempt(
                    True, tier, cli, model, "APPROVE\n- Looks solid", "", 0, 0.2
                )

            res = orchestrate_run(
                tmp, "Add new test", review=True, runner_override=ok_orch_runner
            )
            self.assertEqual(res["status"], "PASSED", res)
            self.assertTrue(res["review"]["reviewed"])

    def test_6_rollback_restores_ref_and_kills_pgid(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            pre_sha = git(tmp, "rev-parse", "HEAD").stdout.strip()
            pre_ref = create_pre_ref(tmp, "wr-rb")
            create_run(tmp, "wr-rb", "Dirty run", "heavy", "seatbelt", pre_ref)
            wt = create_worktree(tmp, "wr-rb", "st-01")
            upsert_subtask(tmp, "st-01", "wr-rb", "fast", "agy", "RUNNING", str(wt))

            # Spawn a process group to verify -pgid kill
            proc = subprocess.Popen(
                [sys.executable, "-c", "import time; time.sleep(60)"],
                start_new_session=True,
            )
            from workrig.blackboard import update_run

            update_run(tmp, "wr-rb", pgid=proc.pid)

            # Dirty the main repo
            (tmp / "dirty.txt").write_text("oops\n", encoding="utf-8")
            rb = rollback_run(tmp, "wr-rb")
            self.assertEqual(rb["restored_sha"], pre_sha)
            self.assertTrue(rb["killed_pgid"])
            self.assertFalse((tmp / "dirty.txt").exists())
            self.assertFalse(wt.exists())
            proc.wait(timeout=5)

    def test_7_lessons_delta_fts5_and_ttl_prune(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            r1 = add_lesson(
                tmp, "Always pass env -i to worker subprocesses", origin="wr-1"
            )
            add_lesson(tmp, "Expired old rule", origin="wr-0", ttl_seconds=-10)
            hits = search_lessons(tmp, "env subprocesses")
            self.assertTrue(any(h["id"] == r1["id"] for h in hits))
            self.assertTrue(promote_lesson(tmp, r1["id"]))
            removed = prune_lessons(tmp)
            self.assertEqual(removed, 1)
            self.assertEqual(len(load_lessons(tmp, include_expired=True)), 1)

    def test_8_hashline_syntax_rollback_and_stale_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            hl = format_hashlines(tmp / "app.py")
            self.assertIn("[app.py#", hl)
            line5_hash = hl.splitlines()[5].split("|", 1)[0].split(":", 1)[1]
            # Bad syntax triggers SYNTAX_AUTO_ROLLBACK
            ok_syn, msg_syn = apply_hashline_edit(
                tmp, "app.py", 5, line5_hash, "    return a +"
            )
            self.assertFalse(ok_syn)
            self.assertIn("SYNTAX_AUTO_ROLLBACK", msg_syn)
            # Stale anchor rejected
            ok_stale, msg_stale = apply_hashline_edit(
                tmp, "app.py", 5, "0000", "    return a + b"
            )
            self.assertFalse(ok_stale)
            self.assertIn("STALE_ANCHOR", msg_stale)
            # Valid hashline edit succeeds
            ok_good, _ = apply_hashline_edit(
                tmp, "app.py", 5, line5_hash, "    return a + b + 0"
            )
            self.assertTrue(ok_good)

    def test_9_circuit_breaker_and_single_use_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            cb = CircuitBreaker()
            self.assertEqual(cb.record_call("read", {"path": "a.py"}), "OK")
            self.assertEqual(cb.record_call("read", {"path": "a.py"}), "OK")
            self.assertEqual(cb.record_call("read", {"path": "a.py"}), "NUDGE")
            for _ in range(3):
                state = cb.record_call("read", {"path": "a.py"})
            self.assertEqual(state, "STOP")
            self.assertFalse(cb.record_denial(False))
            self.assertFalse(cb.record_denial(False))
            self.assertTrue(cb.record_denial(False))

            rid = issue_pause_receipt(tmp, "delete", {"pct": 40})
            self.assertFalse(consume_pause_receipt(tmp, rid, "delete", {"pct": 99}))
            self.assertTrue(consume_pause_receipt(tmp, rid, "delete", {"pct": 40}))
            self.assertFalse(consume_pause_receipt(tmp, rid, "delete", {"pct": 40}))

    def test_10_parallel_worktrees_and_microvm_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            if not shutil.which("sbx") and not shutil.which("container"):
                with self.assertRaises(RuntimeError):
                    wrap_sandbox_and_unattended(["echo", "hi"], sandbox="microvm")

            def par_runner(
                tier: str, cli: str, model: str, prompt: str, timeout_s: int
            ) -> RunAttempt:
                if tier != "review":
                    for wt in (tmp / ".worktrees").glob("wr-*-st-*"):
                        if wt.name.endswith("st-01") and "app.py" in prompt:
                            (wt / "app.py").write_text(
                                "class Item:\n    pass\n\ndef add(a, b):\n    return a + b\n",
                                encoding="utf-8",
                            )
                        elif wt.name.endswith("st-02") and "caller.py" in prompt:
                            (wt / "caller.py").write_text(
                                "from app import add\n\n\ndef run():\n    return add(2, 3)\n",
                                encoding="utf-8",
                            )
                return RunAttempt(True, tier, cli, model, "APPROVE\n- ok", "", 0, 0.1)

            res = orchestrate_parallel(
                tmp,
                [
                    {
                        "subtask_id": "st-01",
                        "goal": "Update app.py",
                        "owned_files": ["app.py"],
                    },
                    {
                        "subtask_id": "st-02",
                        "goal": "Update caller.py",
                        "owned_files": ["caller.py"],
                    },
                ],
                review=True,
                runner_override=par_runner,
            )
            self.assertEqual(res["status"], "PASSED", res)
            self.assertEqual(res["overlap"], [])
            self.assertTrue(Path(res["merged_worktree"]).is_dir())

    def test_11_multi_run_cli_and_ci_repair(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)

            # Claude --settings hook wiring check
            sp = write_claude_hook_settings(tmp)
            claude_cmd = build_cli_command(
                "claude", "fix", settings_path=sp, max_turns=5
            )
            self.assertIn("--settings", claude_cmd)
            self.assertIn("--max-turns", claude_cmd)

            # Run 1: passes and creates an untracked test file (loc_delta > 0, visible to R=1 review)
            saw_diff_in_review: list[str] = []

            def run1_runner(
                tier: str, cli: str, model: str, prompt: str, timeout_s: int
            ) -> RunAttempt:
                if tier == "review":
                    saw_diff_in_review.append(prompt)
                    return RunAttempt(
                        True, tier, cli, model, "APPROVE\n- clean", "", 0, 0.1
                    )
                wt = next(iter((tmp / ".worktrees").glob("wr-*-st-01")))
                (wt / "tests" / "test_r1.py").write_text(
                    "import unittest\n\n\nclass R1(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(1, 1)\n",
                    encoding="utf-8",
                )
                return RunAttempt(True, tier, cli, model, "done", "", 0, 0.1)

            r1 = orchestrate_run(
                tmp, "Add test_r1", review=True, runner_override=run1_runner
            )
            self.assertEqual(r1["status"], "PASSED", r1)
            self.assertGreater(r1["metrics"]["loc_delta"], 0)
            self.assertIn("test_r1.py", saw_diff_in_review[0])

            # Run 2: fails verify on first turn, then repairs on CI_VERIFY_FAILED retry
            def run2_runner(
                tier: str, cli: str, model: str, prompt: str, timeout_s: int
            ) -> RunAttempt:
                if tier == "review":
                    # Fail-closed check: non-APPROVE response rejects
                    return RunAttempt(
                        True, tier, cli, model, "LGTM looks fine", "", 0, 0.1
                    )
                wt = Path(get_run_briefing(tmp)["subtasks"][-1]["worktree_path"])
                if "CI_VERIFY_FAILED" in prompt:
                    (wt / "new_mod.py").write_text("VALUE = 42\n", encoding="utf-8")
                else:
                    (wt / "new_mod.py").write_text("VALUE =\n", encoding="utf-8")
                return RunAttempt(True, tier, cli, model, "ok", "", 0, 0.1)

            r2 = orchestrate_run(
                tmp, "Add new_mod", review=True, runner_override=run2_runner
            )
            # R=1 review returned "LGTM looks fine" (not starting with APPROVE) -> fail-closed FAILED
            self.assertEqual(r2["status"], "FAILED", r2)
            self.assertIn("R=1 Review Rejected", r2["verify"])

            # Both runs must retain their own subtask rows (no st-01 PK collision)
            b1 = get_run_briefing(tmp, r1["run_id"])
            b2 = get_run_briefing(tmp, r2["run_id"])
            self.assertEqual(len(b1["subtasks"]), 1)
            self.assertEqual(len(b2["subtasks"]), 1)
            self.assertNotEqual(
                b1["subtasks"][0]["worktree_path"], b2["subtasks"][0]["worktree_path"]
            )

            # Rollback Run 2 must NOT delete Run 1's worktree
            rollback_run(tmp, r2["run_id"])
            self.assertTrue(Path(r1["worktree"]).exists())

    def test_12_skills_bm25_audit_usd_cap_and_parallel_merge(self) -> None:
        self.assertEqual(audit_skills(), [])
        picks = select_skills("Debug broken UI layout and security validation", limit=3)
        self.assertEqual(len(picks), 3)
        joined = "\n".join(picks)
        self.assertTrue(
            "security-audit" in joined
            or "frontend-design" in joined
            or "debugging" in joined
        )

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            pre = create_pre_ref(tmp, "wr-cap")
            create_run(tmp, "wr-cap", "Expensive run", "auto", "seatbelt", pre)
            update_run(tmp, "wr-cap", spend_usd=5.00)
            wt = create_worktree(tmp, "wr-cap", "st-01")
            attempts = run_cascade(
                tmp,
                wt,
                "wr-cap",
                "code",
                lambda mode, rejected: "prompt",
                runner_override=lambda **kw: RunAttempt(
                    True, "fast", "agy", "m", "ok", "", 0, 0.1
                ),
            )
            self.assertEqual(len(attempts), 1)
            self.assertIn("HARD_USD_CAP_REACHED", attempts[0].stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
