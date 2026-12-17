---
name: webapp-testing
description: Verify web UIs and HTTP endpoints with headless browser or API smoke checks and zero console errors.
---
1. Start the app cleanly and verify HTTP 200 / expected JSON contracts.
2. Check DOM rendering, interactive flows, and console/network errors.
3. Tear down spawned server process groups (`-pgid`) on exit.
