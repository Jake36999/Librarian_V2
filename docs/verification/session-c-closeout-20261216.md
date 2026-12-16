# Session C deferred items: live record, 16 Dec 2026

The Owner's ruling of 16 Dec puts the deferred Session C items first. They must run before the r3 campaign, through the app's guarded controls, after E: backups. This file records what was done on the real libraries.

All changes went through the browser UI of each library's own Core. There were no scripted writes, vault edits or SQLite edits.

## Preconditions

- **Backup.** Location: `E:\Librarian-archive\v3-closeout-20261216\pre-session-c\`.
  - Contents: D:'s `.librarian`, Parallax's top-level `.librarian` files and the user config directory.
  - 65,115 files, 37 GB, with `SHA256SUMS` verified and 0 problems.
- **Library runtime.**
  - `G:\Libraries\_librarian-v3\venv` was upgraded to resource-librarian 2.9.9 (commit 6cb0c55ddf71, tree f644ae370188).
  - The wheel is `build-299b`, SHA-256 `0eac053d6ad664b9731663f59c7ebe50ff3c4557b0a99487594334c221d22582`.
  - The installed-wheel smoke passed.
  - D:'s footer reads "Core: v2.9.9 · commit 6cb0c55df71 (installed)".
  - Rollback: the 2ff29ed wheel is kept.
- **Geo 0.3.2.**
  - `feat/per-library-service` was fast-forwarded to 8b85987, and tag v0.3.2 pushed.
  - The wheel is installed into a new `G:\Libraries\_geo-runtime-v032\env`. Existing runtimes were not edited.
  - Geo `main` was not touched.
- **Stale lease found on the way (FLAG-03).**
  - After a reboot, D:'s recorded Core pid had been reused by a system process. Because the reused process could not be queried, the lease counted as live.
  - Fixed in 6cb0c55 (`process_identity.started_before_boot`), with two regression tests.
  - Parallax's own stale lease (pid gone, 3 Dec) was taken over through the app's "Take over and open" page.

## OPS-04 / GA-19: D:'s stale F: content root (done)

Control: Settings → Review & promotion → Attached read-only content roots.

| | Before | After |
|---|---|---|
| Content roots | 76 (`.` + 75 attached) | 75 (`.` + 74 attached) |
| `F:\knowledge_compiler_engine (DAG Engine)` | attached, target missing | detached |
| Three E: DAG roots | attached | attached |

- **Preview:** named only the F: root; `remaining_roots` 75; fingerprint `8e5c6bf0…`.
- **Apply:** "Detached. Target files and any separate project permissions remain in place."
- **Index:** the apply rebuilt the index inside the request. That took about 40 minutes and grew `index.sqlite` from 1.0 GB to 2.3 GB, leaving D: with about 3.4 GB free. Logged as FLAG-05 (post-3.0).

## OPS-03 / GA-18: Geo runtime repoint

Control: Settings → Tools & integrations → Stop Geo-Grapher → Choose Geo-Grapher runtime → Use this runtime → Start.

**D: (done)**
- **Preview** reported:
  - command `G:\Libraries\_geo-runtime-v032\env\Scripts\geographer.exe`;
  - wheel 0.3.2;
  - handshake ok/healthy, contract 1, core 2.9.9;
  - fingerprint `8ec8fd19…`, launcher sha `b9b2ab66…`.
- **Apply:** returned 200. `geographer.json` now holds that command and `wheel_version` 0.3.2, and keeps `catalog_path` `E:/Librarian-Geo/Resource-Library/catalog.sqlite`.
- **Start:** ready on its port. Settings shows "healthy · 22 tools"; before the repoint it was 0.2.0.
- **Graph check:** `search_entities` on the paper graph answers 200 with complete coverage. It returned no hits for a code-symbol query, which is expected because the graph holds papers.

**Parallax (in progress)**
- Geo was healthy on the old runtime (12 tools). It is now stopped for the repoint.
- The runtime chooser's folder dialog opens frontmost, and background clicks are refused while it is in front. The folder is already selected; the step is waiting on that one click.

## OPS-02 / GA-10: folder-card backlog (waiting on the Owner)

Control: Staging → Folders → Legacy card cleanup.

**D: preview**
- "12633 cards can move; 10 retained cards need structural review; 0 cards are malformed".
- 12,864 total, 225 preserved. This matches the 11 Dec figure of 12,633.

**Apply blocked**
- "Move previewed legacy cards" stays disabled. The move needs `qualification_complete`, meaning no unqualified folder-purpose card is waiting for a person.
- The waiting cards are staged folder-purpose cards on the real library. Among them:
  - `.` (the root);
  - `external`;
  - `baseline`;
  - `11-Pending-OCR…/needs-ocr-stopgap`;
  - `13-Quarantine…/exact-duplicates`;
  - `retracted-third-party`.
- Deciding a folder's purpose is a person's decision (promotion mode is not agent). These cards were left alone, and no card was moved.

**Parallax:** not previewed yet. The 11 Dec figure is 15,434 movable cards with 19 needing review, so the same gate is expected.

**Next:** once the Owner decides the waiting cards in Staging → Folders, run preview → move → spot-check one restore from the `.librarian/quarantine/folder-prune-<hex>` journal on each library.
