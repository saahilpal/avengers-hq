"""Tests for specialized sub-agents, internet access, deterministic routing, and lessons."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from workrig.agents import load_agents, render_agent_preamble, select_agent
from workrig.cli import main as cli_main
from workrig.lessons import add_lesson, load_lessons, reinforce_lesson
from workrig.orchestrator import orchestrate_parallel, orchestrate_run
from workrig.runner import RunAttempt, build_cli_command


def _init_repo(tmp: Path) -> None:
    for c in (
        ["git", "init"],
        ["git", "config", "user.email", "t@example.com"],
        ["git", "config", "user.name", "Tester"],
    ):
        subprocess.run(c, cwd=str(tmp), check=True, capture_output=True)
    (tmp / "app.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    (tmp / "tests").mkdir()
    (tmp / "tests" / "test_app.py").write_text(
        "import unittest\n\nfrom app import add\n\n\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(1, 2), 3)\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["git", "add", "app.py", "tests/test_app.py"],
        cwd=str(tmp),
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "commit", "-m", "init"], cwd=str(tmp), check=True, capture_output=True
    )


class SpecializedAgentsTests(unittest.TestCase):
    def test_1_all_specialized_agents_and_routing(self) -> None:
        agents = load_agents(ROOT)
        expected = {
            "architect",
            "backend",
            "frontend",
            "database",
            "security",
            "debugger",
            "tester",
            "devops",
            "performance",
            "researcher",
            "reviewer",
            "docs",
            "refactor",
            "ai_ml",
        }
        self.assertTrue(expected.issubset(set(agents.keys())))
        for ag in agents.values():
            if ag.name == "researcher":
                self.assertTrue(ag.internet_access)
            else:
                self.assertFalse(ag.internet_access)
            self.assertIn("World-#1", ag.sota_directive)

        self.assertEqual(
            select_agent(ROOT, "Audit JWT oauth security vulnerability").name,
            "security",
        )
        self.assertEqual(
            select_agent(ROOT, "Fix SQLite schema migration index").name, "database"
        )
        self.assertEqual(
            select_agent(ROOT, "Improve React UI css accessibility").name, "frontend"
        )
        self.assertEqual(
            select_agent(ROOT, "Research latest SOTA skill on internet").name,
            "researcher",
        )

        preamble = render_agent_preamble(agents["researcher"])
        self.assertIn("Internet Access: ENABLED", preamble)
        self.assertIn("World-#1", preamble)

    def test_2_internet_access_cli_flags(self) -> None:
        agy_restricted = build_cli_command(
            "agy", "hi", sandbox="seatbelt", internet_access=False
        )
        self.assertIn("--sandbox", agy_restricted)
        agy_open = build_cli_command(
            "agy", "hi", sandbox="seatbelt", internet_access=True
        )
        self.assertNotIn("--sandbox", agy_open)

        codex_sb = build_cli_command(
            "codex", "hi", sandbox="seatbelt", internet_access=True
        )
        self.assertIn("workspace-write", codex_sb)

    def test_3_simple_lesson_reinforcement(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            les_good = add_lesson(tmp, "Always index sqlite foreign keys")
            reinforce_lesson(tmp, les_good["id"], helpful=True)
            les_bad = add_lesson(tmp, "Bad advice")
            for _ in range(3):
                reinforce_lesson(tmp, les_bad["id"], helpful=False)
            remaining_ids = {r["id"] for r in load_lessons(tmp)}
            self.assertIn(les_good["id"], remaining_ids)
            self.assertNotIn(les_bad["id"], remaining_ids)

    def test_4_orchestrate_run_uses_agent_and_internet(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)
            captured: list[str] = []

            def fake_runner(**kwargs) -> RunAttempt:
                captured.append(kwargs["prompt"])
                wt = next(iter((tmp / ".worktrees").glob("wr-*-st-01")))
                (wt / "note.txt").write_text("audited\n", encoding="utf-8")
                return RunAttempt(
                    ok=True,
                    tier=kwargs["tier"],
                    cli=kwargs["cli"],
                    model=kwargs["model"],
                    stdout="ok",
                    stderr="",
                    returncode=0,
                    elapsed_s=0.1,
                )

            res = orchestrate_run(
                tmp,
                "Audit security policy and secrets",
                cli="agy",
                runner_override=fake_runner,
            )
            self.assertEqual(res["status"], "PASSED")
            self.assertEqual(res["agent"], "security")
            self.assertFalse(res["internet_access"])
            self.assertIn("Specialized Sub-Agent: security", captured[0])
            self.assertIn("Internet Access: RESTRICTED", captured[0])

    def test_5_cli_agents_and_parallel_routing(self) -> None:
        import io
        from contextlib import redirect_stdout

        with redirect_stdout(io.StringIO()):
            self.assertEqual(cli_main(["agents", "list"]), 0)
            self.assertEqual(cli_main(["agents", "info", "ai_ml"]), 0)
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _init_repo(tmp)

            def fake_runner(**kwargs) -> RunAttempt:
                return RunAttempt(
                    ok=True,
                    tier=kwargs["tier"],
                    cli=kwargs["cli"],
                    model=kwargs["model"],
                    stdout="ok",
                    stderr="",
                    returncode=0,
                    elapsed_s=0.05,
                )

            res = orchestrate_parallel(
                tmp,
                [
                    {
                        "subtask_id": "s1",
                        "goal": "Audit security auth",
                        "agent": "security",
                        "owned_files": [],
                    },
                    {
                        "subtask_id": "s2",
                        "goal": "Optimize database SQL index",
                        "owned_files": [],
                    },
                ],
                cli="agy",
                review=False,
                runner_override=fake_runner,
            )
            self.assertEqual(res["status"], "PASSED")
            subs = {s["subtask_id"]: s for s in res["subtasks"]}
            self.assertEqual(subs["s1"]["agent"], "security")
            self.assertEqual(subs["s2"]["agent"], "database")
            self.assertFalse(subs["s1"]["internet_access"])
            self.assertTrue(
                all(
                    isinstance(json.dumps(a.name), str)
                    for a in load_agents(tmp).values()
                )
            )
