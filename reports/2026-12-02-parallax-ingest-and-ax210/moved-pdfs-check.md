# PDFs moved to E:\Librarian Research Assortment: what breaks (read-only check, 2026-12-03)

Nothing was changed in any library. Counts are from `content-roots.json`, `folder-sources.json`, Source notes and staging cards. Relocation maps are in the session scratchpad (`relocate-Resource-Library.json`, `relocate-Nonlinear_Field_Lab.json`).

The new tree holds 17,566 files (639 PDFs, 8.2 GB) in `DataManagement/` (12 numbered folders), `Librarian research/` (7 numbered folders and a QA archive) and `knowledge reserve/`.

| Library | Result |
|---|---|
| **Parallax** | Not affected. 55 roots on F:, none missing; all 92 queued files exist |
| **Resource-Library** | **10 of 76 attached roots missing**: 7 under `E:\DataManagement\*\external` (the `external` folders became `baseline`/`supplemental`) and 3 under `F:\knowledge_compiler_engine (DAG Engine)` (not an E: move). **73 of 501 queued files missing** (of 167 PDFs, 73 missing): 40 found by file name in exactly one new place, 32 more by arXiv id, **1 not found** (`EXT_O5_SWJ2430_The_SameAs_Problem_Survey.pdf`) |
| **Nonlinear Field Lab** | 70 of 862 queued files missing. Not the E: move: the 70 PDFs sit in `F:\quantule_mapper\docs\external_validation\papers\` now. Each resolves to exactly one new path |

## What else holds the old paths (Resource-Library)
- **96 accepted Source notes** carry `file: E:/DataManagement/...` in their front matter (the whole prefix moved), plus 1 more under `E:\Librarian research`.
- **41 staging records** name `E:/Librarian research/...`.
- Derived copies: 40 paper-graph records, 13 Geo-Grapher graph files, text and folder-catalogue records, 3 quarantine and 3 intake records, evidence pages, and 2 run logs.
- The Source notes keep an identity that is not the path (`canonical_url: file:<hash>`), so a corrected path should not create duplicates. I have not tested that.

## What the Librarian can already do
`folder_review.follow_moves` repoints staged sources and `folder-sources.json` when a re-survey of a root sees a file with the same size and modification time in a new place. It does **not** rewrite accepted Source notes, derived graphs or root records, and it needs the root to exist, so it cannot follow the `E:\DataManagement` to `E:\Librarian Research Assortment\DataManagement` move as it stands. The Nonlinear Field Lab move is inside one existing root, so a re-survey of `external_validation` should be followed by it.

## Proposed repair (needs the Owner's yes; it edits two libraries' stored paths)
1. Back up each library's `.librarian/` (plus `Sources/` for Resource-Library).
2. Add the new roots, then follow the move with a path-prefix map (old prefix to new prefix) applied to root records, `folder-sources.json`, staging cards and Source-note `file:` lines, using the name and arXiv-id matches above. Check each target exists before writing.
3. For the 1 unfound file, list it for the Owner.
4. Re-run `freshness_check` on a sample, and `verify_source_pages` on 5 repointed Sources, to prove reads work from the new place.
5. Make it a Librarian feature afterwards: "a whole root moved" is a normal event for an owner who consolidates files.
