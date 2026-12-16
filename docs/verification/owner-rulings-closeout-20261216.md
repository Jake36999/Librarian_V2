# Owner rulings for the consolidation closeout (16 December 2026)

Kept apart from [owner-decisions.md](owner-decisions.md), whose bytes earlier ledger events pin. These rulings came in chat on 16 December 2026, in answer to the four items left after PRE-01..06.

1. **PRE-02, snapshots.** "The librarian should have the ability to create and use snapshots, but no we dont need a snapshot of the system."
   - The capability exists and is tested. `project_scan` pins a snapshot; `project_map` and work contexts use it; a changed source or mixed scan generation is refused until a new scan (`tests/test_projects.py`). `project_restore` restores a project backup, and `vault_commit` versions a library.
   - No compiled whole-system snapshot export is built.
   - **Consequence for 3.0.0:** the B9 "13 slices" step (whole-system slices cut with the external Aletheia toolchain) is not a 3.0.0 gate. The frozen SHA is certified by hosted CI 8/8, the final build and both smokes, and `verify-release.ps1` (acceptance contract §7, final-build CI).
2. **Order and authority.** The remaining work runs as: the deferred Session C items (folder-card moves, Geo repoint, stale F: root), then the paid r3 campaign at 2.9.9, then the 3.0.0 freeze, merge and tag. "Your free to proceed", after one last review of the previous steps.
   - Live-library changes go through the app's guarded controls, after hash-verified backups.
   - Budget, stop rules and the `$3.00` reserve are unchanged (owner-decisions, 15–16 Dec).
   - Release signing stays an Owner-credential step: the CMS certificate is the Owner's, and the Windows trust stores are not touched.
