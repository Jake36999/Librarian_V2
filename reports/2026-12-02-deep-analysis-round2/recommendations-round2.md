# Round 2 Recommendations Roadmap

Prioritized follow-up actions based on Round 2 verification, separating immediate blocking/regression fixes (**Now**), structural trust & orchestration repairs (**Next**), and organic Librarian expansion (**Later**).

---

## Now (Immediate / Merge Blockers on Current Branch)

1. **Fix `R2-U4` — Remove `100vw` from Settings dialog CSS so Obsidian contract passes (`P1`)**
   - **Where:** [`ui/src/style.css`](file:///d:/Librarian_V2/ui/src/style.css#L440-L445) (and rebuild `src/resource_librarian/ui/app.css` + `obsidian/dist/styles.css`).
   - **Action:** Replace `calc(100vw - 32px)` / `calc(100vw - 24px)` on `dialog.lib-dialog.lib-settings` with container-relative sizing (`100%` / `cqi`) that satisfies [`tests/test_obsidian_adapter_contract.py::test_width_rules_follow_the_librarian_root_not_the_window`](file:///d:/Librarian_V2/tests/test_obsidian_adapter_contract.py#L85-L95). Add `pytest tests/test_obsidian_adapter_contract.py` to UI/Round 7 acceptance gates alongside Playwright smokes.
2. **Fix `F-03` — Block `.git/` in `read_project` (`P0/P1` secret hygiene)**
   - **Where:** [`tools/sessions.py`](file:///d:/Librarian_V2/src/resource_librarian/tools/sessions.py) / file-access guard.
   - **Action:** Reject `.git` (especially `.git/config`) alongside `.env` via `CREDENTIAL_REFUSED`.
3. **Fix `F-05` & `R2-O1` — Run `dry_run` preview checks and input validation before `broker.check` Ask prompts (`P1`)**
   - **Where:** [`registry.py`](file:///d:/Librarian_V2/src/resource_librarian/registry.py#L556-L613), [`tools/library.py`](file:///d:/Librarian_V2/src/resource_librarian/tools/library.py#L497-L505), `project_edit`.
   - **Action:** Keep argument coercion/validation (`TypeError` for Tasks signifiers like `📅`, `dry_run=True` preview paths) strictly ahead of blocking `PERMISSION_UNANSWERED` prompts so malformed calls never park an Ask-mode session for 1 second. Also ensure [`registry.py:529`](file:///d:/Librarian_V2/src/resource_librarian/registry.py#L529) handles non-`dict` `arguments` cleanly (`R2-B4`).

---

## Next (High-Leverage Reliability, Performance & UI Consistency)

4. **Fix `F-01` & Audit `F-07` — Stop `working=True` from stripping workflow/upkeep tools mid-phase (`P1`)**
   - Revisit `UPKEEP_TOOLS` / `working=True` filtering in `agent_runtime.py` & `phases.yaml` (`37` active phases currently lose up to `10` workflow/doctor/desk tools) and decide explicitly which of the `87` unreachable `contribute` tools should be deprecated, promoted to maintenance macros, or exposed by purpose.
5. **Fix `F-04` & `F-10` — Prune `os.walk` in `read_project("")` and reject active git repos in `plan_adopt` (`P1`)**
   - Replace `rglob("*")` directory traversal in `tools/sessions.py` with pruned directory descending (`os.walk` skipping `.git`, `.venv`, `node_modules`, `__pycache__`, `librarian-app` before entering) so `read_project("")` returns in milliseconds instead of hanging >12s. Refuse or warn-block git repositories inside `plan_adopt`.
6. **Fix `F-06` & `F-13` — Move default `sidecar()` outside repository roots & remove `app.py.tmp` (`P1/P2`)**
   - Default `sidecar()` outside the attached git repository (matching `Resource-Library` vault/work storage conventions), delete stale `src/resource_librarian/app.py.tmp`, and trim the `23` unused imports + begin extracting cohesive route/handler modules out of the `5,601`-LOC `app.py`.
7. **Fix UI & Search Polish (`R2-U1`, `R2-U2`, `R2-U3`, `R2-B1..B3`) (`P2`)**
   - Bring `Staging.showTopic` ([`views.ts:1166`](file:///d:/Librarian_V2/ui/src/views.ts#L1166-L1182)) to parity with `showConcept`/`showImport` (`staged_revision`, `r.refused`, `this.decisionError`).
   - Reorder `Search.searchFor` ([`views.ts:1314`](file:///d:/Librarian_V2/ui/src/views.ts#L1314-L1320)) so `queryInput.value = term` precedes any `change` dispatch, add epoch cancellation guards to `Search.run` / `Search.runWork`, guard `_name_qualifies` length ratio against short names, preserve `_catalogue_rollups` across `_everything()` recursive sub-calls, and skip malformed rows cleanly in `_compact_search_items`.

---

## Later (Platform & Documentation Sync)

8. **Operationalize Live MCP Core Health & `F-08` Recovery**
   - Ensure the Core host for `C:\Users\jakem\Librarian ACCEPT-02 Vault` has clean supervisor/auto-start diagnostics from MCP clients so sessions do not cold-fail with `CORE_REQUIRED`.
9. **Bring `F-11`, `F-12`, and `F-14` into Sync**
   - Grant scoped read-only project lookup tools (or explicit exclusion rationale) to `HELPER_TOOLS` (`F-11`), audit Claude Code `plugin/` surface parity (`F-12`), and update `docs/access-model.md` from `12` tools to `56` (`MAX_BUNDLE_TOOLS`, `F-14`).
10. **Low-Cost Verification Pattern Going Forward**
    - Retain Round 2's dual verification workflow: use cheap bounded `DeepSeek-V4.1-Flash` packets (`~$0.04`/round via `scripts/delegate_deepinfra.py`) to spot subtle edge bugs (`R2-B1`, `R2-U1`, `R2-U2`), **always** gated by Antigravity AST/test/source checks (`tests/test_obsidian_adapter_contract.py` + `pytest` + `ui/*.mjs`) to reject inflated severities (`F3.1`) and catch cross-surface contract breaks (`100vw`).
