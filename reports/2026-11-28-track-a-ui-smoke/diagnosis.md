# Track A / Sprint A1 Diagnosis: Audited Predicate Inspector Smoke Timeouts

**Date:** 2026-11-28  
**Branch / Base:** `feat/track-a-ui-smoke` off `c22781f`  
**Verdict:** **Timing flake** (present before and after `b17a6ff`), not a regression introduced by `b17a6ff`.

---

## 1. Flake vs. Regression (3x Consecutive Repeats)

Running `node ui/run-smoke.mjs` with unchanged 30 s timeouts (`TMP=G:/Librarian-work/tmp`, `TEMP=G:/Librarian-work/tmp`, `LIBRARIAN_SMOKE_PYTHON=D:/Librarian_V2/.venv/Scripts/python.exe`):

| Commit | Run 1 | Run 2 | Run 3 | Prior recorded runs |
|---|---|---|---|---|
| `3d89b94` | **FAIL** step 54 (`smoke.mjs:1335`: `expected: opening the skeleton reads it once`) | **FAIL** step 54 (`smoke.mjs:1323`: `.lib-refusal-details summary` detached from DOM) | **PASS** 56/56 | 1/1 PASS (`smoke-3d89b94.log`) |
| `b17a6ff` | **PASS** 56/56 | **PASS** 56/56 | **PASS** 56/56 | 0/1 FAIL step 54 (`smoke-b17a6ff.log`, `smoke.mjs:1321`) |
| `c22781f` | **PASS** 56/56 | **PASS** 56/56 | **PASS** 56/56 | Prior fails on `75d9e3c` (`smoke.mjs:994`), `3f61202` (`smoke.mjs:1321`), `ui-smoke3.log` (`smoke.mjs:994`) |

Logs saved under `G:/Librarian-work/tmp/a1-{3d89b94,b17a6ff,c22781f}-r{1,2,3}.log`.  
`3d89b94` failed 2 of 3 consecutive runs in the audited predicate inspector (at `smoke.mjs:1335` and `smoke.mjs:1323`), while `b17a6ff` passed 3 of 3 in this batch after failing once earlier (`smoke-b17a6ff.log` at `smoke.mjs:1321`). `git diff 3d89b94..b17a6ff` touched only `folders.py`, `ingest-folder.yaml`, `actions.yaml`, `docs/`, and Python tests—zero `ui/` or SSE/Core HTTP files.

---

## 2. Root Cause (Proven by Playwright Trace + Core HTTP Request Logs)

No server or SSE bug in `src/resource_librarian/app.py` or `tests/ui_demo_core.py` is implicated (`GET /api/state` returns HTTP 200 in ~235 ms; `/api/events` opens cleanly and delivers events). The root cause is a client-side race between two mechanisms:

1. **Redundant `this.refresh()` on initial `EventSource.onopen` (`ui/src/main.ts:424-435`):**
   - `App.start()` awaits `this.refresh()` (`GET /api/state`), which calls `this.setSession(this.state.session ?? null)` → `this.chat.renderPlan(session)`, rendering `.lib-predicate-inspector` into the DOM.
   - Immediately afterward, `App.start()` opens `this.api.events(...)` (`new EventSource(...)`).
   - When `EventSource.onopen` fires asynchronously (~5–15 ms later), the `live => { ... if (live) void this.refresh(); }` callback fires a **second** `GET /api/state` (~235 ms round-trip on Windows).
2. **Destructive full DOM rebuild of `.lib-predicate-inspector` without state preservation (`ui/src/chat.ts:554-776`, `908-958`):**
   - `renderPlan(session)` calls `clear(this.plan, ...)` on every state update, detaching and recreating the entire `.lib-predicate-inspector` subtree:
     - `inspectorActions()` (`ui/src/chat.ts:717-754`) does not persist the `"Evidence needed for ${requirement}"` input or `"Reason for rejecting ${id}"` input, and constructs both `"Request evidence"` and `"Reject"` buttons with `disabled: true`.
     - `reviseForm()` (`ui/src/chat.ts:621-645`) keys `this.drafts` only by `rid` (not scoped by `sessionId`) and deletes the draft on click *before* `inspectorAction()` resolves—losing the draft if the request fails or is refused.
     - `this.disclosures` (`ui/src/chat.ts:607`) is not scoped by `sessionId`.
     - `actionStatus` (`ui/src/chat.ts:587`) is recreated empty on every `renderPlan()`, discarding any displayed refusal (`refusalView`) or error (`smoke.mjs:1322-1325`).
     - `skeletonView()` (`ui/src/chat.ts:648-664`) calls `if ((view as HTMLDetailsElement).open) void load();` on every rebuild, issuing a duplicate `GET /api/session/skeleton` if a refresh lands while the disclosure is open (`smoke.mjs:1335`).

---

## 3. Pinned Reproduction Evidence (Both Timeout Signatures + Natural Failure)

All traces and logs are stored in `G:/Librarian-work/tmp/` (`demo_core_logged.py` + `repro_trace.mjs`):

