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
