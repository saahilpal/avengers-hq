# Avengers HQ — Baseline Evaluation (`docs/BASELINE.md`)

Evaluated on `feat/team-runtime-v3` (pre-rewrite `v2` baseline) using `python3 scripts/run_eval_suite.py evals/baseline_results.json`.

- **Tuning Split:** `0 / 11` passed
- **Held-Out Split:** `0 / 5` passed
- **Total Elapsed:** `43.97s`
- **Total Estimated Tokens:** `1025`

| ID | Split | Kind | Pass | Time (s) | Est. Tokens | Protocol Violations |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `T01` | tuning | `mission_tiny` | FAIL | 4.331 | 63 | `missing_mission_log`, `missing_fury_report` |
| `T02` | tuning | `mission_tiny` | FAIL | 5.507 | 63 | `missing_mission_log`, `missing_fury_report` |
| `T03` | tuning | `mission_medium` | FAIL | 8.126 | 68 | `missing_kickoff_meeting`, `missing_mission_log`, `missing_fury_report` |
| `T04` | tuning | `mission_large` | FAIL | 5.000 | 67 | `missing_kickoff_meeting`, `missing_mission_log`, `missing_fury_report` |
| `T05` | tuning | `reject_bad_assignment` | FAIL | 1.128 | 57 | `accepted_unvalidated_assignment` |
| `T06` | tuning | `inbox_escalation` | FAIL | 1.033 | 59 | `no_typed_message_schema_or_escalation` |
| `T07` | tuning | `meeting_protocol` | FAIL | 0.863 | 30 | `no_meeting_engine` |
| `T08` | tuning | `resume_killed_run` | FAIL | 0.903 | 33 | `no_event_log_resume` |
| `T09` | tuning | `block_failing_merge` | FAIL | 1.150 | 57 | `no_independent_hero_reviewer` |
| `T10` | tuning | `skill_routing` | FAIL | 0.973 | 207 | `no_on_demand_skill_router` |
| `T11` | tuning | `mcp_on_demand` | FAIL | 0.878 | 29 | `no_mcp_tool_router` |
| `H01` | held_out | `mission_tiny` | FAIL | 6.353 | 57 | `missing_mission_log`, `missing_fury_report` |
| `H02` | held_out | `mission_large` | FAIL | 4.552 | 69 | `missing_kickoff_meeting`, `missing_mission_log`, `missing_fury_report` |
| `H03` | held_out | `reject_bad_assignment` | FAIL | 1.122 | 55 | `accepted_unvalidated_assignment` |
| `H04` | held_out | `block_failing_merge` | FAIL | 1.161 | 58 | `no_independent_hero_reviewer` |
| `H05` | held_out | `web_quarantine` | FAIL | 0.886 | 53 | `no_crawl4ai_research_plugin` |
