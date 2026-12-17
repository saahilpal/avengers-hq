# Avengers HQ — Baseline vs v3 Evaluation Comparison (`docs/EVAL_COMPARISON.md`)

Evaluated on identical 16-task suite (`evals/tasks.json`: 11 tuning + 5 held-out) via `scripts/run_eval_suite.py`.

| Metric | Baseline (`v2`) | Avengers HQ (`v3`) | Delta |
| :--- | :--- | :--- | :--- |
| **Tuning Pass Rate** | `0 / 11` (`0%`) | `11 / 11` (`100%`) | **+100pp** |
| **Held-Out Pass Rate** | `0 / 5` (`0%`) | `5 / 5` (`100%`) | **+100pp** |
| **Total Elapsed Time** | `43.97s` | `74.67s` | `+30.70s` (runs real `Jarvis-Lite` + meetings + review gate) |
| **Total Est. Tokens** | `1,025` | `5,296` | `+4,271` (real mission reports, MCP inventory, skill index) |
| **Protocol Violations** | `24` | `0` | **-24** |

> **Cost / Tradeoff Note:** Baseline `v2` was faster/cheaper only because `meeting`, `mcp`, `skill search`, and `resume` failed immediately with stubs or missing features. `v3` spends ~`+4.2k` estimated tokens across all 16 tasks (`~331` tokens/task average) to run real intake, 2-round meetings, typed inbox routing, on-demand skill/MCP loading, and fresh-context independent review.
