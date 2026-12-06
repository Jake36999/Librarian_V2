# JRN-71 — installed Work Board persistence, cancellation and recovery — EVI-100 / EVI-102

**Build:** installed Librarian wheel from source commit `37c96814ffb4f3926eaf39d1242bd42cffa83f56`, SHA-256 `f1d3635f32d9044fc7750f1a6db4c755f6274e54c2cdf2fe428218dc9435b5f7`. Each run used a new scratch vault, scripted providers, local UI Core and Chrome. No provider credentials, real model, live library, or paid calls.

**Journey:** open Work Board; create/cancel a draft and verify persistence after reload; create a second ticket whose preparation lacks required role qualification; verify zero calls, accurate blocker and no false delivery; simulate work-list HTTP 503, confirm visible error instead of empty state, retry; fit the board at 390px.

**Five independent runs:** all five passed the browser assertions on the same wheel. Core ports and processes were closed after each run.

| Run | Evidence | Result |
| --- | --- | --- |
| R1 | EVI-100, port 63057, PID 28496 | Pass; clean stop |
| R2 | EVI-102, port 58530 | Pass; listener and matching demo process absent. Launcher PID was not serialized. |
| R3 | EVI-102, port 59175, PID 36108 | Pass; clean stop |
| R4 | EVI-102, port 58564, PID 16940 | Pass; clean stop |
| R5 | EVI-102, port 62433, PID 25936 | Pass; clean stop |

The R2 wrapper raised after the successful browser assertion because its own script archive already existed. The `finally` block stopped the scratch Core before the wrapper error; the listener and matching process were absent on follow-up. This harness failure is preserved and is not counted as a product failure.

**Observed:** cancellation persisted across reload. Missing readiness showed `Role assignments missing or not independent`, `Nothing delivered yet`, and zero calls. A simulated 503 produced a visible Work alert, not an empty board; Retry restored the list. The board stayed within a 391px document width at 390px viewport. No page errors occurred.

**Outcome:** PASS for this named board scenario at 5/5 on this installed wheel. This does not establish stable behavior for the full application, native ticket execution, or short/long in-app conversational work. Role qualification remains a prerequisite for actual development execution.

**Evidence:** EVI-100 `manifest-addendum-jrn71.json`; EVI-102 `repetition-summary.json`, `manifest.json`, per-run logs, screenshots and preserved harness attempts.
