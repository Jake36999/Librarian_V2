# Branch consolidation refresh — 2026-12-06 13:12 UTC

## Current verified state

The owner-supplied BCR-01–16 inventory is incorporated as requirements, not authority to merge, prune, publish, spend, edit protected adapters, or mutate provider settings.

- All 24 primary branch OIDs and 21 supplementary ref OIDs match the handoff seed. The 12 E2 refs are retained as benchmark history. No fetch or prune occurred; remote refs are cached local refs.
- There are 93 current local refs. Two transient `refs/codex/turn-diffs/...` capture refs rolled to new names/OIDs; no primary, benchmark, cached-remote or worktree-head ref changed. The exact-current bundle SHA-256 is `f351519a7c22aa476622186f8fa5226b411189922c0caa5d8cf36012a150f63e`.
- All 14 registered Librarian worktrees still match the prior preservation package across HEAD/branch identity, index stages, staged/unstaged patches, status and all selected file hashes. Counts remain: root 10 tracked modifications + 711 individual untracked files; parked WIP 5 unstaged paths; each ticket candidate 35 modified tracked + 10 untracked files. No staged paths. Ignored/generated files were inventoried and untouched.
- The root's 721 selected files reconstruct exactly. No historical package or hash was rewritten.
- Digital Studio and Geo Grapher refs/HEAD/dirty file hashes still match their separate preservation package. Studio `snapshot.yaml` and six Geo untracked files are preserved; three missing Geo worktree registrations remain recorded, not pruned. The `lib-wave4` path is a Librarian worktree, not Geo source.

The refreshed bundle, worktree check and separately reconstructed review clone are under [preservation refresh](file:///G:/Librarian-work/2026-12-05-system-review/branch-consolidation/preservation-refresh-20261206T130714Z/): `refresh-manifest.json`, `root-current-refs.tsv`, `registered-worktrees-current.json`, and `review-candidate/candidate-preservation.json`. Prior preservation files remain unchanged.

## Capability and candidate decisions

The [full branch capability matrix](file:///G:/Librarian-work/2026-12-05-system-review/branch-consolidation/branch-capability-matrix.md) covers 24 primary branches and 21 supplementary refs (including the 12 E2 benchmark refs). The [integration decision register](file:///G:/Librarian-work/2026-12-05-system-review/branch-consolidation/integration-decisions.md) has exact AM-01/02/03 proposals. The two original ticket-candidate worktrees retain their 45-path status sets: 41 identical paths and four intentional EVI-95 selections. The new `tool_result_limits.py`, context/runtime code and native-work recovery fixtures remain included in the selected source checkpoint.

The separate review candidate now has fix commit `21c46b74a716bae0917871638cc5ae2ae734f82d` on top of review base `f04e9349fb6cac9b254c779fd47fc1db9382411f`. It changes only `ui/src/folders.ts`, `ui/src/views.ts` and compiled `src/resource_librarian/ui/app.js` (63 additions, 20 deletions). EVI-124's installed wheel/hash and UI journey are linked from JRN-82. This is a local candidate checkpoint, not a product-branch merge or deployment; the original ticket worktrees are unchanged.

`feat/deepinfra-media-router` is ancestral to `feat/video-plugin`; count its seven commits once. AM-01 proposes the exact Core media/review hooks and additive contracts, excluding existing provider/model adapter implementations, provider configuration, model assignments and paid calls. AM-02 covers the four Studio Track commits and tests only after boundary checks. AM-03 requests versioned Core protocol ranges and independently versioned Geo/Studio releases. None is applied. The November WIP, 12 benchmark refs, unmatched audit patch `3f4e0ece`, and both project-history versions remain preserved. FND-36 and the four old REX-06 hash mismatches remain unresolved with original hashes intact.

## EVI-99 and release gates

EVI-99 is two completed scratch recovery cycles plus third request `1d8b65da` captured pending then denied through the visible Checkpoints control. Named SSE events, broker state, UI, harness timing and ledger correlate. Pending broker state is empty; recorded Core PIDs and Geo listener are absent. There is no EVI-99-owned cleanup blocker. Do not record five successes.

EVI-124 adds one functional installed folder-list pass. It is not p95, cold-scale, stable UI, or native conversational acceptance. Full integrated Core/Geo/Studio candidate, native in-app short/long tasks, native ticket execution and final regression remain open.

## BCR disposition at this checkpoint

| ID | Disposition |
|---|---|
| BCR-01 | Complete for 24 primary and 21 supplementary refs (including 12 E2) plus 14 registered worktrees; current bundle refreshed; remotes remain cached. |
| BCR-02 | Complete for the 14 worktrees and separate review clone; selected contents reconstruct. Ignored/generated material is listed and untouched. |
| BCR-03 | Complete for original candidates; new UI patch is separately identified. |
| BCR-04 | Reproducible source IDs: checkpoint `3fc6a0e...`, fix `21c46b7...`, wheel SHA recorded. Product-line integration remains open. |
| BCR-05 | Complete as capability-level branch assessment; see matrix. |
| BCR-06 | Assessment complete; AM-01 required before protected Core media/service port. |
| BCR-07 | Assessment complete; AM-02/AM-03 and compatibility tests remain. |
| BCR-08 | November WIP assessed by behavior; keep experiment and differences, do not restore wholesale. |
| BCR-09 | Equivalent fixes not replayed; unmatched audit variant remains historical. |
| BCR-10 | Root history and evidence preserved beside history-final-pass; no private/local artifact promoted. |
| BCR-11 | All 12 benchmark refs remain experiment history; no benchmark merge. |
| BCR-12 | Actual Librarian/Geo/Studio repository identities verified; compatibility release identity remains open. |
| BCR-13 | Partial: identified wheel/build and one staging UI journey; no full integrated candidate regression. |
| BCR-14 | EVI-99 cleanup verified as two successes plus pending/denied third request. |
| BCR-15 | Decision queue limited to AM-01/02/03 and named owner questions; deterministic work proceeds. |
| BCR-16 | Branch/evidence map reconstructable; product integration and V3 acceptance remain open. |

Stable UI repetitions and native conversational short/long cycles remain explicit V3 product gates. Branch ancestry, direct MCP, plugin status checks, and this one UI run cannot clear them.
