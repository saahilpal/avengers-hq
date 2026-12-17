---
name: prompt-engineering
description: Optimize LLM prompts for prefix caching, structured outputs, low token cost, and injection defense.
---
1. Keep system prompts static and <1,500 tokens; put dynamic context and timestamps in the user turn.
2. Enforce structured JSON schemas or constrained formats for machine-parsed outputs.
3. Wrap untrusted external data in random-nonce XML delimiters (`<untrusted_data>`).
