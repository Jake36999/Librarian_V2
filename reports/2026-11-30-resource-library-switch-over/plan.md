# Switch-over plan: `G:\Libraries\Resource-Library` (30 November 2026)

For the Owner's go-ahead. Nothing here has been done. It follows the record of the ACCEPT-02 switch-over (`reports/2026-11-29-release-and-handoff/switch-over-accept-02.md`) and adds what Resource-Library has that ACCEPT-02 did not.

## What Resource-Library is today

| Part | State found on 30 November |
|---|---|
| Vault | `G:\Libraries\Resource-Library` (the live library; `D:\Resource-Library` is a code checkout, not a vault) |
| `.librarian/` | about 32 GB of Geo-Grapher code databases (17 code DBs), 35 GB was backed up on 27 November |
| Geo-Grapher runtime | `.librarian/geographer.json` points at the old `G:/Libraries/_geo-runtime/env` (wheel 0.2.0, no `-I`) |
| Paper graphs | 20 active, with retained generations: `DataManagement` has **96 generations** (915 MB behind a 16.7 MB active database) |
| Core | Host-managed. Not running now; leases left by Cores of 24 and 26 November (`vault.lease.stale-*`) |
| Running now | two **Geo-Grapher stdio servers open on this library's catalog** (pids 31492 and 37248, from your MCP configuration). They are yours; they hold the catalog open |

## The decisions this plan needs from you

1. **Do you accept stopping the two stdio Geo-Grapher servers during the switch?** They hold `catalog.sqlite` open, and a backup taken while they run can be inconsistent. I will not stop them myself: they are your live services. They restart with the new runtime when your MCP client reconnects.
2. **Where does the backup go?** Recommended: `E:\Librarian-backups\2026-11-30-resource-library\` (E: has 400+ GB free, G: has 92 GB and the backup is about 35 GB).
3. **Is a first publish into the 96-generation `DataManagement` graph acceptable?** See "The G5 caveat". Recommended: yes, but publish nothing into it during the switch-over; verify read-only.

## Steps

1. **Quiesce.** Check that no Core runs on the vault (no live `vault.lease.json`, no process with the vault path). Stop your two Geo-Grapher servers with your say-so. Check the five-GiB disk reserve the new publisher requires on `G:` (92 GB free: fine).
2. **Back up to E:.** Copy `.librarian/` (without regenerable caches) and `.obsidian/plugins/` to the backup folder. The backup is done when the file count and byte total match the source. Stop if they do not.
3. **Runtime.** Point `.librarian/geographer.json` at `G:/Libraries/_geo-runtime-96a3fd8/Scripts/python.exe -I -m geographer` (isolated; `mcp 1.30.0`). The old `_geo-runtime` stays as it is.
4. **Core.** The Host starts Cores from `G:\Libraries\_core-runtime\<commit>\src` with `PYTHONPATH`. Add `G:\Libraries\_core-runtime\<new commit>\src` (a copy of `src` at the release commit) and the Host's start setting changes to it. The Host-managed mechanism differs from the Obsidian plugin's venv, so this is the one step whose exact setting I have to read in the Host's configuration before changing. The venv at `_core-runtime\3242876\venv` is the fallback.
5. **Start and take over.** Start the Core on the vault; confirm the stale-lease takeover explicitly (the last lease was 26 November and no such process runs).
6. **Verify, read-only.**
   - Geo-Grapher shows running, from the new runtime.
   - The library loads with its counts unchanged (sources by state, staging, search returns results).
   - The old paper databases open under the new storage code with their data: `DataManagement` (96 generations), `Librarian research` (12) and the other 18 graphs: document and claim counts equal to before.
   - No source accepted, no paper published.
7. **Smoke the release behaviour on one source only,** with your approval: one new PDF from `Inbox/` through ingest to a published paper, checking it lands in the `-papers-third_party` graph and links to its Source note.

## The G5 caveat

The release writes each graph as one **active paper database plus retained generations**; the first publish into an existing graph makes a new generation and keeps the old ones. It does not delete them. So after the switch the 96 existing generations of `DataManagement` stay (915 MB), and each later publish adds about 170 KB to that graph. That is acceptable at the current disk size. Pruning old generations is a separate, explicit operation (`prune_paper_generations`, needs `allow_prune`), which this plan does not run.

Also from the G5 and B3 work: a publish needs 5 GiB of free disk beyond its own size. Keep `G:` above that.

## Gates (stop and roll back if any fails)

- backup counts and bytes differ;
- the Core refuses the vault, or reports a corrupt store;
- any graph's document or claim count is lower after the start than before it;
- Geo-Grapher will not start from the new runtime.

## Rollback

1. Stop the Core and Geo-Grapher.
2. Restore `.librarian/geographer.json` (and the Host's Core path) from the backup.
3. If anything under `.librarian/` was written beyond the lease takeover, restore the whole folder from the backup; the old runtime and the old Core source are untouched, so this is complete.

## What I will do on your word

Steps 1 to 6, then report; step 7 only on a second approval. I will not touch the two stdio servers, the live catalog, or any graph until you have answered the three questions above.
