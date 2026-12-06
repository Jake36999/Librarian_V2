# JRN-79 — Source-root identity and active index integrity

**Status:** Physical SQLite integrity PASS for the observed active V2 index; Source Log identity PARTIAL. The check changed a transient WAL-index sidecar, which is explicitly recorded.

- **Active library:** G:\Libraries\Resource-Library.
- **Registry:** four roots: Geo_Grapher, Librarian V2, Librarian Research and Resource Library. There is no root named Source Log. Resource Library points to D:\Resource-Library as read-only.
- **Content roots:** 77 attached roots. D:\Resource-Library is attached as read-only own-docs; its internal docs and PDF folder have separate read-only classifications. This describes current scope but does not prove that the root is the intended Source Log.
- **Database:** .librarian/derived/index.sqlite, SQLite 3.40.1, WAL mode; full PRAGMA integrity_check returned exactly one row, ok.
- **Safety evidence:** URI mode=ro and PRAGMA query_only=ON; no matching Librarian/Core Python process was found. Main DB and WAL size/mtime stayed unchanged.
- **Observed side effect:** index.sqlite-shm changed from 2,097,152 to 2,064,384 bytes and its mtime changed during the connection. This is the shared WAL-index sidecar, not persistent database content; it was not restored or deleted. The docs explain it can be rebuilt from the WAL. This side effect means the observation is not described as zero filesystem writes.
- **Expected/observed:** physical page consistency passes; source attribution, index freshness/completeness and Source Log ownership remain unverified.
- **Disposition:** no re-registration, content-root edit, rebuild or further live database read. Identify the owner-intended Source Log path before reconnecting. The prior V1 catalogue result in EVI-118 remains a stale/incomplete derived index, not physical SQLite corruption.

Evidence and artifact hashes: external EVI-121 at G:\Librarian-work\2026-12-05-system-review\EVI-121-source-root-and-index-integrity\. SQLite references: https://www.sqlite.org/walformat.html and https://www.sqlite.org/wal.html.
