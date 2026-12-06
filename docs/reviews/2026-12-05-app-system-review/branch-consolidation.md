# Branch consolidation — 2026-12-06 increment

## Status

The supplied BCR-01 through BCR-16 inventory is incorporated into the ongoing V3 review. The named refs and worktrees were refreshed locally without fetching, pruning or changing refs. Dirty worktrees were preserved and independently reconstructed. The two ticket candidates were reconciled into one immutable source checkpoint. No feature branch was merged or cherry-picked; protected media changes remain behind explicit scope decisions.

The original project worktrees, staged state, unstaged state, untracked source and tests remain intact. This review's documentation edits are made only in the isolated candidate checkout recorded below.

## EVI-99 correction and closeout

The earlier handoff's statement that no permission card was observed and cleanup was unverified was stale. JRN-69/EVI-99 directly correlates the broker's pending `list_graphs` request, matching named SSE permission events, visible Chat and Checkpoints cards, and the harness capture timing. The third request was intentionally left pending until captured, then denied through the visible Checkpoints action. The broker became empty and the scratch Core stopped. The correct formal result is **two completed Geo recovery cycles plus a third pending-permission outcome**, not five successes. Earlier selector, readiness and SSE observer errors remain preserved as harness failures, not product findings.

## Ref, worktree and preservation verification

- The refreshed Librarian repository still has 93 refs: the 24 primary branches, 12 E2 benchmark branches, other cached remote/local refs, and preservation checkpoint refs. Current ref names and object IDs match the preserved snapshot exactly. No fetch was performed, so remote refs are explicitly **cached**, not claimed current on the server.
- All 14 registered Librarian worktrees match the preserved HEAD and branch/detached identities. Three are clean detached evidence bases. The cross-repository `lib-wave4` path is a Librarian worktree, not Geo Grapher source.
- Four dirty worktrees still have the exact preserved change-path sets: root analysis 721 paths, parked WIP 5, EVI-95 candidate 45, work-ticket candidate 45. Current file SHA-256 values match every selected preserved file; staged/unstaged patches, raw indexes and independent reconstruction checks are in the preservation package.
- The preservation package was reconstructed in a fresh disposable clone and matched content hashes, porcelain status, index stages and staged/unstaged patches. The failed first candidate checkout (wrong checkpoint hash and staged deletions) is retained as a failed attempt; the verified checkout was created separately from the checked bundle.
- Ignored/generated material is outside the dirty-source snapshot: current ignored entries include local `.venv`, `.pytest_cache`, `build`, `dist`, `node_modules`, egg-info, `.claude`, local Obsidian state and generated research artifacts. The external ignored/generated inventory records these categories. No ignored content was copied or deleted; every selected dirty-source entry was a regular file (zero symlinks). Tracked and untracked source/tests were included file-by-file. Review claims do not rely on ignored caches.
- Separate plugin repositories were preserved too. Geo Grapher is `F:\uv-data\Geo_Grapher` at `96a3fd8231acd9ebc05da841e7ea419746636565`, package `0.2.0`; Digital Studio is `F:\video generation\Librarian_Digital_Studio` at `ea965e15a84182bd12e309d88c46b729ce359699`. Studio's untracked `snapshot.yaml`, Geo's six untracked files, all Git refs, and the three stale Geo worktree registrations were recorded without pruning.

The detailed preservation manifest and reconstruction report are in:

