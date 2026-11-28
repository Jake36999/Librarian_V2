# Finisher handover — 28 November 2026

No push or merge was performed. The existing feature branches remain preserved; combined candidates are isolated local branches.

**Final status:** implementation and verification closeout complete. The real D4 controller now accepts source commit `5fde6616` after **3,023 passed, 2 skipped, 5 deselected**; full review bundle is committed as `b100d9e` on `codex/d4-final-review`. Product merge/landing remains deferred under the user's instruction.

| Review finding | Result | Local evidence |
|---|---|---|
| Track A - inspector refresh | UI build, three consecutive smoke runs and full suite pass | `feat/track-a-ui-smoke`, `1aa099d`; clone `G:/Librarian-work/track-a-ui-smoke`; 2,957 passed, 1 skipped, 5 deselected |
| B1 - targeted G4 application | Fixed-cohort acceptance and full suite pass | `feat/track-b1-g4-integration`, `6c8ec12`; clone `G:/Librarian-work/track-b1-g4-integration`; 2,958 passed, 2 skipped, 5 deselected |
| C/D commission digest, tool closure and duplicate step charge | Corrected, including real-store registered repair and legacy Broker signature compatibility | `codex/finish-cd-integration`, `2deb6df`; full suite 3,011 passed, 2 skipped, 5 deselected |
| G5/B3 combined storage/publication | Reconciled and verified together, including Inbox safety/history/storage tests | `codex/g5-b3-finish`, `96a3fd8`; Geo full suite 1,009 passed, 2 skipped, 2 deselected |
| Installed Librarian/Geo seam | Real installed wheel exposed and fixed graph label mismatch when display title differs from directory name; receipt survives Source acceptance | `codex/b3-installed-seam`, `d20e54a`; full suite 2,957 passed, 2 skipped, 5 deselected |
| C3 measurement attribution | Runner records unmeasured model turns/tokens as null and logical phases separately; report compares honestly with M0's modeled baseline | Included in `2deb6df`. No numerical model token/turn saving is claimed |
| E measured research | Five scoped questions, five syntheses, five draft offerings; actual Qwen writer and independent Gemma Oracle calls | `feat/track-e-research`, `9ef1055`; full suite 2,968 passed, 2 skipped, 5 deselected |
| D4 real product code loop | Real graph-scoped fault, protected fail-first tests, genuine local Codex worker, accepted controller outcome and final Tier-0 code review | Tested source `5fde6616`; portable final review `b100d9e` in `G:/Librarian-work/d4-final-review/reports/2026-11-28-d4-final-controller/README.md` |
| Staging concurrency follow-up | Three readers now use the existing per-file read guard; permanent errors still propagate | `codex/staging-record-read-guard`, `ec45223`; full suite 3,021 passed, 2 skipped, 5 deselected |

The E measurement used authored benchmark passages and deterministic orchestration with actual provider calls. It measured 15 calls, 5,129 prompt tokens and 1,090 completion tokens, estimated cost $0.00085697, and no budget extension. All five Oracle verdicts supported the claims; the offerings remain drafts, and sources retain unaccepted/read classification. This validates workflow behavior, not real-world research accuracy.

## D4 historical escalations and final resolution

The failed outcomes below remain preserved. Their full-suite gate was subsequently resolved: the staging guard passed its full suite, a Windows-encoded heading was normalized to UTF-8, and a fresh controller run passed the protected oracle (2), existing regression slice (74), and full suite (3,023). Both acceptance predicates are met, protected fixtures are intact, package validation reports no errors, and final interface inventory has zero differences. Root approved the exact two-predicate code change after those checks. Final scoped ticket: `4fc3730930c0`; source commit: `5fde6616faeefdafb9125d9bec428878b332054d`.

The candidate changes exactly two repair/remedy Owner checks to exclude caller contexts explicitly attributed as agents. True Owner calls and exact commissioned agent calls remain supported. The protected oracle failed before the fix and passed after it; the existing 64-test slice and interface audit pass. Root reviewed the minimal code patch. The sanitized GLM behavioral review cost $0.0083267 but truncated before a final verdict; it is not independent code/security approval.

Both genuine controller runs escalated after full-suite staging-file PermissionErrors. Each recorded 3,012 passed, 2 skipped, 5 deselected and one failure. The failures occurred in different planted ingestion tests at StagingStore.items while polling concurrent batch writes. The first exact node passed isolated on baseline and candidate; this is recorded as transient, not baseline-proven. Retry bookkeeping reused original ticket check paths despite requesting new paths; the bundle explicitly corrects that account.

The earlier patch, source hashes, protected fixtures, graph witnesses, actual escalated controller completions and review evidence remain portable in the historical bundle. They were not relabeled successful. The staging fault (`90d1dbd1b843`) was fixed as a separate task before creating a fresh D4 admission. Final successful evidence is in the new review bundle. Product landing and deployment-dependent ticket closure remain pending; no merge was performed.

## Review locations

- C/D: `G:/Librarian-work/finish-cd-integration/reports/2026-11-28-cd-integration-closeout/README.md`
- Installed publication seam: `G:/Librarian-work/librarian-b3-seam-finish/reports/2026-11-28-g5-b3-installed-seam/README.md`
- Research measurement: `G:/Librarian-work/track-e-research/reports/2026-11-28-track-e-measured-research/README.md`
- D4 final portable review: `G:/Librarian-work/d4-final-review/reports/2026-11-28-d4-final-controller/README.md`
- Historical D4 escalations: `G:/Librarian-work/d4-review-bundle/reports/2026-11-28-d4-real-code-loop/README.md`

Earlier review: `reports/2026-11-28-track-progress-review.md`. Its findings are addressed as qualified above; it remains the historical assessment rather than being overwritten.

## Librarian ancestry from c22781f

All listed source branches have merge-base c22781f. They are not a single integrated product tree.

- c22781f -> 1aa099d (Track A).
- c22781f -> 6c8ec12 (B1).
- c22781f -> 3655ee6 -> cb94225 -> d20e54a (B3 and installed seam).
- c22781f -> af084f7 -> 2deb6df -> ec45223 -> 1deed72 -> 5911996 -> 5fde661 -> b100d9e (C, explicit D patch, staging guard, protected fixture, encoding correction, D4 code candidate and review).
- c22781f -> 5a4bd65 -> 651eab4 -> 9ef1055 (E).

Original Track D commit75506e6 is not an ancestor of the C/D candidate: its source/scripts/tests were applied by explicit patch into2deb6df. Geo-Grapher is a separate repository and must not be compared against Librarian c22781f. Its combined G5/B3 candidate is96a3fd8.

The main checkout contained unrelated dirty files and an untracked uv.lock during the recorded review. Two root review reports were also written there, contrary to the working-room rule; this corrected handover is deliberately maintained in the isolated review clone. No main-checkout file was restored, removed or modified for this correction. No review refs were fetched by this correction.
