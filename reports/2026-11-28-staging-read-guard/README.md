# Staged-record read/replacement exclusion

Isolated branch: `codex/staging-record-read-guard`, based on full-suite-tested C/D `2deb6df`. This is follow-up to staging fault ticket **90d1dbd1b843**, outside the original D4 package. No D4 test or package was weakened or mutated. No merge or push.

## Diagnosis and bounded correction

Two actual D4 controller suites failed on different M5 cases with PermissionError at `StagingStore.items`' direct `Path.read_text` while a batch updated its staged source records. The first isolated case passed on both its original baseline and candidate, so those failures were not called baseline-proven. Their full traces are preserved in the D4 bundle (`codex/d4-review-bundle`, ec48250).

The existing `coordination.atomic_write_text` already holds a short `file_access(path)` guard during final replacement. `file_access.read_text` uses the same canonical per-path reentrant guard; notes, index and app already use these helpers for Core reads. StagingStore.load/items/summaries bypassed it with raw Path.read_text. The correction imports that existing helper and uses it in exactly these three staged JSON readers.

There is no new retry, swallowed error, fallback data, schema change, transaction, permission gate or status rule. Permanent PermissionError and malformed JSON continue to propagate. This excludes overlapping Core reads/replacements in this process; external process/editor/AV file denial can still fail explicitly.

## Deterministic regression oracle and lock ordering

The oracle holds a real Core writer inside its final replacement guard and emulates the observed Windows sharing refusal if a staged reader opens during that interval. All three read APIs fail before the correction and wait/read the complete new record after it. Another staged path remains readable/writable during the hold.

Lock audit: save holds only its per-path guard during replacement. load/items hold only that short guard while reading, and release it before parsing/yielding. summaries releases its global cache lock before acquiring the file guard and releases the file guard before updating the cache. Canonical per-path guards are reentrant, including same-thread nested access. No whole-store or provider-call lock is added.

Preservation tests cover permanent denial, JSON errors, item order, status filtering, summary order and same-thread reentrancy.

## Verification

- Before fix: **3 failed, 7 passed in0.91s**; the three failures are precisely concurrent load/items/summaries.
- Focused staging + file_access/replace + M5 planted: **51 passed in65.29s**.
- Public inventory against2deb6df: **0 differences**, 211 tools /175 modules /98 routes /105 rules retained.
- Complete explicit-module suite: **3,021 passed, 2 skipped, 5 deselected in958.67s** with isolated TMP/TEMP/basetemp and120s faulthandler. No excluded regression cases were added.
- Captured before/focused/full logs are preserved beside this report. Existing skips/default deselections are unchanged.

Original D4 escalations remain unchanged. A new D4 evaluation against a verified fixed baseline is pending; this report does not retroactively accept either prior controller run.
