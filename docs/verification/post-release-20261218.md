# After the 3.0.0 release: 18 December 2026

Operations on the live libraries after the release. Each one went through the app or the Core.

## BCR-16: the V1 key file and V1 import status

- **The key file has moved.**
  - `D:\Resource-Library\.utility\.env` moved to `~/.config/resource-librarian/v1-utility.env`, hash-verified, and the original was removed.
  - It held three key names: OPENAI_API_KEY, DEEPINFRA_API_KEY and TAVILY_API_KEY.
  - The Core's own key file, `~/.config/resource-librarian/.env`, already holds the same DeepInfra and Tavily values. They were compared by hash only.
- **Development scripts.** These now default to the Core's key file: `delegate_deepinfra.py`, `run_c3_commission.py`, `run_e_measured_research.py`, `validate_deepinfra_current.py`, `g5_measure.py`, plus `docs/agent-guide.md`.
- **Outside readers of the old path, left as they are:**
  - the legacy Geo pipeline `stage2_extract_nodes.py`, which now reports "Key file not found";
  - Aletheia `delegate.py`, which falls back to its own file or the environment.
- **`v1_import_status` on D:** read through the Core. There has been no import: the manifest is empty, nothing is staged and the history is empty.
- **`v1_import_plan` on D:** read-only, about 6 minutes; source fingerprint `115a087b32a52dc6495ccda4`. It lists 829 rows:

  | Outcome | Rows |
  |---|---|
  | Already held | 348 |
  | Left out | 287 |
  | Would stage | 194 |

  The 194 to stage are 130 concept/term, 52 concept/pattern and 12 source/model.
- **Open:** the Owner decides whether to stage the 194 or decline them.

## OPS-02: the 10 residual D: folder cards

- The Owner agreed the table of decisions:

  | Purpose | Authorship | Cards |
  |---|---|---|
  | research-docs | third_party | 3 |
  | third-party | third_party | 1 |
  | exclude | — | 3 |
  | own-current | owner_created | 3 |

- The decisions were sent through `/api/folders/accept` on the 3.0.0 Core, and all 10 were refused as `FOLDER_STALE`. Nothing was accepted.
- **Re-survey (Owner yes).** The three roots `E:\DataManagement\03-Retrieval-Routing-and-Graph-Query-Systems`, `E:\DataManagement` and `D:\Resource-Library` took 8, 9 and 13 s.
  - `E:\DataManagement` is a junction to `E:\Librarian Research Assortment\DataManagement`.
  - The survey filed 3 + 14 new staged cards under the target path instead of refreshing the old cards. The D: root shows 4 staged and 14 accepted.
- No card moved, and the legacy move stays disabled. This is tracker FLAG-07.

### Why it was brittle (Owner: "the system shouldn't be this brittle, but put that in the log")

The diagnosis was read-only, run on D: with the 3.0.0 code.

1. **A library-wide barrier.** Accepting any folder re-checked every accepted folder in the library that is read, on every root. On D:, 20 of them no longer matched:
   - the live `D:\Librarian_V2` repository, which is always changing;
   - the Aletheia ToolSet;
   - the detached `F:\knowledge_compiler_engine` root;
   - `external` folders moved away during restructuring.

   Any one of these refused every decision everywhere. The 20 November fix exempted excluded folders for the same reason, but the barrier stayed library-wide for folders that are read.
2. **Card identity depended on how a root was spelled.** Cards were filed under the junction `E:\DataManagement`, but the survey reports the target path. So no survey ever refreshed or retired them, and the four vanished `external` cards stayed accepted. A re-survey filed duplicates instead.

**Fix 68.**
- Accept checks only the folders in the graphs the decision rebuilds. Geo-Grapher rebuilds only those graphs. With no target graph and an earlier application it still checks everything.
- A survey treats cards filed under another spelling of the same real root as its own:
  - it refreshes decided cards in place;
  - it replaces undecided copies;
  - it retires folders that are gone;
  - it clears the earlier duplicates.

**Dry run on D: with the fixed code.**
- The unrelated roots no longer block, and `baseline` clears.
- `needs-ocr-stopgap` and the `14-…` cards still wait on four moved `*/external` cards. A survey on the fixed build retires them.
- 8 of the 10 old cards have folders that moved or changed, so their decisions go on the cards that the fixed survey files.
- Live use needs a build with fix 68 installed on D:.

## OPS-03: Parallax Geo runtime

