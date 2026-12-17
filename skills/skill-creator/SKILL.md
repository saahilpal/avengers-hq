---
name: skill-creator
description: Author concise <=30-line SKILL.md playbooks with precise trigger descriptions and audit checks.
---
1. Write a specific `description:` trigger ("Use when...") so BM25 selects the skill accurately.
2. Keep instructions actionable and <=30 lines; move heavy logic into deterministic scripts.
3. Verify `audit_skills()` passes with zero line-cap or frontmatter errors.