### A. Natural un-throttled reproduction (`trace-natural.zip`, `trace-natural-client.jsonl`, `trace-natural-http.jsonl`)
Reproduced naturally on iteration 1 after `page.reload()`:
- `t=6646 ms`: Initial `GET /api/state` returns `200` (`.lib-predicate-inspector` rendered).
- `t=6648 ms`: `EventSource` created (`/api/events?token=demo&since=5&epoch=bUf1TRnhuyllSwBX`).
- `t=6653 ms`: `EventSource_open` fires → `t=6654 ms` starts 2nd `GET /api/state`.
- `t=6863 ms`: Smoke fills `"a second quote"` and clicks `"Request evidence"` → `POST /api/tool/request_evidence` (mocked refusal).
- `t=6873 ms`: Mocked refusal returns `200` → `t=6874 ms` `.lib-inspector-action-status` renders `refused (AUDIT_EVENT_INVALID)` and `<details class="lib-refusal-details">`.
- `t=6893 ms`: 2nd `GET /api/state` returns `200` → `t=6893-6894 ms` `renderPlan()` replaces `.lib-plan` (`removed=7, added=7`, `inpVal=""`, `btnDisabled=true`), destroying `.lib-refusal-details`.
- `t=36906 ms`: `TimeoutError: page.click: Timeout 30000ms exceeded` waiting for `.lib-predicate-inspector .lib-refusal-details summary`.

### B. Signature 1 — `ui/smoke.mjs:1321` disabled `Request evidence` button (`trace-sig1.zip`, `trace-sig1-client.jsonl`, `trace-sig1-http.jsonl`)
When the 2nd `GET /api/state` completes after `page.fill` (`"a second quote"`) and before/during `page.click`:
- `t=5348 ms`: Initial `GET /api/state` `200` (`.lib-predicate-inspector` rendered).
- `t=5360 ms`: `EventSource_open` fires → starts 2nd `GET /api/state`.
- `t=5556 ms`: `inpBefore="a second quote"`, `btnBefore=false` (enabled).
- `t=5804 ms`: 2nd `GET /api/state` `200` → `t=5805 ms` `renderPlan()` clears `.lib-plan` → `inpVal=""`, `btnDisabled=true`.
- Playwright's `page.click` logs:
  `locator resolved to <button class="lib-ghost">Request evidence</button>` → `element was detached from the DOM, retrying` → `locator resolved to <button disabled class="lib-ghost">Request evidence</button>` → `element is not enabled` → `TimeoutError`.

### C. Signature 2 — `ui/smoke.mjs:994` `/api/tool/request_evidence` `waitForResponse` timeout (`trace-sig2.zip`, `trace-sig2-client.jsonl`, `trace-sig2-http.jsonl`)
In `ui/smoke.mjs:993-999`:
```js
await page.fill(`input[aria-label='Evidence needed for R1']`, "a second independent quote");
const evidenceRequest = page.waitForResponse((r) => r.url().endsWith("/api/tool/request_evidence") && ...);
const inspectorRefresh = page.waitForResponse((r) => r.url().endsWith("/api/tool/session_status") && ...);
await page.click(".lib-predicate-inspector button:has-text('Request evidence')");
await Promise.all([evidenceRequest, inspectorRefresh]);
```
- Line 994 starts `evidenceRequest`'s 30,000 ms timer *before* `await page.click(...)` at line 998, and `Promise.all` is not awaited until line 999.
- When the 2nd `GET /api/state` (`t=5239 ms` in `trace-sig2`) resets `<input>` to `""` and `<button>` to `disabled` right before `page.click` completes, `await page.click(...)` stalls waiting for the disabled button to become enabled, so `evidenceRequest` (started 2 ms earlier) rejects first as an **unhandled promise rejection** (`triggerUncaughtException` at `smoke.mjs:994:30` / `repro_trace.mjs:258:34`), matching `smoke-75d9e3c.log:335-343` and `ui-smoke3.log:362-370` byte for byte.

---

## 4. DeepInfra Consultation Status

- Preflight `--dry-run` against `Qwen/Qwen3-Coder-480B-A35B-Instruct-Turbo` (`scripts/delegate_deepinfra.py`) computed `estimated_input_tokens: 66246`, `preflight_reserve_usd: 0.0239698`.
- Live execution timed out after 60 s waiting on the host unsandboxed permission prompt; per policy, it was not circumvented. Ledger `G:/Librarian-work/2026-11-28-budget-ledger.json` remains at `$0.00` spent (`calls: []`).

---

## 5. Sprint A2 Fix Plan

1. **`ui/src/chat.ts`:**
   - Scope inspector state (`disclosures`, `drafts`, refusal/error `actionStatus`, and `skeletonCache`) by `sessionId` (and `requirement` / `artifactId`).
   - Persist `request_evidence` input draft (`${sessionId}:evidence:${requirement}`) and `reject_artifact` reason draft (`${sessionId}:reject:${requirement}:${artifactId}`) across `renderPlan()` rebuilds, restoring `input.value` and initial `button.disabled` state (`!input.value.trim()`).
   - Clear drafts **only on successful response** (`!out.error && !out.refused`), keeping drafts intact on refusal or error for retry (including `reviseForm` / `set_requirement`).
   - Persist `actionStatus` (refusal / error view) per `${sessionId}:${requirement}` across `renderPlan()` rebuilds (cleared on action start/success).
   - Cache `/api/session/skeleton` per session/revision (invalidated on successful inspector mutation or session change) so a background `renderPlan()` while `Contract skeleton` is open does not issue a duplicate fetch.
2. **`ui/src/main.ts`:**
   - In `App.start()`, `await this.refresh()` has already loaded canonical `/api/state` before `this.api.events(...)` is opened; track whether the SSE stream has opened before (`let openedOnce = false` or `wasDisconnected`), so the *initial* `onopen` does not immediately trigger a redundant second `this.refresh()`, while reconnects after a drop (`!live` -> `live`) still refresh canonical state.
3. **`ui/smoke.mjs`:**
   - Add a deterministic regression step (no increased timeouts) that types into the inspector input, forces a state refresh (`GET /api/state` / `renderPlan` rebuild) before clicking submit, and asserts that the typed text and enabled button survive and submit succeeds.
   - Ensure `smoke.mjs:994-999` binds `Promise.all` cleanly so it cannot leak an unhandled rejection if `click` fails.
