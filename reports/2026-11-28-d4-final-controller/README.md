# Final real D4 controller review

**Outcome:** accepted controller candidate, Tier-0 code review approved after final verification. No product merge, push or landing.

Tested source commit: `5fde6616faeefdafb9125d9bec428878b332054d`, pinned locally as `codex/d4-tested-final`. Baseline `5911996469049d426e1c2665c6fe34bfd94531ff` includes verified staging guard ec45223 and a one-byte Windows-to-UTF-8 heading correction. The protected fail-first actor fixture remains unchanged.

The genuine local Codex worker output changes only two direct Owner predicates in repair.py, excluding contexts explicitly attributed as agents. True Owner behavior and exact scoped commission paths remain valid. It sends no private source to DeepInfra. The controller ran the actual package in a detached worktree and returned accept with both predicates met and all protected fixtures intact.

## Verification

- Protected oracle: 2 passed after fix; both failed before it.
- Existing regression slice, including staging concurrency: 74 passed.
- Full suite: **3023 passed, 2 skipped, 5 deselected in 882.46s**.
- Final inventory: 211 tools, 175 modules, 98 routes, 105 rules; **zero differences** from baseline.
- Completion package validator: no errors.
- Root code review: approved the exact two-predicate diff after the full suite passed.

## Provenance and preserved failures

Earlier real controller attempts correctly escalated on staged-record read PermissionErrors. The separately scoped staging fix uses the existing process-local file_access read guard at three readers, preserves permanent-error propagation, and passed its deterministic before/after tests and full 3021-test suite. Its report is G:/Librarian-work/finish-staging-read-guard/reports/2026-11-28-staging-read-guard/README.md.

The next controller attempt passed code checks but failed a UTF-8 plan-document test. The appended heading contained one Windows-encoded em dash; that byte was normalized, and all 19 work-package tests passed before the final controller run. No failed outcome or earlier package was overwritten. Historical bundles remain at G:/Librarian-work/d4-review-bundle and tmp/d4-guarded.

The AST snapshot retains the exact prior Python baseline; the final baseline differs only in document encoding, with no Python graph source change. The admission uses the current commit, and the graph provenance note is included.

A separate sanitized GLM behavior review cost $0.0083267 and truncated before a verdict. It is not independent code or security approval. Root reviewed the actual code; the separate Oracle endpoint and commission positive cases are tested. Local Codex token/credit usage is unmetered here; the controller cost_usd=0 is its bookkeeping placeholder, not the total review cost. No new paid call was made for the final replay.

## Handover

The accepted candidate and full portable evidence are ready for the user/development workflow. Original failure tickets remain as history; this final scoped ticket is 4fc3730930c0. Product landing and any source-ticket closure that depends on deployment remain pending the user's no-merge boundary. The staging follow-up is implemented and verified, not silently suppressed.
