# Track A: Predicate Inspector Smoke Race

**Branch:** `feat/track-a-ui-smoke` (base `c22781f`)  
**Status:** implementation and Track A verification complete on local branch `feat/track-a-ui-smoke`; no push or merge.  
**Scope:** fix the inspector refresh race and preserve its user-entered state. No timeout was increased.

## Diagnosis

The full A1 reproduction and request traces are in [diagnosis.md](diagnosis.md). `App.start()` fetched `/api/state`, then opening EventSource immediately triggered another state fetch. Each refresh rebuilt the inspector DOM. That second rebuild could erase a typed evidence request, disable its button, remove a refusal, or re-read an already-open skeleton. The smoke failure was a client-side race, not a slow Core response.

## Changes

- Skip the first successful EventSource-open refresh because startup already fetched canonical state. A failed initial connection and every later reconnect still refresh.
- Key inspector drafts, disclosure state and action status by session and requirement (and artifact for rejection reasons). Evidence, rejection and revision drafts survive rebuilds; drafts clear only after the action and its follow-up session read both succeed. Refusal and error details remain visible after a rebuild.
- Share the skeleton request per session so an open disclosure does not issue duplicate reads during a rebuild. A failed fetch clears the cache so a later open can retry; a successful inspector mutation invalidates the cache.
- Bind the smoke's click and response waits in one `Promise.all`, avoiding an unhandled response rejection if a click fails.
- Add a deterministic smoke check that dispatches a resync event after typing, verifies the canonical refresh preserves the input and enabled button, then submits successfully. It also checks the initial event-stream connection does not repeat startup's state read.

## Verification

| Check | Result |
|---|---|
| `node ui/build.mjs` from `ui/` | Passed |
| Final `node ui/run-smoke.mjs`, consecutive runs | 3 runs passed, 56 steps each; includes forced refresh while the evidence draft is typed |
| `regression_audit.py inventory` / `compare` against `c22781f` | 0 differences; 203 tools, 172 modules, 98 routes, 86 rules |
| `regression_audit.py deletions` against `c22781f` | No removed tests, assertions or documentation lines |
| First full `tests/test_*.py` run | 2,956 passed, 1 skipped, 5 deselected; one transient `PermissionError` reading a staging JSON in `test_m5_planted.py` while its batch was active |
| Isolated rerun of `test_a_source_marked_sensitive_is_never_approved_by_the_pipeline` | Passed, 1 test in 6.15 seconds |
| Final sequential full suite, after other suites were idle | **2,957 passed, 1 skipped, 5 deselected in 886.38s**; no failures. The skip was the absent recorded Gemini trace (`test_scout.py:184`). |

The first full-run traceback is in `G:/Librarian-work/tmp/track-a-pytest-final.log`; the isolated rerun and final sequential full-suite output are under `G:/Librarian-work/tmp/`. The transient read failure did not recur in the final suite after concurrent runs were idle; there is not enough evidence to classify it as a baseline defect.

## Outcome

The original two smoke failure signatures are covered by the deterministic refresh regression. All three final browser runs passed without timeout changes, the sequential full suite passed, and the regression audit found no interface changes. No branch was pushed or merged.
