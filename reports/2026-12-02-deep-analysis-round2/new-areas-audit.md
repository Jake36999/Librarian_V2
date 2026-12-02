# New Areas Audit (Rounds 5–7 & Option A)

This report audits the newly introduced surfaces and fixes referenced in [librarian ui fix and improvment rounds..txt](file:///c:/Users/jakem/Documents/librarian%20ui%20fix%20and%20improvment%20rounds..txt) across four areas: Search Recall & Result Handles, Agent Truthfulness & `apply`/`learn` Authoring, Workflow & Folder-Service Error Paths, and Web UI / Obsidian Parity.

---

## 1. Search Recall & Compact Projection (`search.py`, `result_handles.py`)

### What works well (Verified)
- **Rare-entity recall boost:** In Channel 1 Dogfood v2 on a seeded corpus (`index(rebuild=True)`), querying `"HippoRAG research paper summary"` (`intent="orient"`) returned `EXT_O3_2405.14831_HippoRAG` at rank `1.0`. Querying `"HippoRAG graph retrieval augmentation"` (`intent="all"`) also returned `EXT_O3_2405.14831_HippoRAG` #1 with advisory `"covered - the best answer accounts for 3 of 4 distinctive terms, and 10 sources agree"`.
- **Whole-item `search` projection & exact rehydration:** For an oversized `9,422`-character `search` result (`> 6,000` `RESULT_HANDLE_THRESHOLD`), `Loop._result_handles.project(...)` emitted `oversized_result: true` in `4,649` serialized characters (`<= 4,800` `RESULT_PROJECTION_CHARS`), preserving `9` complete result items out of `11` (`results_shown: 9, results_total: 11`) cleanly without slicing JSON mid-object. Paging via `read_result(handle=..., offset=...)` reconstructed the full `9,422`-character payload byte-identically (`reconstructed_exact: true`). `tests/test_round6_search_and_bundles.py` passed (`23 passed in 7.45s` batch).

### Remaining edge cases (Verified by code inspection)
- **R2-B1 — `_name_qualifies` length ratio can over-qualify long query terms ([`search.py`](file:///d:/Librarian_V2/src/resource_librarian/search.py#L587-L600)):**
  - Lines `598–600` qualify a note name if `len(clean_term) / len(flat_name) >= NAME_MIN_NAME_COVERAGE` whenever `term` matched. For very short note names (e.g., `Go`, `C`), a long matched term (e.g., a token containing or matching `"golang"` vs `"Go"`) yields coverage ratios `> 1.0`, satisfying the threshold without bounding `len(clean_term) <= len(flat_name)` or verifying substring dominance of `flat_name` vs `clean_term`.
- **R2-B2 — `_everything()` clears `engine._catalogue_rollups` per intent ([`search.py`](file:///d:/Librarian_V2/src/resource_librarian/search.py#L635-L674)):**
  - `search()` initializes `engine._catalogue_rollups = None` on entry (`search.py:674`), and `_everything()` invokes `search()` recursively for each sub-intent (`search.py:635–638`), discarding and recomputing cached catalogue rollups multiple times per `"all"` query.
- **R2-B3 — `_compact_search_items` aborts on first non-conforming row ([`result_handles.py`](file:///d:/Librarian_V2/src/resource_librarian/result_handles.py#L299-L311)):**
  - If any element in `result["results"]` is not a `dict` or lacks both `name` and `path`, `_compact_search_items` returns `None`, causing the caller to fall back to raw JSON truncation instead of projecting valid rows.

---

## 2. Agent Truthfulness, `apply`/`learn` Stances & Ordering (`registry.py`, `sessions.py`, `library.py`)

### What works well (Verified)
- **Truthful permission-mode notes:** Dogfood v2 confirmed:
  - No-session `Ask` mode mentions non-Plan status (`volatile_no_session_ask_mentions_not_plan: true`).
  - No-session `Plan` mode mentions Plan status (`volatile_no_session_plan_mentions_plan: true`).
  - Inside `audited` sessions, `_permission_mode_note()` emits `""` (`volatile_audited_omits_permission_note: true`), keeping G5 cap tests (`F-02`) exact.
- **`TOOL_BUNDLE_REFUSED` next-step clarity:** Calling `web_search` during `explore:frame` refused with both the full offered bundle list and the unlocking phase (`"it becomes available in phase(s): search — complete 'frame' and call \`advance\` to reach it"`). Calling `create_project` in `explore:frame` explicitly stated `"'create_project' is not offered in a 'explore' session"`.
- **Option A `apply` & `learn` flows:**
  - `open_session(purpose="apply", ...)` -> `advance(target="find")` unlocked `write_note`, `edit_note`, and `task_add` in `apply/find`.
  - `write_note` wrote `Notes/HippoRAG Summary.md` (`ok: true`), and `task_add` appended a dated milestone (`ok: true`).
  - `open_session(purpose="learn")` given a summary/note request emitted the Option A advisory pointing to `apply` (`check_in -> find -> check_out`) or `explore`.
  - `update_plan` with a non-existent `project` inside `apply` raised the clearer Option A message telling the agent an `apply` session does not require a Project note (`sessions.py:417–422`).
  *(Note: in Dogfood v2, calling `edit_note` with `heading`/`body` instead of `section`/`text` failed argument validation as expected by [`authoring.py`](file:///d:/Librarian_V2/src/resource_librarian/tools/authoring.py#L241).)*

### Remaining defects (Verified)
- **R2-O1 — `task_add` validates Tasks signifiers *after* `broker.check` ([`library.py`](file:///d:/Librarian_V2/src/resource_librarian/tools/library.py#L497-L505), [`registry.py`](file:///d:/Librarian_V2/src/resource_librarian/registry.py#L600)):**
  - When calling `task_add(..., text="Review HippoRAG 📅 2026-12-10")` under `Ask` mode, `registry.call()` prompts `broker.check` first (`registry.py:600`), waits `1,050.2ms`, refuses with `PERMISSION_UNANSWERED`, and **parks the session** before `task_add()` reaches `if any(s in text for s in agenda.SIGNIFIERS)` (`library.py:502`). This reproduces the exact polish item noted in the Option A notes, and mirrors **F-05** (`project_edit(dry_run=True)`).
- **R2-B4 — Early Plan-mode `dry_run` check reads raw `arguments` before `coerce()` ([`registry.py`](file:///d:/Librarian_V2/src/resource_librarian/registry.py#L526-L556)):**
  - At `registry.py:529`, `dry_run_early = ((arguments or {}).get("dry_run") is True ...)` runs before `coerce(spec, arguments or {})` at `registry.py:556`. Passing a non-`dict` `arguments` value raises an unhandled `AttributeError` rather than a typed `Refusal` or `TypeError`. Notably, **this is not a Plan-mode security bypass** (contrary to DeepInfra's P0 overstatement): both branches fail closed before tool execution.
- **`F-01` & `F-07` carry-over:** `working=True` strips `10` tools across `37` active phases (`add_project:*`, `explore:*`), and `87/178` `contribute` tools remain unreachable.

---

## 3. Workflow & Folder-Service Error Paths (`workflows.py`, `folder_intake.py`)

- **Verified Round 5 fixes:**
  - `folder_survey` on a missing path fails explicitly with `"FOLDER_REFERENCE: folder not found: ..."` instead of an opaque `FileNotFoundError`.
  - `folder_survey` card action text clearly specifies read-only metadata survey (`"survey folder metadata into the library's folder inventory (read-only on your folder)"`).
  - `clear_enrichment_backlog` workflow steps cover both `captured` and `still_waiting` outcomes (`round2_dogfood_results.json`).
- `tests/test_workflows.py` and `tests/test_round5_ux_and_agent_fixes.py` passed inside Round 2 test runs.

---

## 4. Web UI / Obsidian Parity, Build Freshness & Edge Cases (`ui/src/`, `obsidian/dist/`)

### Build, Typecheck & Smoke Verification
- **TypeScript:** `npx --prefix ui tsc --noEmit -p ui/tsconfig.json` exited `0` (0 errors across `17` files, `8,467` TS LOC).
- **Asset parity:** [`ui/build.mjs`](file:///d:/Librarian_V2/ui/build.mjs) outputs match source mtimes/sizes: `ui/src/style.css` (`59,215` bytes) matches both `src/resource_librarian/ui/app.css` and `obsidian/dist/styles.css` identically; `src/resource_librarian/ui/app.js` (`488,747` bytes) and `obsidian/dist/main.js` (`488,370` bytes) have newer mtimes (`1796214074.98`, `1796214094.65`) than `ui/src/views.ts` (`1796213863.54`), `pane.ts`, and `main.ts`.
- **Node/Playwright Smoke Suite:** All **6/6** smoke scripts exited `0`:
  - `ui/obsidian-view-smoke.mjs` (retry, explicit takeover, protocol recovery, disposal)
  - `ui/phase8-folder-intake-smoke.mjs` (`4` checks passed)
  - `ui/phase8-model-card-smoke.mjs` (`4` checks passed)
  - `ui/phase8-catalogue-smoke.mjs` (`7` checks passed)
  - `ui/phase8-workspace-smoke.mjs` (`4` checks passed)
  - `ui/permissions-staging-smoke.mjs` (`PASS`)

### UI Regressions & Verified Edge Cases
1. **R2-U4 (P1 Regression) — `100vw` in Round 7 Settings dialog breaks Obsidian adapter contract:**
   - [`ui/src/style.css`](file:///d:/Librarian_V2/ui/src/style.css#L440-L445) sets:
     - line `442`: `width: min(1120px, calc(100cqi - 32px), calc(100vw - 32px));`
     - line `444`: `max-width: calc(100vw - 24px);`
   - The identical CSS is bundled into `obsidian/dist/styles.css`.
   - Running `pytest` on [`tests/test_obsidian_adapter_contract.py::test_width_rules_follow_the_librarian_root_not_the_window`](file:///d:/Librarian_V2/tests/test_obsidian_adapter_contract.py#L85-L95) **failed** (`assert not re.search(r"\d+vw\b", css)` matched `'100vw'`). Because `<dialog>` sits in the browser top layer where `100vw` sizes against the full Obsidian window rather than a narrow split pane, MF-008 explicitly forbids `\d+vw`. Round 7 UI verification tested Web UI viewports (`1280x800`, `1015x914`, `760x720`) without re-running `test_obsidian_adapter_contract.py`.
2. **R2-U1 (P2) — `Staging.showTopic` lacks `staged_revision` & `decisionError` parity ([`views.ts`](file:///d:/Librarian_V2/ui/src/views.ts#L1166-L1182)):**
   - `showConcept` (`views.ts:1097–1109`) and `showImport` (`views.ts:1141–1151`) forward `staged_revision`, include `r.refused` in thrown error messages, and render via `this.decisionError(status, item.id, e)`.
   - `showTopic` (`views.ts:1172–1180`) omits `staged_revision`, omits `r.refused` from its `Error(...)` string, and falls back to `clear(status, ...)`, bypassing stale-revision draft recovery UX.
3. **R2-U2 (P2) — `Search.searchFor` & `activity` fire `change` before query normalization ([`views.ts`](file:///d:/Librarian_V2/ui/src/views.ts#L1314-L1325)):**
   - `searchFor(term)` (`views.ts:1315–1319`) dispatches `scopeSelect.dispatchEvent(new Event("change"))` on line `1316` *before* assigning `this.queryInput.value = term` on line `1317`. Because `scope.onchange` (`views.ts:1295`) calls `if (query.value.trim()) void run()`, switching scope with a pre-existing query triggers a wasted API request for the old query immediately followed by the new query. `activity()` (`views.ts:1322–1325`) exhibits the same auto-run side effect if `query.value` is populated.
4. **R2-U3 (P2) — `Search.run` / `Search.runWork` lack stale-request epoch guards ([`views.ts`](file:///d:/Librarian_V2/ui/src/views.ts#L1329-L1384)):**
   - Unlike `Staging.load()`, neither `run` nor `runWork` checks a monotonic request id after awaiting `this.api.tool(...)`, allowing slower earlier responses to overwrite newer search results.
5. **R2-U5 (P2 Carry-over edge cases from [Round 7 notes](file:///c:/Users/jakem/Documents/librarian%20ui%20fix%20and%20improvment%20rounds..txt#L508-L509)):**
   - Catalogue `<summary>` still does not appear until an underlying catalogue item exists; `0` waiting folders and `0` Oracle tickets were available in the Round 7 verification vault; `This week -> Later (1)` date tokens (`📅 2026-12-09`) still wrap across lines in narrow containers.
