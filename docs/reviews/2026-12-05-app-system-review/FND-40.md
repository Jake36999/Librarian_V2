# FND-40 — first staging-list summary population exceeds the latency screen

- Severity: P2 user-visible performance gap, refined from FND-32.
- Revision/environment: selected source candidate 12b18886c051402b2a0bb719d4249c7524bdd9de, Python 3.11.3, direct REGISTRY call, read-only synthetic EVI-91 2x fixture with 27,548 total staging cards and 25,728 folder cards. No App Core, live-library write or paid call.
- Expected: first Staging page <=2s at observed volume and <=5s at twice that volume; p95 and cold/warm states must be labeled separately.
- Observed: empty process-local summary cache call 24.695s; a separate fresh process with uncontrolled OS file cache took 9.406s; same-process warm call took 0.294s. These are individual diagnostic runs, not p95 or cold-disk measurements. The prior EVI-91 five-run installed measurements were 4.308s/8.919s p95 on 403/806-note synthetic corpora and missed both Staging targets; those fixtures do not represent the 13,774-card live workload.
- Cause: StagingStore.summaries scans and stats every JSON entry, and parses/builds summaries on a process-cache miss. The call-stack capture found three distinct folder-summary callers: staging_list filtering, status counts, and provenance decision_snapshot. The first population of 25,728 folder summaries took 8.505s in the traced run. The provenance scan classifies folder decisions and remains required by the observed path.
- Fix: None. Reusing cached summaries for counts would save only a warm scan and does not address first population latency. A persistent/incremental index needs a defined freshness contract for in-process writes, external edits, deletions and restart recovery.
- Retest: tests/test_staging_list_paging.py and tests/test_storage_quick_wins.py passed 4/4 in 1.77s on scratch test fixtures. This verifies paging and edit/delete freshness, not large-volume performance.
- Disposition: Open; REX-14 remains PARTIAL. Representative-library latency, controlled cold/warm p95 and search recall remain unverified.
- Evidence: EVI-111 review-increment.md and its manifest; EVI-91 performance-report.md and perf-fnd31-lazy-runs.json.

## EVI-124 relation

On a synthetic 3,334-card fixture, the patched UI rendered 50 first and 100 after an explicit action. `/api/folders` still returned all 3,334 records in 4.853 seconds; the first card appeared in 4.984 seconds in one warmed-process run. This shows the panel no longer creates all card DOM at once, but it does not resolve FND-40 cold summary-fill and representative-scale latency. EVI-111's 25,728-card scan measurements (24.695 s and 9.406 s under different conditions) remain applicable. No backend cache/index change was made; REX-14 stays partial.