`G:\Librarian-work\2026-12-05-system-review\branch-consolidation\preservation-package-final\`

The plugin repository package is in:

`G:\Librarian-work\2026-12-05-system-review\branch-consolidation\plugin-state-preservation\package-final2\`

## Candidate reconciliation

Both candidate worktrees are based on `916ec08be417e7dd40528ce9cbaa856a77b3d216` and have the same 45 changed paths. Forty-one paths are byte-identical. The four differences were `ui/src/main.ts`, generated `src/resource_librarian/ui/app.js`, and the review `INDEX.md` and `acceptance-summary.md`. The selected EVI-95 snapshot keeps the Geo child-exit label/status refresh and the later EVI-97 to EVI-99/FND-36 records.

The immutable selected source checkpoint is commit `3fc6a0e135821d8ad71f4aa7a25a42f4f0468a4e`, tree `e7a4c73aa241cff19aaf1f3786c50a791b2f9c3e`, on top of base `916ec08`. It includes the 45 selected dirty paths, the new `tool_result_limits.py` module, work context/execution runtime code, and fault/interruption regression fixtures. The exact per-file reconciliation is in the external `candidate-reconciliation.json`. The checkpoint is not an accepted or landed product change.

## Capability dispositions and integration decisions

The full capability matrix assigns a disposition to every primary and supplementary branch/ref. It records capabilities and test/evidence gaps, rather than treating ancestry as proof that behavior survived. Key outcomes:

- Analysis, adapter-closeout and phase67-wave4 changes are patch-equivalent to the candidate and are not replayed.
- `feat/deepinfra-media-router` is ancestral to `feat/video-plugin`; the seven media-router commits are counted once. Video/Studio functionality is not represented by the ticket candidate and requires selective compatibility work.
- Studio Track UI has four distinct commits and remains pending a decision after its Core/plugin contract is tested.
- November WIP, E2 T06/T07/T10, the unmatched historical audit variant and the 443-file withdrawn examples are retained as experiments/evidence; none is silently promoted or retired.
- The `history-final-pass` branch and later root project-history evidence are both preserved. The root has 245 project-history files versus 223 in the branch: 200 line-ending-only differences, 9 byte-identical files, 14 substantive differences and 22 root-only files. Neither copy or its original hashes was overwritten.
- `fix/agent-tool-availability` is represented in ancestry. The selected dirty source currently has the 56-tool cap and offers `run_workflow` for no-session folder intake. That is source evidence only; it does not establish native in-app task completion or validate forcing ordinary chats through a workflow.
- Geo's actual source repository is distinct from the Librarian `lib-wave4` worktree. The intended “Source Log” identity remains unresolved.

Protected integration decision queue:

| ID | Exact proposal | Decision needed |
|---|---|---|
| AM-01 | Selectively port Core media/review hooks and additive media service contracts from the video family, with their tests. Exclude existing provider/model adapter implementations, provider configuration, model assignments and paid calls. | Approve or decline this specific boundary-crossing port. |
| AM-02 | After AM-01 compatibility checks, selectively port the four Studio Track UI commits (`b32de5f1`, `44df1ae8`, `8ba33840`, `aeefb5ef`) and their Core/UI tests; keep plugin-owned code in Digital Studio. | Approve or decline this specific no-merge-boundary crossing. |
| AM-03 | Require explicit Core protocol ranges and independently versioned Geo/Studio releases for V3. | Confirm this as a V3 product requirement. |

No AM-01/02/03 change has been applied. No existing adapter or provider setting was modified. The exact file-level proposals and dependencies are in the linked integration-decisions document.

## BCR disposition

| Requirement | Current disposition | Evidence / remaining limit |
|---|---|---|
| BCR-01 | Complete for named local refs and registered worktrees | 93 refs, 24 primary branches, 12 E2 refs, 14 worktrees refreshed; remotes remain cached. |
| BCR-02 | Complete for dirty tracked/index/untracked source state; generated/ignored items excluded and identified | Four dirty worktrees were reconstructed and their saved source hashes still match. Ignored caches/artifacts remain untouched. |
| BCR-03 | Complete | 41 identical and four explicitly selected candidate differences; new runtime module and test fixtures retained. |
| BCR-04 | Complete as isolated immutable preservation checkpoint; product integration still open | Selected commit/tree recorded above. It does not replace a commit on the designated product branch. |
| BCR-05 | Complete as branch assessment | Full primary/supplementary capability matrix linked from `INDEX.md`; ancestry is not used as behavior proof. |
| BCR-06 | Assessment complete; integration awaits AM-01 | Router and video family counted once; protected Core hooks require decision. |
| BCR-07 | Assessment complete; integration awaits AM-02 and compatibility | Four Track commits identified; plugin ownership retained. |
| BCR-08 | Complete as historical behavioral assessment | WIP contract differences are recorded; preserve experiment, no wholesale port. |
| BCR-09 | Complete | Equivalent fixes are not replayed; unmatched audit material retained as historical. |
| BCR-10 | Complete for preservation/reconciliation | Root history and branch history both retained; no hash rewriting. |
| BCR-11 | Complete | All 12 E2 benchmark refs retained with individual dispositions. |
| BCR-12 | Complete for repository identity | Studio and Geo origins/heads/package identity recorded; stale Geo worktrees not pruned. |
| BCR-13 | Complete for named isolated candidate | EVI-100 records the committed selected checkpoint, reproducible wheel, package/installed-member comparison, installed UI smoke and full default Core regression. Repeat these checks after any later integration decision; this does not establish V3 readiness. |
| BCR-14 | Complete for EVI-99 closeout; historical integrity gaps remain open | Two recoveries plus one pending-permission outcome. FND-36 and four older REX-06 mismatches remain unresolved; original hashes untouched. |
| BCR-15 | Complete as bounded decision queue | AM-01/02/03 are explicit; $6 campaign cap and protected boundaries remain. |
| BCR-16 | Complete for reproducible review evidence and branch disposition | The selected source checkpoint, candidate source/tree, reproducible wheel hash, installed member identity, 93 refs, 14 worktrees and fresh-clone reconstruction are identified. The branch matrix assigns retained, represented, superseded, experimental or decision-gated status; no deletion or merge is required. This closes the review-artifact criterion only. Product acceptance, AM-01/02/03, plugin release identity and V3 readiness remain open; see EVI-103. |

## Evidence integrity and V3 gates

FND-36 remains unresolved, as do the four older REX-06 preservation mismatches. Do not overwrite historical hashes to force a match. EVI-99 raw evidence and harness failures remain in `G:\Librarian-work\2026-12-05-system-review\EVI-99\`; the EVI-99 outcome above corrects the earlier stale handoff summary without deleting it.

No live-library data was changed, no paid model call occurred, no adapter/provider configuration changed, and no source branch was merged. Stable UI behavior and native in-app short- and long-horizon task completion are still V3 gates. A direct MCP success, source-level tool offer, installed-plugin check or branch-local test cannot substitute for those conversational tasks.

## EVI-100 — reproducible isolated candidate

The selected EVI-95 snapshot was built and tested from a separate verified checkout. FND-37 normalizes copied CSS/HTML to LF so Windows checkouts package canonical assets. FND-38 makes the cancellation smoke wait for initial state and assert its busy control before testing Stop. The CI wheel-smoke step now derives `SOURCE_DATE_EPOCH` from the source commit; a focused test protects that behavior. The diagnostics that exposed the harness race and all unsuccessful attempts are retained externally.

FND-39 makes the folder-path typo-guard fixture use a unique nonexistent path under the system temp directory. The previous hardcoded D:\Techno path exists on this host, and the UI correctly omitted Add anyway for an existing folder. This was a smoke-fixture portability defect, not a product defect; the failed run is retained.

At the stable candidate source checkpoint d8e2c8333eeee1c9b4708e00c2bbd5725af8c389, the default Core suite passed 3,529 tests, skipped three and deselected five on Python 3.11.3 in 1,357.09 seconds; the targeted workflow test module passed 20 and skipped one. Later candidate commits update the review records and correct a host-specific UI smoke fixture; no Core application code changed after this full run. The installed-wheel browser smoke passed its scripted journeys on the built candidate. The external EVI-100 manifest identifies the final source commit/tree, exact wheel hash, asset/member comparisons, test logs, browser run, environment, and retained failures. These deterministic checks are not real-model task acceptance, hosted CI acceptance, representative-volume performance acceptance or V3 readiness.

## EVI-103 — BCR-16 reconstruction acceptance and source OID correction

BCR-16 is complete for the review deliverable defined by its acceptance criterion: another session can reconstruct the named candidate and evidence without relying on an unidentified dirty directory. The external preservation verifier confirms all 93 refs, all four dirty-worktree snapshots, raw indexes, staged/unstaged patches and four immutable checkpoints. EVI-100 identifies the Librarian candidate commit/tree, source checkpoint and deterministic wheel SHA-256; all 258 source/wheel/installed members matched. The branch matrix records all 24 primary branches and the supplementary/benchmark refs, and the 14-worktree inventory is linked from the index.

This does not mean the candidate is an accepted or landed product, nor that V3 is ready. Geo is identified at package version 0.2.0 without a published compatibility contract; Studio has no release/protocol version and remains unselected. AM-01, AM-02 and AM-03 stay pending; no refs or worktrees were deleted, no feature branch was merged, and no product source was changed by this review-only update.

The current integration decision item 3 was corrected from an invalid full OID to the commit verified above. Its old value and all EVI-101/EVI-102 snapshots remain preserved. EVI-103 records the hashes and evidence used for this disposition.

## EVI-119 — current candidate identity after later test fixtures

The current review head `8782fe1f5ed456764f551b3d5340ed6d16e2b3d2` has no `src/resource_librarian` diff from the EVI-100 wheel source commit `37c96814ffb4f3926eaf39d1242bd42cffa83f56`; the wheel SHA-256 is `f1d3635f32d9044fc7750f1a6db4c755f6274e54c2cdf2fe428218dc9435b5f7`. The raw worktree, index and HEAD blobs for `app.css`, `app.js` and `index.html` also match. Their status marks are preserved without staging or rewriting.

The last full Core suite at `d8e2c8333eeee1c9b4708e00c2bbd5725af8c389` passed 3,529, skipped 3 and deselected 5. The only later runtime/test-path delta is test-only: `tests/test_phase8_model_cards.py` and `tests/test_source_trust.py`, introduced by `b2a41e613231672b0eb33f621a5d31a61fa161c5`. EVI-101's targeted seven-module suite passed 90 tests in 26.49 seconds at that revision. The full suite was not rerun after these additions; this limitation is explicit. The current source candidate is reproducible, but these results do not certify all V3 journeys or native in-app task reliability. See JRN-77 and the external EVI-119 report.

## Current refresh — EVI-125

Correction to the earlier “ref names and OIDs match the preserved snapshot exactly” wording: all 24 primary and 21 supplementary seed OIDs match, but two ephemeral `refs/codex/turn-diffs/...` capture refs rolled. The old package still reconstructs the 14 registered worktrees exactly. An exact-current 93-ref bundle, per-worktree recheck, and separate review-clone snapshot are under `preservation-refresh-20261206T130714Z`; historical manifests/hashes were not rewritten. See [branch consolidation refresh](branch-consolidation-refresh.md) and external [EVI-125](file:///G:/Librarian-work/2026-12-05-system-review/EVI-125-branch-consolidation-refresh/review-increment.md).

EVI-99 cleanup is verified: two completed recoveries plus a third permission request captured pending then denied for cleanup; broker drained, recorded Core PIDs absent, and no Geo listener or owned-call blocker remains. This is not five successes. FND-36 and the four older REX-06 hash mismatches remain open; original hashes were not rewritten.

The separate review clone was preserved at `f04e9349fb6cac9b254c779fd47fc1db9382411f`; the localized UI fix is committed on that isolated branch as `21c46b74a716bae0917871638cc5ae2ae734f82d`. EVI-124 records one installed functional run and does not clear p95 or final-build regression gates. Original ticket worktrees remain unchanged. Studio/media and no-merge/adapter-freeze proposals remain AM-01/02/03; none has been applied.
