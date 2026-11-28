# Track B3 — Library papers graph (W-PUB-02)

**Status:** implementation, full clean-clone suites and regression audit pass; local commit pending.  
**Branches:** `feat/track-b3-librarian` from `c22781f`; `feat/track-b3-geographer` from `b39897f`.  
**Merge/push:** none.

## Behavior

- A fully read PDF with a complete, page-mapped conversion still publishes to its most specific accepted folder graph.
- The library papers graph is a fallback only when no folder review card covers the original path. A covering staged, pending, excluded, or otherwise ineligible folder card continues to hold publication.
- The fallback is limited to originals resolved inside the library root. An attached external source still needs an accepted folder assignment.
- The original's authorship must be one of `owner_created`, `third_party`, or `generated`. Unknown authorship returns `authorship_unknown` / `PAPER_AUTHORSHIP_UNKNOWN` and creates no graph.
- Geo-Grapher creates one owned `library_papers` graph per library and authorship stratum, with an empty code snapshot and an independently owned paper corpus. It never reuses a folder graph's code store.
- Geo-Grapher verifies the original stays under the library and rejects credential or generated paths. The request authorship must match the conversion's source authorship and the destination graph stratum.
- The v1.2 paper receipt fields remain unchanged. The Librarian passes through `cite_as`; the existing staging promotion path records it as `graph_paper` on the accepted Source note.

## Files

- Librarian: `src/resource_librarian/paper_graph.py`; regression coverage in `tests/test_phase8_paper_publication.py`.
- Geo-Grapher: `src/geographer/graph_catalog.py`, `src/geographer/library_papers.py`; coverage in `tests/test_library_paper_publication.py`.

## Verification

- Geo-Grapher publication and receipt tests: **50 passed** after adding the authorship-separated library graph, unknown-authorship refusal, root-containment refusal, and existing reviewed-folder cases.
- Librarian paper publication and paper graph tests: **23 passed**; the Inbox fallback sends `library_papers=true` with the classified source authorship, while unknown authorship is held without a Geo-Grapher call.
- Geo-Grapher B3 full non-integration suite: **991 passed, 2 skipped, 2 deselected**; frontend `npm ci --offline` and `npm run build` passed. Existing Vite output includes one Starlette/httpx deprecation notice; build/tests succeeded.
- Librarian B3 full clean-clone suite: **2,957 passed, 2 skipped, 5 deselected**.
- Regression audit from `c22781f`: **0 differences to account for; 0 tools added** (`203 tools, 172 modules, 98 routes, 86 rules`); deletion audit found no removed tests, assertions, skips, or doc lines.

