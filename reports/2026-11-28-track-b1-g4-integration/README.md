# Track B1 — G4 integration and M5 acceptance

**Branch:** `feat/track-b1-g4-integration`, based on `c22781f`.  
**Status:** target-group wiring and supervised M5 run pass; full clean-clone suite is running.  
**Merge/push:** none.

## Change

- `FolderReview.accept()` and `accept_by_policy()` compute the graph groups changed by the accepted decisions and pass them as `target_groups` to Geo-Grapher.
- Reassigning or excluding a reviewed folder rebuilds both its prior and new group as needed. A newly excluded card with no prior graph does not rebuild unrelated groups. Existing full-apply callers still work without a `target_groups` value.
- Added regression tests proving sibling graph labels are untouched for person acceptance, reassignments, exclusions, inherited child exclusions, and policy acceptance across multiple source roots.

## M5 acceptance on G4

- Fresh scratch library: `G:\Librarian-work\m5-acceptance-b1\library`; input folder: `E:\DataManagement\03-Retrieval-Routing-and-Graph-Query-Systems` (read only).
- Geo-Grapher `b39897f`; 8 files staged, read, and accepted; all 8 Source notes carry graph-paper receipts. Folder ledger: 3 folders surveyed/accepted, 8 documents queued/accepted, 0 unaccounted, 0 waiting. No open tickets.
- Batch finished with 0 waiting items. Runtime: 947 seconds. DeepInfra spend: **$0.154029** of the **$0.25** reservation.

## G5 wheel compatibility run

The follow-up G5 wheel run is recorded in `G:\Librarian-work\geo-grapher-g5\reports\2026-11-28-track-b2-g5-paper-db\README.md`. It accepted all 8 sources; 7 fully read papers published and one 8/9 partial paper was correctly withheld from paper-graph publication. The scratch library contained one active `papers.sqlite` and no WAL/duplicate active database.

## Verification

- Focused target-group tests: **2 passed**.
- Full clean-clone Librarian suite: **2,958 passed, 2 skipped, 5 deselected** in 1125.51s; 0 failures.
- Regression inventory comparison (`c22781f` vs. this checkout): **0 differences to account for; 0 tools added** (203 tools, 172 modules, 98 routes, 86 rules). Deletion audit: no deleted test files/functions, removed or changed assertions, added skips, or documentation lines.
- `docs/unified-implementation-plan.md` §19 now records this delivery. The B1 change is committed locally; no push or merge was performed.
