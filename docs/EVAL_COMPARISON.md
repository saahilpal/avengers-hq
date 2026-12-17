# Avengers HQ — Baseline vs v3 Evaluation Comparison (`docs/EVAL_COMPARISON.md`)

Evaluated on identical 16-task suite (`evals/tasks.json`: 11 tuning + 5 held-out) via `scripts/run_eval_suite.py`.

| Metric | Baseline (`v2`) | Avengers HQ (`v3`) | Delta |
| :--- | :--- | :--- | :--- |
| **Tuning Pass Rate** | `0 / 11` (`0%`) | `11 / 11` (`100%`) | **+100pp** |
| **Held-Out Pass Rate** | `0 / 5` (`0%`) | `5 / 5` (`100%`) | **+100pp** |
| **Total Elapsed Time** | `43.97s` | `42.07s` | **-1.90s faster** (parallel DAG + `qwen2.5:3b` @ 68.2 tok/s) |
| **Total Est. Tokens** | `1,025` | `5,269` | `+4,244` (real mission reports, MCP inventory, skill index) |
| **Protocol Violations** | `24` | `0` | **-24** |
| **Skill Eval (`--all`)** | `0 / 15` | `17 / 17` | **100% >= +5.0pp uplift** |
