# JRN-76 — REX-17 legacy library state refresh

- **Status:** Passed for a read-only census repeat; REX-17 remains **PARTIAL**.
- **Evidence:** EVI-118 (`G:\Librarian-work\2026-12-05-system-review\EVI-118-rex17-current-state\`).
- **Library:** `D:\Resource-Library`; intended “Source Log” identity unresolved.
- **Candidate source inspected:** `codex/branch-consolidation-2026-12-06` at `8cef5a158c0e3de159dcdb927493a1dee14daa88`, tree `65c80abf26cda2a12cc7730d141508b4506b17ae`.
- **Preconditions:** Read-only scope; no live library connection, mutation, rebuild, model call, or spawned service.
- **Expected:** Recount legacy model-card shape and link findings, compare the catalogue index and corpus identity to EVI-71, and establish whether current V2 consumers are configured at this root.
- **Observed:** 794 notes; 111 model cards (63 published, 48 stubs); the same four missing fields and five missing sections on every stub; five non-model link violations across four missing targets; no model-card link violations. The read-only V1 catalogue passes physical integrity, but has only 22 model records, 89 fewer current model cards and 21 mtime-drifted records. Corpus and DB hashes match EVI-71 exactly.
- **Consumer boundary:** No root V2 config, content-roots manifest or derived index. A moved legacy `.librarian` tree exists but is not verified active. Candidate V2 source keeps owner-reviewed model-card refresh separate from Core qualification stores. Runtime search and qualification impact remain unverified.
- **Evidence/cleanup:** SQLite was opened `mode=ro&immutable=1`; sidecar sizes were unchanged. No process or scratch request was created, so no cleanup blocker arose. No source, note, index, database or sidecar changed.
- **Classification:** Schema incompleteness and stale derived-index coverage are confirmed. SQLite corruption is not indicated. Intended library identity and active consumer are unconfirmed.
- **Requirement delta:** The additive [REX-17 disposition record](file:///G:/Librarian-work/2026-12-05-system-review/EVI-118-rex17-current-state/rex17-disposition-addendum.json) adds EVI-118 without overwriting the central matrix or EVI-71.
- **Disposition:** REX-17 PARTIAL; do not rebuild or reconnect live data. Retain FND-36 and the four historical preservation mismatches as unresolved. See the external EVI-118 report and manifest.
