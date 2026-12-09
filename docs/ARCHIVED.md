# Archived history

The repository's historical `reports/` tree and `docs/archive/` (V2 handoffs, proposals,
reviews, phase notes, measurement and benchmark logs) were removed from the working tree in
commit `f356ff66` (2026-12-07) and kept, unchanged, outside the repository:

- **Location:** `E:\Librarian-archive\Librarian_V2-history-20261207\` (`reports/` and `docs/`)
- **Integrity:** `sha256-manifest.json` in that folder lists every file with its SHA-256
  (1,267 files including the manifest, verified 2026-12-09).
- **In git:** every archived file is still in history. To read one without the archive,
  run `git show f356ff66^:<path>`, for example
  `git show f356ff66^:reports/2026-10-30-g5-measurement.md`.

Links elsewhere in `docs/` that pointed into those folders now name the archived path and
point here.
