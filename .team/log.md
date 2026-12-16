# Marvels HQ — Decision & Audit Log

| Date | Actor | Decision / Event | Evidence / Reference |
| :--- | :--- | :--- | :--- |
| 2026-12-16 | Nick Fury | Initialized **Marvels HQ** (`marvels`) from Sutra AI blueprint, upgrading to Marvel superhero roster and deterministic `scripts/validate-hq.py` governance. | `.team/constitution.md` |
| 2026-12-16 | Nick Fury | Completed `HQ-003`: Rebranded HQ to **Marvels HQ** (`marvels`), converted all 17 agents + `Jarvis-Lite` + `Avengers-Reserve` to Marvel superheroes, added `install.sh`, `README.md`, and `scripts/validate-hq.py`. | `scripts/validate-hq.py` |
| 2026-12-16 | Nick Fury | Added automatic `low` / `medium` / `high` effort mode switching + `Jarvis-Lite` token-saver routing across `AGENTS.md`, `.team/constitution.md`, and `README.md`. | `AGENTS.md`, `.team/constitution.md` |
| 2026-12-16 | Nick Fury | Synthesized top AI agent harnesses (OpenHands, SWE-agent, Aider, Cline, OpenCode, Goose, MemGPT/Letta, Anthropic ACI) and modern AI engineering terms into `.team/book/harness-synthesis.md` and `README.md`. | `.team/book/harness-synthesis.md` |
| 2026-12-16 | Nick Fury | Added weekly self-improvement loop (`scripts/weekly-refresh.sh`, `scripts/install-weekly-cron.sh`, Constitution §12) with human approval gates on installs. | `scripts/weekly-refresh.sh` |
| 2026-12-16 | Punisher / Nick Fury | Created **Punisher** (`.agents/chaos/agents/punisher.md`) from `SnailSploit/Claude-Red` taxonomy; ran first gap audit (`.team/inbox/punisher.md`) and patched P0 hook path-traversal, 200-line memory cap, cron quoting, and weekly brief overwrite protection. | `.team/inbox/punisher.md` |
| 2026-12-16 | Nick Fury | Locked in plain, simple English communication rule and human-boss behavior standards in `AGENTS.md` and `.team/constitution.md`. | `AGENTS.md`, `.team/constitution.md` |
| 2026-12-16 | Nick Fury | Renamed HQ to **Avengers HQ** (`avengers`) with `avengers assemble` setup command and `avengers-hq` package. | `bin/avengers`, `package.json` |
| 2026-12-16 | Nick Fury | Added proactive edge-case & minimal-prompt ownership rule to `AGENTS.md` and `fury.md`. | `AGENTS.md`, `.agents/leadership/agents/fury.md` |
