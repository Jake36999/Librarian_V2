# JRN-81 — Staging performance finding source-lineage check

**Status:** FND-40 remains OPEN. This is a code-equivalence follow-up, not a new latency run.

- **Measured revision:** 12b18886c051402b2a0bb719d4249c7524bdd9de.
- **Current review source:** 9c178866cf2553415b1746b1620d915051f8235f, tree 32926df19a6a762d52a357a18c5637fb3822b1cf.
- **Compared files:** staging storage, staging tool, folder-review decision snapshot, access/provenance handling, and the two paging/freshness regression tests. All six Git blobs match the measured revision and current worktree.
- **Prior observation:** EVI-111/FND-40 measured 24.695s first process-cache population, 9.406s in a separate process with uncontrolled OS cache, and 0.294s warm on the same process with 25,728 folder cards. These are single diagnostic timings, not p95 or controlled cold-disk measurements.
- **Existing regression evidence:** four scratch tests passed for paging, single-card reads and edit/delete freshness; they do not establish large-volume performance. Not rerun here.
- **Cause/disposition:** the first list still summarizes every folder JSON and then serves a page. A persistent/incremental index would need a new freshness/recovery contract for writes, external edits, deletes, restart and rebuild. No fix was made; a warm-cache-only tweak would not meet first-population latency.
- **Boundaries:** no installed app run, live library/database access, adapter/provider change, paid call, branch merge or deployment.

Evidence: external EVI-123 at G:\Librarian-work\2026-12-05-system-review\EVI-123-staging-source-lineage\; original latency artifacts remain in EVI-111.
