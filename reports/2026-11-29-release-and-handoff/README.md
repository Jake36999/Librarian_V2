# The stable release, the Antigravity test run, and the switch-over (29 November 2026)

The sprint's development is landed and green. What is left before daily use is proof on real data through the Web UI and the desktop Obsidian plugin, then the Owner's switch-over. This file defines the release, briefs Antigravity, and gives the switch-over steps.

## 1. The release candidate

| Part | Exactly | Status |
|---|---|---|
| Librarian | `feat/geo-per-library-service` at the commit carrying this file. That is `d3d57f0` plus the rebuilt Obsidian bundle and this record | Full suite 3,082 passed (`d3d57f0`'s Python is unchanged); UI smoke 56/56; hosted CI green |
| Geo-Grapher | `feat/per-library-service` at `96a3fd8`, wheel `geo_grapher-0.2.0-py3-none-any.whl` with SHA-256 `fd638fdf0d8fb3592cd7b226f3468e3a59b02d959b2bcd50eb991ec21f35fb24` (`G:\Librarian-work\sprint-closeout-2026-11-29\reports\2026-11-29-sprint-closeout\artifacts\`) | Suite 1,009 passed; hosted CI green. The version number stays 0.2.0, so identify it by the commit and the checksum |
| Geo-Grapher runtime | **`G:\Librarian-work\geo-runtime-release`**: the wheel above plus the pinned `runtime-requirements.txt` in an isolated venv (`include-system-site-packages = false`, `mcp 1.30.0`) | Starts `serve-graphs` the way the Core does. **The earlier `sprint-closeout-geo-runtime-final` must not be used:** it was built with `--system-site-packages`, resolves the system's `mcp 2.2.0`, and Geo-Grapher refuses to start (found by the Antigravity run, 29 November) |
| Obsidian plugin | `obsidian/dist` (`main.js`, `manifest.json`, `styles.css`), also zipped as `librarian-obsidian-d3d57f0.zip` beside the wheel | Adapter contract 10 passed; lifecycle smoke passed. **Not yet driven in desktop Obsidian** |

**Real-data evidence so far** (Codex's closeout, `reports/2026-11-29-sprint-closeout/`): the fixed DataManagement folder ran in a new library.
- All 3 folder drafts passed, and none were held.
- 8 sources were captured, read, reviewed, published and accepted, each with its paper link.
- It took 21 minutes and cost $0.159.

This was a scripted Core run, not a browser run.

**Not proven yet:**
- the real-data journey through the Web UI;
- the desktop Obsidian plugin;
- tier-0 model turns and tokens, measured;
- any live library on the new code.

## 2. The brief for Antigravity: the Web UI and plugin run

**Goal:** prove the release works end to end for a person, on real data, through the Web UI and then the desktop Obsidian plugin. Change no code; report findings for review.

**Rules:**
- **Do not stop to ask.** Decide what is reversible, record the assumption in the report, and put the real questions (a policy, a spend, a live change) in one batch at the end, each with a recommended answer (the Owner, 29 November: the first run asked too many separate questions).
- **Never a live library.** Use a new test library under `G:\Librarian-work\antigravity-run-<date>\library`.
- **Never the live runtime.** Use the runtime above, in `.librarian/geographer.json`:
  ```json
  {"enabled": true, "command": ["G:/Librarian-work/geo-runtime-release/Scripts/python.exe", "-I", "-m", "geographer"], "wheel_version": "0.2.0"}
  ```
- **Spend:** at most $0.50 of DeepInfra, with the Owner's approval of this brief. Clerk and Scribe use `google/gemma-4-26B-A4B-it`. The key is loaded in-process from `D:\Resource-Library\.utility\.env`, never printed.
- **The library's settings:** `[folders] production_drafting = true` and `promotion.mode` left at `person`, so the person's buttons are what is being tested.
- **Desktop Obsidian:** back up the test vault's `.obsidian/plugins/librarian/`, copy in the release's `main.js`, `manifest.json` and `styles.css`, and keep `data.json`.

**The run, in the Web UI (the Core's own page), as the person:**
1. Start the Core on the test library. Check its readiness page names the Geo-Grapher service as running.
2. **Folders:** connect `E:\DataManagement\03-Retrieval-Routing-and-Graph-Query-Systems` (8 PDFs, under `baseline/` and `external/`). Survey it, draft the cards, and decide each one. Confirm the cards' state labels read correctly.
3. **Ingestion:** run `ingest-folder` with the folder drafts and `start_batch` approved. Watch the batch banner, the agenda and the tickets while it runs. Cancel part-way, resume, and confirm nothing finished is redone.
4. **Staging:** open each read source. Check the readable title, the paper fields of the six arXiv papers (identifier, authors, year), the evidence, and the metadata proposals. Accept them.
5. **Notes:** open the accepted notes. Each carries its `graph_paper` link, and search finds them.
6. **An unreviewed PDF:** drop one arXiv PDF into `Inbox/`, ingest it, and confirm it publishes to the library's papers graph (B3).
7. **Research:** draft an offering with no oracle assigned, and confirm its claims are held. Assign an oracle on a different model from the Lead, and confirm they are reviewed.
8. **Agenda:** every hold and ticket names its owner and what to do next.

**The run, in desktop Obsidian:** open the test vault with the plugin. Repeat steps 2, 4 and 5 from the plugin's views, then close and reopen Obsidian.

**Report:**
- `reports/<date>-antigravity-ui-run/README.md` in a clone of the release, with each step's result, screenshots, the Core's log for any failure, the spend, and anything confusing to a person;
- failures listed as findings, not fixed.

**Done when:** every step passes, or each failure is a written finding with its evidence.

## 3. The switch-over, after the Antigravity run passes (the Owner's decision)

These steps change live state, so none runs without the Owner's word. Do them one library at a time, starting with `E:\Librarian ACCEPT-02 Vault`, then Resource-Library.

1. **Quiesce:** stop the library's Core and the desktop app, so no writer is open.
2. **Back up:**
   - the library's whole `.librarian/`, including the Geo-Grapher databases and their `-wal`/`-shm` files, to `G:\Librarian-work\backups\<date>-<library>\`, checking counts and sizes;
   - `G:\Libraries\_geo-runtime` as it is;
   - the vault's `.obsidian/plugins/librarian/`.
3. **The runtime:** install the release wheel into a **new**, versioned runtime, `G:\Libraries\_geo-runtime-96a3fd8`: `uv venv`, then `uv pip install -r runtime-requirements.txt` and the wheel, with no system site-packages (copy `G:\Librarian-work\geo-runtime-release`'s recipe), and check that it starts `serve-graphs` before pointing a library at it. Point the library's `.librarian/geographer.json` `command` at it. The old runtime stays in place for rollback.
4. **The plugin:** copy the release's `main.js`, `manifest.json` and `styles.css`, keeping `data.json`.
5. **The code:** the desktop app runs the Librarian at the release commit.
6. **Check before use:**
   - the Core starts;
   - the readiness page shows Geo-Grapher running;
   - one scoped paper publication gets its Source link;
   - search and an existing `graph_paper` link still resolve.
7. **Optional:** assign an oracle on a model different from the Lead's, where research offerings are drafted.

**What does not change:**
- the report-mode checks stay in report mode, and switching them to refuse waits for a clean ACCEPT-02 run and the Owner;
- retention stays "keep everything";
- G5 leaves every existing paper generation in place.

**Rollback:** stop the Core, point `geographer.json` back at `G:\Libraries\_geo-runtime`, and restore the plugin files. If anything was written, restore the `.librarian/` backup.

## 4. After the switch-over: the backlog, most important first

The full list is in `reports/2026-11-29-progress-assessment/README.md` §4:
1. a clean ACCEPT-02 run, then switching the report-mode checks to refuse;
2. tier-0 turns and tokens measured with a real tier-0 model;
3. the Resource-Library run through publication;
4. G5's retention numbers;
5. D5 (the repertoire), M4's remaining items, G6, M1b's CI checks;
6. the Owner's open decisions and public `master` at the product review.

## 5. Fixes after the Antigravity run (29 November)

Antigravity's run found a blocker, a bug and several UI defects. Fixed and tested:

| Finding | Fix |
|---|---|
| Blocker: the Geo-Grapher runtime used the system's `mcp 2.2.0` | A new isolated runtime, `geo-runtime-release`, with the pinned requirements. Verified: `mcp 1.30.0`, `serve-graphs` starts; the old runtime fails with the reported error |
| An arXiv PDF in `Inbox/` was read in full and never published | A PDF whose own arXiv id or DOI was verified against its text is published as `third_party`. One with no such evidence stays unclassified and unpublished |
| The folder draft button never enabled | `drafting_available` was hard-coded `False`; it now follows `[folders] production_drafting` |
| "This week" showed no tickets, decisions or waiting work | It now renders the agenda's open tickets, decisions, work awaiting acceptance and the capture queue. The smoke asserts it |
| The chat's search result linked the topic "Unfiled" (404) | Topic hits are plain text |
| The Doctor named a Settings tab that does not exist | It names "Tools & integrations" and the Geo-Grapher button |

**Assigning an oracle** has no Settings control yet (see the open questions). For now: `POST /api/routes/role` with `{"role": "oracle", ...}`, as the run did.

**Ask mode:** running `ingest-folder` through the API in Ask mode waits for a person to answer and then times out (`PERMISSION_UNANSWERED`). That is the permission gate working. Approve it in the UI, or use Auto mode for a scripted run.