- Through Settings: Stop Geo-Grapher, then Choose Geo-Grapher runtime. The system folder dialog opened frontmost, which pauses background clicks, and it closed without a choice.
- Geo was started again on 0.2.0 and is healthy.
- **Open:** the person's two clicks in the dialog.

## Hosted CI after the release (tracker FLAG-08)

| Run | Result | Failing test |
|---|---|---|
| Tag v3.0.0, Core CI | 1 failed, 3,962 passed | `test_delegation_controller::test_target_moved_before_landing_blocks_and_keeps_the_candidate` (thread alive) |
| Tag v3.0.0, Release bundle | 1 failed, 3,963 passed | `test_shutdown::test_shutdown_cancel_reaches_an_active_provider_call` (1.06 s against 1 s) |
| Master 057a32e, Core CI | 1 failed, 3,962 passed | `test_delegation_controller::test_repair_rounds_go_to_the_doctor_not_the_worker` (thread alive) |
| Branch 057a32e | passed | — |

## 3.0.1 installed (Owner: "Build and install 3.0.1")

**Build and checks.**
- Commit `9f8baaa` (fix 68 plus version metadata).
- CI 8/8.
- `build-release.ps1`, whole suite included: 3,969 passed.
- Wheel `resource_librarian-3.0.1-py3-none-any.whl`, SHA-256 `012939fe1ca926d548eb73ad3d6d0d9abcb36b6b92a47df4cea38fe2bb0814ab`.
- Installed-wheel smoke and packaged-adapter smoke both passed, 198 tools.

**Backup** to `E:\Librarian-archive\v3.0.1-20261218\pre-install`: 64,745 files, 25.2 GB, hash-verified. The only two files not copied were the live `runtime\vault.lock` markers, which the running Cores held.

**Install.**
- Both libraries were closed through the UI ("Close this library").
- The wheel went into `G:\Libraries\_librarian-v3\venv`, and both Cores were restarted.
- Settings on both shows `Core: v3.0.1 · commit 9f8baaaa3ae5 · (installed)`, and Geo is healthy on both.

**Re-survey on 3.0.1** (the three roots the Owner approved): `03-Retrieval…` 13 s, `E:\DataManagement` 11 s, `D:\Resource-Library` 20 s.
- The junction cards were recognised:
  - 19 accepted decisions under `E:\DataManagement` were refreshed in place;
  - no folder path has two live cards;
  - the three undecided duplicates were replaced by their current cards.
- The other 7 old cards were retired:
  - `03/external`, `14-Generated-Research-2026-11-19` (with level-1 and level-2) and `.librarian-app` are gone from disk;
  - the two `13-Quarantine…` folders are still on disk, but the survey now leaves them out. Fix 69 corrects their reason.

**Mapping the Owner's table onto current cards.**

| Old card | Decision | Current card |
|---|---|---|
| needs-ocr-stopgap | research-docs, third_party | `6c304f08` |
| 03/baseline | research-docs, third_party | `c4c4baf2` |
| 03/`.` | research-docs, third_party | `74082fe6` |

The other 7 decisions have no folder left to decide.

**Legacy cleanup preview on 3.0.1.** 12,588 can move, 219 are preserved, 24 need review, and qualification is not complete. The 24 are:
- the 3 above;
- 15 new current cards: the DataManagement topic folders 01-10, the DataManagement and D: roots, `06-Papers`, `internal docs` and `03/supplemental`;
- the 7 retired cards.

### Fix 69: retired cards no longer hold the cleanup forever

- A card that a survey set aside (folder gone, left out, or carried by its twin card) cannot be accepted, because accepting reads the folder. Yet it counted as "needs review", so the cleanup could never qualify.
- It now counts as kept history, with the reason "retired by a survey: …".
- The retire reason now says "the survey now leaves this folder out" when the folder is still on disk.
- Tests:
  - `test_folder_review.py::test_a_card_a_survey_retired_does_not_hold_the_legacy_cleanup`
  - `test_folder_review.py::test_a_folder_still_on_disk_but_left_out_is_not_called_gone`

### The Owner's three matching decisions accepted (Owner: "Accept the 3")

Each was sent through `/api/folders/accept` on 3.0.1 and accepted in 10-11 s. Geo-Grapher 0.3.2 reported each graph application as complete.

| Card | Folder | Decision | Graph |
|---|---|---|---|
| `6c304f08` | `needs-ocr-stopgap` | research-docs, third_party | `Resource-Library-DataManagement-third-party-papers` |
| `c4c4baf2` | `03/baseline` | research-docs, third_party | `…-03-Retrieval-Routing-and-Graph-Query-Systems-third-party-papers` |
| `74082fe6` | `03` root | research-docs, third_party | `…-03-Retrieval-Routing-and-Graph-Query-Systems` |

