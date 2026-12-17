---
name: browser-qa-verify
description: Run live browser QA with Playwright ARIA snapshots, console/network error checks, and core web vitals.
---

# browser-qa-verify

## When to Use
Verifying rendered web UI, forms, modals, navigation, or layout regressions.

## When Not to Use
CLI-only tools or backend libraries with no web UI.

## Steps
1. **Test live rendered pages in a real headless browser, not just static HTML.** *Why:* Catches hydration, layout, and JS runtime errors.
2. **Assert zero `console.error`, zero 5xx network responses, and clean ARIA roles.** *Why:* Catches silent frontend failures.
3. **Check mobile and desktop viewports for overflow and tap targets.** *Why:* Prevents broken responsive layouts.

## Common Mistakes
Assuming `tsc` or unit tests prove the UI renders cleanly.

## How to Check
Playwright QA check exits `0` with 0 console/network/a11y errors.

## Example
Load `/login`, submit empty form, assert ARIA error message and 0 console errors.
