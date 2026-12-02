# Round 2 Remediation Audit (`F-01` .. `F-15` & Rounds 5–7 / Option A)

This report checks every Round 1 finding (`F-01`..`F-15`) and every claimed improvement from Rounds 5, 6, Option A, and Round 7 ([notes](file:///c:/Users/jakem/Documents/librarian%20ui%20fix%20and%20improvment%20rounds..txt)) against live execution on an isolated scratch vault (`scratch/round2_dogfood_results.json`), the 23-file `pytest` battery, the 6 Node/Playwright smoke checks, and direct source inspection.

---

## 1. Round 1 Findings Audit (`F-01` .. `F-15`)

### Fixed in Round 2 (2 items)

- **F-02 — G5 cap preflight test (`test_the_cap_stops_a_call_before_it_is_sent`) — FIXED (Verified)**
  - **Verification:** Passed both standalone (`tests/test_g5_readiness.py::test_the_cap_stops_a_call_before_it_is_sent`, part of `23 passed in 7.45s`) and inside the 23-file `pytest` battery (`task-477`).
  - **Why it fixed cleanly:** In Channel 1 Dogfood v2 (`volatile_audited_omits_permission_note: true`), `loop.py` `_permission_mode_note()` returns `""` inside `audited` sessions while emitting explicit mode banners outside audited mode (`volatile_no_session_ask_mentions_not_plan: true`, `volatile_no_session_plan_mentions_plan: true`), preserving exact byte budgets for G5 cap accounting.

- **F-09 — `macro_run` hyphen vs underscore card trap — FIXED (Verified)**
  - **Verification:** Dogfood v2 called `macro_run(macro="intake-to-stage")` -> `ok: true` (`12.2ms`) and `macro_run(macro="inspect-map-source")` -> `ok: true` (`30.6ms`). `macro_run` card `why` now cites snake-case names (`"a known path such as inspect_map_source or intake_to_stage fits"`).
  - **Code basis:** [`tools/macros.py`](file:///d:/Librarian_V2/src/resource_librarian/tools/macros.py) normalizes `-` -> `_`, and [`registry.py`](file:///d:/Librarian_V2/src/resource_librarian/registry.py#L643-L646) normalizes `macro` arguments at dispatch time.

### Partially Improved (2 items)

- **F-07 — Reachability gap in `contribute` tool bundles — PARTIALLY IMPROVED (`89` -> `87` unreachable)**
  - **Measured delta:** Out of `178` `contribute` tools (`213` total `curate` tools; `MAX_BUNDLE_TOOLS = 56`):
    - `offered_working_false_count`: `89`
    - `offered_working_true_count`: `79`
    - `never_offered_even_via_macro_contrib_count`: **`87`** (down by `2` from Round 1's `89`; `write_note`, `edit_note`, and `task_add` are newly reachable via `apply/find` or `plan`/`next`, with `task_add` also present in plan/next bundles).
    - `never_offered_under_working_true_count`: **`97`**.
  - **Conclusion:** Option A unlocked practical authoring (`write_note`, `edit_note`, `task_add`) inside `apply/find`, but `87` registered `contribute` tools remain structurally unreachable from phase bundles or macros.

- **F-15 — Prior `test_adoption.py` failure in `.pytest_cache` — NOW PASSING (Verified)**
  - **Verification:** `tests/test_adoption.py` ran to completion inside `task-477` (`360 passed, 1 failed, 1 deselected`) with zero failures in `test_adoption.py`.

### Still Open (11 items)

- **F-01 — `UPKEEP_TOOLS` + `working=True` strips tools across active phases — STILL OPEN (expanded `36` -> `37` phases)**
  - **Evidence:** Dogfood v2 exhaustive phase matrix (`bundle_selection(..., working=False)` vs `working=True` across non-terminal phases) recorded **`stripped_by_working_true_active_phases_count: 37`** (up from `36` in Round 1), stripping `10` distinct tools (`desk_show`, `doctor`, `evaluate`, `filters`, `list_claim_runs`, `provenance_check`, `run_list`, `run_pipeline`, `run_resume`, `run_status`) from active `add_project:*` and `explore:*` phases.

- **F-03 — `read_project` reads `.git/config` — STILL OPEN (Verified)**
  - **Evidence:** On a disposable vault with `D:\Librarian_V2` attached as a project root, `read_project(".env")` failed closed with `ValueError: CREDENTIAL_REFUSED: .env`, whereas **`read_project(".git/config")` succeeded (`dotgit_ok: true, dotgit_chars: 660`)**. Any token embedded in git remote URLs remains readable by project-scoped calls.

- **F-04 — `read_project("")` unpruned `rglob("*")` hangs >12s — STILL OPEN (Verified)**
  - **Evidence:** Executing the exact unpruned `rglob("*")` exclusion filter from [`tools/sessions.py`](file:///d:/Librarian_V2/src/resource_librarian/tools/sessions.py) against `D:\Librarian_V2` timed out at `12s` (`timed_out: true, timeout_s: 12`) because hidden/vendor trees such as `.venv`, `.git`, and `node_modules` are traversed before filtering relative parts.

- **F-05 — `project_edit(dry_run=True)` stalls and parks Ask-mode sessions — STILL OPEN (Verified)**
  - **Evidence:** Calling `project_edit(..., dry_run=True)` in an `Ask`-mode session waited `1037.1ms`, failed with `refused: "PERMISSION_UNANSWERED"` (`"project_edit waited 1s for a person; the session is parked"`), and left `session_status_after: "parked"`.

- **F-06 — Default `sidecar()` path writes inside repository root — STILL OPEN (Verified)**
  - **Evidence:** With no override, `sidecar()` resolves to `D:\Librarian_V2\librarian-app` (`would_write_into_repo: true`).

- **F-08 — Live MCP Core (`ACCEPT-02`) unavailable — STILL OPEN (Verified)**
  - **Evidence:** Calling `librarian_librarian:vault_status` live returned `CORE_REQUIRED: the Core recorded for C:\Users\jakem\Librarian ACCEPT-02 Vault is no longer running`. Host recovery remains manual or dependent on external CLI startup.

- **F-10 — `plan_adopt` accepts an active git repository — STILL OPEN (Verified)**
  - **Evidence:** Calling `plan_adopt` targeting `D:\Librarian_V2` returned `ok: true, git: true, markdown_files: 15381, excludes_count: 620`.

- **F-11 — `HELPER_TOOLS` exposes zero project-reading tools — STILL OPEN (Verified)**
  - **Evidence:** Intersection of `delegate.HELPER_TOOLS` with `{"project_scan", "project_map", "read_project", "extract_plan"}` remains `[]`.

- **F-12 — Claude Code `plugin/` surface parity — NOT TARGETED / UNCHANGED**
  - Rounds 5–7 focused on Web UI, Obsidian, search/projection, and Core phase UX; `plugin/` parity was not re-scoped by those rounds.

- **F-13 — `app.py` monolith, `app.py.tmp` stray artifact, `23` unused imports — STILL OPEN (Verified)**
  - **Evidence:** `scratch/collect_code_metrics.py` verified `src/resource_librarian/app.py` stands at `5,601` LOC, `src/resource_librarian/app.py.tmp` still exists on disk (`True`), and AST static inspection reports `23` unused imports across `src/resource_librarian/`.

- **F-14 — `docs/access-model.md` 12-tool cap doc drift — STILL OPEN (Static / Carry-over)**
  - Runtime `agent_runtime.MAX_BUNDLE_TOOLS` is `56`; `docs/access-model.md` still references the older 12-tool ceiling noted in Round 1.

---

## 2. Claimed Deliverables from Rounds 5, 6, Option A, and Round 7

| Initiative | Claimed Change ([notes](file:///c:/Users/jakem/Documents/librarian%20ui%20fix%20and%20improvment%20rounds..txt)) | Verification Result | Details |
|---|---|---|---|
| **Round 5 (Backend/Folder)** | Clearer `FOLDER_REFERENCE` missing-folder refusal, read-only action label on `folder_survey`, `clear_enrichment_backlog` handles `captured` + `still_waiting` | **Confirmed** | Dogfood v2 observed exact `FOLDER_REFERENCE: folder not found: ...`, read-only `folder_survey` label, and workflow outputs `["captured", "still_waiting"]`. |
| **Round 6 (Search & Projection)** | Rare-entity search boost + compact `search` projection under `4,800` chars + `read_result` exact rehydration | **Confirmed** | HippoRAG query ranked `EXT_O3_2405.14831_HippoRAG` #1 (`1.0`); `9,422` char result projected to `4,649` chars (`<= 4,800`, `9/11` rows intact) and reconstructed byte-identically. |
| **Round 6 (Bundles & Prompts)** | `TOOL_BUNDLE_REFUSED` names offered tools + unlocking phases; `_permission_mode_note` truthful without session and silent in `audited` | **Confirmed** | Tested `web_search` and `create_project` in `explore:frame`, plus no-session Ask/Plan notes and `audited` silence. |
| **Option A (`apply` & `learn`)** | `apply` (`check_in -> find -> check_out`) exposes `write_note`, `edit_note`, `task_add` without Coach stance; `learn` advises `apply` when asked for summaries; `update_plan` clarifies `project` not needed outside bootstrap purposes | **Confirmed (with 1 known polish defect)** | `open_session(apply)` -> `advance(find)` exposes all 3 authoring tools; `write_note` & `task_add` succeed; `update_plan(project=...)` emits exact non-bootstrap message; **defect confirmed:** `task_add` validates `📅` signifiers after `broker.check` (`R2-O1`). |
| **Round 7 (17 UI/UX Fixes)** | Layout/scroll/focus/sticky positioning, Settings dialog sizing, contrast, accessibility, bundle rebuild across Web UI & Obsidian | **Partially Regressed (`R2-U4`)** | `tsc --noEmit`, build asset parity (`ui/src` -> `src/resource_librarian/ui` + `obsidian/dist`), and all 6 Node smoke checks pass, **but** `dialog.lib-dialog.lib-settings` (`style.css:442,444`) introduced `100vw`, failing [`test_obsidian_adapter_contract.py::test_width_rules_follow_the_librarian_root_not_the_window`](file:///d:/Librarian_V2/tests/test_obsidian_adapter_contract.py#L85-L95). |
