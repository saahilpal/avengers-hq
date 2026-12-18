from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from workrig.cli import main as cli_main
from workrig.evals import run_eval_suite
from workrig.ollama import pick_default_model, run_ollama_agent
from workrig.queue import list_queue
from workrig.runner import RunAttempt
from workrig.tools import default_registry, line_hash


class OllamaAndCliTests(unittest.TestCase):
    def test_hashline_edit_and_shell_metachar_block(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "app.py").write_text(
                "def add(a, b):\n    return a - b\n", encoding="utf-8"
            )
            (root / "tests").mkdir()
            (root / "tests" / "test_app.py").write_text("pass\n", encoding="utf-8")
            reg = default_registry(
                root, {"read", "write"}, protected_tests=["tests/test_app.py"]
            )

            hl = reg.call("read_file", {"path": "app.py", "hashline": True})["result"]
            self.assertIn(f"2:{line_hash('    return a - b')}|    return a - b", hl)

            bad = reg.call(
                "hashline_edit",
                {
                    "path": "app.py",
                    "start_line": 2,
                    "end_line": 2,
                    "expected_hashes": ["000"],
                    "replacement": "    return a + b",
                },
            )
            self.assertEqual(bad["error"]["code"], "HASH_MISMATCH")

            prot = reg.call(
                "write_file", {"path": "tests/test_app.py", "content": "hacked"}
            )
            self.assertEqual(prot["error"]["code"], "PROTECTED_TEST")

            ok = reg.call(
                "hashline_edit",
                {
                    "path": "app.py",
                    "start_line": 2,
                    "end_line": 2,
                    "expected_hashes": [line_hash("    return a - b")],
                    "replacement": "    return a + b",
                },
            )
            self.assertTrue(ok["ok"])
            self.assertIn("return a + b", (root / "app.py").read_text(encoding="utf-8"))

            shell_block = reg.call("shell", {"command": "echo hi;rm -rf /"})
            self.assertEqual(shell_block["result"]["error"]["code"], "INVALID_INPUT")

    def test_ollama_agent_loop_with_tool_call_and_usage(self) -> None:
        self.assertEqual(
            pick_default_model(["qwen2.5:3b", "qwen3.5:9b-nvfp4"], effort="high"),
            "qwen3.5:9b-nvfp4",
        )
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "app.py").write_text("x = 1\n", encoding="utf-8")
            turns = iter(
                [
                    {
                        "prompt_eval_count": 100,
                        "eval_count": 25,
                        "message": {
                            "content": "",
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "write_file",
                                        "arguments": {
                                            "path": "app.py",
                                            "content": "x = 2\n",
                                        },
                                    }
                                }
                            ],
                        },
                    },
                    {
                        "prompt_eval_count": 120,
                        "eval_count": 15,
                        "message": {"content": "Updated x to 2."},
                    },
                ]
            )

            res = run_ollama_agent(
                ROOT,
                root,
                "Set x = 2",
                model="qwen3.5:9b-nvfp4",
                chat_fn=lambda *_: next(turns),
            )
            self.assertTrue(res["ok"])
            self.assertEqual(
                res["usage"],
                {"prompt_tokens": 220, "completion_tokens": 40, "total_tokens": 260},
            )
            self.assertEqual((root / "app.py").read_text(encoding="utf-8"), "x = 2\n")

    def test_eval_suite_and_cli_doctor_queue(self) -> None:
        def fake_runner(**kw: object) -> RunAttempt:
            import tempfile as _tf

            # Write a real helper file into the active worktree so no-op gate passes
            for cand in Path(_tf.gettempdir()).glob("tmp*/.worktrees/wr-*-st-01"):
                if cand.is_dir():
                    (cand / "app.py").write_text(
                        "def add(a, b):\n    return a + b\n\ndef subtract(a, b):\n    return a - b\n\ndef multiply(a, b):\n    return a * b\n",
                        encoding="utf-8",
                    )
            return RunAttempt(
                ok=True,
                tier="fast",
                cli=str(kw["cli"]),
                model="fake-model",
                stdout="done",
                stderr="",
                returncode=0,
                elapsed_s=0.05,
                usage={"total_tokens": 42},
            )

        report = run_eval_suite(cli="ollama", limit=2, runner_override=fake_runner)
        self.assertEqual(report["total"], 2)
        self.assertEqual(report["passed"], 2)
        self.assertEqual(report["total_tokens"], 84)
        self.assertEqual(report["provider_usage_events"], 2)

        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as td_doc:
            with (
                patch("workrig.cli._repo_root", return_value=Path(td_doc)),
                patch(
                    "workrig.cli.list_ollama_models", return_value=["qwen3.5:9b-nvfp4"]
                ),
                redirect_stdout(buf),
            ):
                rc = cli_main(["doctor"])
            self.assertEqual(rc, 0)
            doc = json.loads(buf.getvalue())
            self.assertTrue(doc["ollama"]["reachable"])

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
            with patch("workrig.cli._repo_root", return_value=repo):
                buf_q = io.StringIO()
                with redirect_stdout(buf_q):
                    self.assertEqual(cli_main(["queue", "enqueue", "Add helper"]), 0)
                self.assertEqual(len(list_queue(repo)), 1)


if __name__ == "__main__":
    unittest.main()
