# Marvels HQ — Company Board

| TaskID | Owner | Tier | Model (Cloud/Intern) | Objective | Plan | Step Budget | Stop Condition | Priority | Status | Lock | Acceptance Criteria (Frozen) | Outcome |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `HQ-003` | Nick Fury | Tier 3 | Cloud | Rebrand HQ to Marvels HQ (`marvels`), convert all 17 agents + Intern/Specialist units to Marvel superheroes, add deterministic `scripts/validate-hq.py`, and push `marvels-hq` to GitHub | Parallel subagent rebrand + deterministic validation + `gh repo create` | 20 | `scripts/validate-hq.py` exits 0, `bin/marvels` tested, pushed to `saahilpal/marvels-hq` | P0 | `done` | `released` | Zero old non-Marvel agent names in active roster, 17/17 15-section agents pass validator, `marvels`/`fury` CLI tested, pushed to GitHub | 18/18 agent files validated, `install.sh` + `fury` tested, pushed to GitHub |
