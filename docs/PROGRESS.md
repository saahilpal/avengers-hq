# Avengers HQ — Execution Progress (`feat/team-runtime-v3`)

- **Branch:** `feat/team-runtime-v3`
- **Status:** Step 6 (Verify & Ship)

## Checklist
- [x] **1. Audit:** `docs/AUDIT.md` (WORKS / PARTIAL / FAKE with throwaway repo evidence)
- [x] **2. Baseline:** `docs/BASELINE.md` & `evals/baseline_results.json` (11 tuning + 5 held-out)
- [x] **3. Research & Design:** Optional `crawl4ai==0.9.6` plugin, `docs/RESEARCH.md` & `docs/DESIGN.md`
- [x] **4. Build (all unit-tested):**
  - [x] State & events (`events.py`)
  - [x] Spawn contract (`contracts.py` + `swarm.py`)
  - [x] Typed inbox, delivery, escalation & 2-round meetings (`board_cas.py` + `meetings.py`)
  - [x] On-demand skill router & A/B eval (`skills_mgr.py`)
  - [x] Tools & MCP registry (`mcp_router.py`)
  - [x] Crawl4AI optional plugin (`research_crawl.py`)
  - [x] Independent fresh-context review gate (`review_gate.py` + `security_verify.py`)
  - [x] Self-improvement loop & CI (`evolve.py` + `.github/workflows/ci.yml`)
- [x] **5. Rewrite:** 15 `SKILL.md` files, 19 Hero files, and `README.md`
- [x] **6. Verify & Ship:** `ruff`, `validate-hq.py`, `test-hq-v2.py` (16/16), `run_eval_suite.py` (16/16), 3 end-to-end mission traces, clean-clone test, merge to `main` & push