- The `03` root's folder fingerprint changed since the original decision, because `external` moved out. The decision is the one the Owner made.
- The cleanup preview afterwards: 12,588 can move, 222 are preserved, 21 need review, and 20 are unqualified.
- What remains:
  - the 15 new current cards, for a person to decide;
  - the cards retired by a survey, which clear with fix 69 once it is installed.

## 3.0.2 installed (Owner: "Build and install 3.0.2")

**Build and checks.**
- Commit `58fab0c` (fix 69 plus version metadata).
- CI 8/8.
- `build-release.ps1`, whole suite included: 3,971 passed.
- Wheel `resource_librarian-3.0.2-py3-none-any.whl`, SHA-256 `a8a510471e6fdd6c49d7978d681238daceafa912624bc2bd6f61973c73ccd80b`.
- Installed-wheel smoke and packaged-adapter smoke both passed, 198 tools.

**Backup** to `E:\Librarian-archive\v3.0.2-20261218\pre-install`: 64,729 files, hash-verified. The only two files not copied were the live `vault.lock` markers.

**Install.**
- Both libraries were closed through the UI, the wheel went into `_librarian-v3\venv`, and both Cores were restarted.
- Settings, Health & diagnostics on both shows `Core: v3.0.2 · commit 58fab0c27953 · (installed)`, and Geo is healthy.

**Cleanup preview on 3.0.2:** 12,588 can move, 229 are preserved, 14 need review and 13 are unqualified.
- The 7 survey-retired cards now count as history ("retired by a survey: …").
- The 14 that remain are the current cards the Owner has yet to decide:
  - the DataManagement topic folders 01-10;
  - the D: root, `06-Papers`, `internal docs` and `03/supplemental`.

## The 14 remaining D: folder cards accepted (Owner: "Apply the table")

All 14 cards were accepted on 3.0.2 through `/api/folders/accept`, each with its current fingerprint, and each Geo 0.3.2 application completed.

| Folders | Purpose | Graph | Authorship |
|---|---|---|---|
| DataManagement topic folders 01-10 | research-docs | `Resource-Library-DataManagement-third-party-papers` | third_party |
| `03/supplemental` | research-docs | `Resource-Library-03-Retrieval-Routing-and-Graph-Query-Systems-third-party-papers` | third_party |
| `06-Papers` | research-docs | `Resource-Library-Resource-Library-third-party-papers` | third_party |
| `internal docs` | own-docs (the survey suggested third-party only because it found a licence file) | `Resource-Library-Resource-Library-docs` | owner_created |
| D: root | own-current | `Resource-Library-Resource-Library` | owner_created |

The request bodies are in `G:/Librarian-work/shards/folder-decisions-14.json`.

**Timings.** Most accepts took about 10 s each. Three took much longer:
- `06-Papers` took 517 s.
- `internal docs` took 10,317 s (2.9 h). It was a new graph, and its Geo apply read steadily the whole time.
- The D: root took 96 s.

There were no errors.

**Cleanup preview after the accepts:**
- 12,588 can move.
- 243 are kept by a decision or history.
- 0 need review, 0 are unqualified, and qualification is complete.
- Fingerprint `6ccb6c8a…`.

The legacy move itself has not been run.

## Legacy folder-card move applied on D: (Owner: "Run the move")

**Before the move.**
- A fresh hash-verified backup went to `E:\Librarian-archive\v3.0.2-20261218-premove`: 64,729 files. The only two files not copied were the live `vault.lock` markers.
- A fresh preview was taken, and the move was set to stop if its counts changed. They had not: 12,588 candidates, 243 kept, 0 need review, qualification complete, fingerprint `6ccb6c8a…`.

**The move.** `/api/folders/prune/apply` with that fingerprint returned HTTP 200 in 11 s:
- removed 12,588;
- 243 remain (total 12,831).

**The journal** is `D:\Resource-Library\.librarian\quarantine\folder-prune-6bfcb033a2644249bab7b493e65bfc79`. It holds a manifest plus 12,588 card files.

**Restorability, checked read-only.**
- Restore covers the whole journal at once, so a test restore would have undone the move. The journal was checked the way restore checks it, without restoring:
  - 12,588 of 12,588 files match their manifest SHA-256;
  - none are missing;
  - none conflict with a card in `staging/folder`, which now holds 243.
- To undo, use Folders, then Restore, with that journal name.
