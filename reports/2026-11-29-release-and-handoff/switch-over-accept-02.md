# Switch-over of `E:\Librarian ACCEPT-02 Vault` (29 November 2026)

The first library moved to the release, on the Owner's word ("Yes, ACCEPT-02 first"). The vault is the Obsidian one on E:. The other ACCEPT-02 vault, `C:\Users\jakem\Librarian ACCEPT-02 Vault`, which this session's Librarian MCP servers hold open, and the live Resource-Library were not touched.

## What changed

| Part | Before | After |
|---|---|---|
| Librarian Core | `C:\Users\jakem\Librarian ACCEPT-02 Core bdfd834` (the plugin's `corePath`) | `G:\Libraries\_core-runtime\3242876\venv\Scripts\resource-librarian.exe`: a venv from the wheel built at `3242876` (`[mcp,pdf]` and `keyring`; `mcp 2.3.0`) |
| Geo-Grapher runtime | `G:/Libraries/_geo-runtime/env` (the 19 November wheel) | `G:/Libraries/_geo-runtime-96a3fd8`: wheel `fd638fdf…fb24` plus the pinned `runtime-requirements.txt`, isolated, `mcp 1.30.0`. The library's `.librarian/geographer.json` now points at it, with `-I` |
| Obsidian plugin | `main.js` etc. of 26 November | The release's `main.js`, `manifest.json`, `styles.css` (checksum matched). `data.json` kept, with only `corePath` changed |

The old Core folder and the old Geo-Grapher runtime are untouched, so both stay available.

## Verified

- **Backup first:** `.librarian/` (1,053 files, 75,679,903 bytes) and the plugin folder, to `G:\Librarian-work\backups\2026-11-29-accept02-e\`. The file count and byte total matched the source exactly.
- **The new Core started** on the vault after an explicit takeover of a lease that was already stale (pid 49140 from 26 November, confirmed not running).
- **Geo-Grapher:** `running`, from the new runtime.
- **The existing library loaded intact:** 39 enriched, 4 accepted, 49 staged and 4 partial sources, and search returns results.
- **The old paper databases open under the new G5 code,** with their data intact: `DM-03-Query-Routing-external` has 3 documents and 361 claims, and `DM-05-Entity-Alignment-external` has 5 and 569.
- **No state was written beyond the takeover.** No source was accepted and no paper was published in this vault. The same wheel and runtime did that in the final run (`3242876`, in a new library: 9 sources published and linked).

## Not verified here

- A publication into this vault's own graphs (the final run covers the same code).
- The plugin loading inside the running Obsidian. Obsidian was open, and it must reload the plugin.

## What the Owner does next

1. In Obsidian: reload the plugin (Settings → Community plugins → toggle Librarian, or restart Obsidian). The first start shows the stale-lease takeover step as before; confirm it.
2. Check that the Folders, Staging and Search views load, and that Geo-Grapher shows running.

## Rollback

1. Close the plugin or Obsidian, and stop any Core on the vault.
2. Restore the plugin files from `G:\Librarian-work\backups\2026-11-29-accept02-e\plugin-librarian\` (this puts `corePath` back).
3. Restore `.librarian/geographer.json` from `…\.librarian\geographer.json` in the same backup. If anything else was written, restore the whole `.librarian/` from it.

## The recipe for the next library

For another library, the same steps apply, using the runtimes above:
1. back up `.librarian/` and the plugin folder, and check counts and bytes;
2. point `.librarian/geographer.json` at `G:/Libraries/_geo-runtime-96a3fd8/Scripts/python.exe -I -m geographer`;
3. for an Obsidian vault, set the plugin's `corePath` and copy the three plugin files;
4. for a Host-managed library (such as Resource-Library), the Host starts Cores from a frozen source folder, `G:\Libraries\_core-runtime\<commit>\src`, so the version there is what changes. That is a different mechanism from the plugin's venv, and is the next decision.
