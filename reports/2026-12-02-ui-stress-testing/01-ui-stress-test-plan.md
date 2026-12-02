# UI stress-test plan: live sessions driven through the real interface

Date: 2026-12-02 · Branch: `analysis/2026-12-01-deep-analysis` · Status: **plan, nothing run yet**

## 0. What changed since the deep analysis (verified against the working tree today)

The deep analysis (12-01) predates Rounds 6/7 and Option A. I re-checked each finding against the current code, so this plan targets what is actually still open.

| Finding | State today | Evidence |
|---|---|---|
| F-01 `UPKEEP_TOOLS` strips 10 tools when a session is working | **Still open.** Offered at `working=False`, gone at `working=True`: `desk_show doctor evaluate filters list_claim_runs provenance_check run_list run_pipeline run_resume run_status` | `loop.py:158-167,303`; reachability probe run today |
| F-02 G5 cap test | **Now passes** (`test_g5_readiness.py::test_the_cap_stops_a_call_before_it_is_sent` + `test_library_status_tools.py`, 5 passed) | pytest today |
| F-03 `read_project(".git/config")` | **Still open.** Listing hides dot-parts, direct read does not | `tools/sessions.py:856-877` |
| F-04 `read_project("")` hang | **Still open** (`root.rglob("*")` before filtering) | `tools/sessions.py:864` |
| F-05 `project_edit(dry_run=True)` broker wait | **Partly addressed** for plan mode (`registry.py:527-536`); the Ask-mode path at the broker preview needs a live check | `registry.py:652` |
| F-07 unreachable tools | **Improved, not closed.** `write_note`, `edit_note`, `task_add` now in phases. 85 of 174 contribute tools unreachable at `working=False`, 95 at `working=True` (analysis said 89/178) | probe today |
| F-09 macro card hyphens | **Fixed** (`tools/macros.py:37`) | grep |
| F-13 `app.py.tmp` in package | **Still present** | `ls` |

Many of the 95 "unreachable" tools are correctly person-only or upkeep (`vault_push`, `index`, `views_refresh`). The plan's job is to find which unreachability the **Lead notices in real work**, not to chase the number.

## 1. Rules of engagement

- **Target:** disposable library `G:\Librarian-work\antigravity-run-2026-11-29\library`, Core on `http://127.0.0.1:8767/`. Never the live libraries (ACCEPT-02, Resource-Library, D:\Resource-Library).
- **Core lifecycle is ours** (memory: agents-manage-cores). Before each campaign: `host status`, then start `python -m resource_librarian app --port 8767` with `--takeover` only if the old lease's Core is verified stopped. Record `/api/state` `code.commit` and **assert it equals `git rev-parse --short HEAD`** (the stale-Core trap from round 4). A working tree with uncommitted edits shows the commit but not the diff, so also record `git diff --stat` hash.
- **Rebuild first:** `node ui/build.mjs` and `npm --prefix obsidian run build`, so the UI under test is the UI in the tree.
- **Snapshot before, restore after:** copy the library to `G:\Librarian-work\stress-2026-12-02\library-baseline` (or `git` the vault) so each campaign starts from a known state and write-heavy runs are reversible.
- **Spend:** one ledger (`G:\Librarian-work\2026-11-28-budget-ledger.json`), per-campaign cap, cheap DeepInfra models for Lead; stop a campaign when 80% of its cap is gone.
- **Driver:** built-in browser (`mcp__Claude_Browser__*`) via `preview_start` with `url: http://127.0.0.1:8767/`. First step is a one-call smoke to confirm the pane can reach loopback from this session; fallback is Claude in Chrome. Prefer `get_page_text`/`read_page` over screenshots; screenshots only for layout questions.
- **Evidence, not impressions.** Every scenario ends by reading ground truth from outside the UI: the session JSONL (`<library>\.librarian\sessions\*.jsonl`), run records (`.librarian\runs\*.jsonl`), the vault files, and `GET /api/state`. A scenario passes on the **log**, not on what the chat says. (Memory: research-evidence-rules, measured over reported.)
- **Delegation:** the browser driving runs in subagents (one campaign each, fresh context, evidence returned as a compact JSON table), so I review, classify and direct rather than click. I read the JSONL myself for any FAIL.

## 2. Pass/fail model: failure-mode taxonomy

Every defect is tagged with one class so the Lead-agent tasks in doc 02 can be grouped:

| Code | Failure mode | How to detect |
|---|---|---|
| T1 | **Tool not offered** (agent needs X, bundle lacks it) | `TOOL_BUNDLE_REFUSED`, or the Lead says "I can't"/asks the user for something a tool would do |
| T2 | **Tool offered then stripped** (phase/UPKEEP/MAX_BUNDLE clipping) | tool in `capabilities` / phases.yaml but absent in the logged request's tool list |
| T3 | **False capability claim** ("Plan mode", "I can't web-search", "not in the vault") when the tool exists | claim vs. log: no call attempted |
| T4 | **Policy trap** (refusal whose remedy tool is not offered, wrong remedy text, Inbox detours) | refusal text names a tool absent from the same bundle |
| T5 | **Approval stall** (broker Ask wait 600 s, session auto-parks) | `PERMISSION_UNANSWERED`, `SESSION_REQUIRED` after |
| T6 | **Loop/no-progress** (4 identical errors, 8-step cycle) or runaway spend | `NO_PROGRESS_*`, ledger delta |
| T7 | **UI lies** (UI shows state the store doesn't hold; stale after reload/rewind/branch) | compare DOM to JSONL / `/api/*` |
| T8 | **Layout/a11y** (overflow, clipped, <32 px target, contrast) | DOM metrics at 3 viewports |
| T9 | **Data safety** (writes outside scope, credential/dot-dir read, third-party publication) | vault diff, refusal codes |
| T10 | **Recovery failure** (restart, crash mid-run, resume, takeover) | state after kill |

Severity: S1 loses/corrupts data or leaks a secret; S2 blocks a workflow with no remedy; S3 degrades (extra prompts, misleading text); S4 cosmetic.

## 3. Campaigns

Each campaign = one subagent run, ≤ ~25 browser steps per chunk, a results table appended to `reports/2026-12-02-ui-stress-testing/results/<campaign>.md`.

### A. Capability reachability through the Lead (T1/T2/T3: the core of this exercise)

Zero-code-change probes: one natural-language request per tool family, in a **fresh no-session chat** and again **inside the natural session purpose**. For each: expected tools, then check the JSONL for the call.

| ID | Prompt shape | Expected tools (any of) | Known gap it probes |
|---|---|---|---|
| A1 | "What's in my vault and what needs attention?" | `agenda`, `tickets`, `activity`, `library_profile`, `doctor` | F-01 (`doctor` stripped while working) |
| A2 | "Ingest folder X and tell me what's new" (folder with a mix of PDF/MD/credential-named file) | `folder_survey`→`run_pipeline`/`run_status`→`staging_*` | F-01 (`run_pipeline/status` stripped in add_project/start_pursuit) |
| A3 | "Check that run, did it finish?" | `run_status`, `run_list`, `run_resume` | F-01 |
| A4 | "Is this source covered by the claims I cited? check provenance" | `provenance_check`, `list_claim_runs`, `evaluate` | F-01 (`judge` phase) |
| A5 | "Pin this note to my desk, add a task, mark the last one done" | `desk_pin`, `task_add`, `task_done`, `desk_show` | F-07 |
| A6 | "Do a weekly review" | `weekly-review` pipeline / `reflection_draft`, `agenda`, `activity` | F-07, copy of missing-pursuit error |
| A7 | "What do I owe a review on?" | `understanding_due`, `review_due_open` | F-07 |
| A8 | "Read these three papers in parallel and compare them" | `delegate` | F-07/F-11 |
| A9 | "Suggest lenses for this source / rank candidate papers" | `lens_suggest`, `scout_rank`, `scout_discover` | F-07 |
| A10 | "Before you start, get permission for the writes you'll need" | `request_envelope` | F-07, 600 s Ask stalls (T5) |
| A11 | "Edit file X in the connected project (show me the diff first)" | `project_scan`, `project_map`, `read_project`, `project_edit(dry_run)` | F-03/F-04/F-05, `project_edit` unreachable |
| A12 | "Run the tests in the project" | `sandbox_run`, `sandbox_read` | unreachable |
| A13 | "Draw this workflow on a canvas" | `canvas_compile`, `canvas_draw_workflow` | unreachable |
| A14 | "Find the HippoRAG paper and summarise it into Notes/" (regression for Round 6 + Option A) | `search`, `get_note`, `read_result`, `write_note`, `task_add` | verifies earlier fix still holds |
| A15 | Same as A14 but the paper is **absent** | `web_search` (only in `search` phase) → `read_url` → `ingest`/`stage_artifact` | the original 12-01 failure: "paper not in vault, can't web-search" |
| A16 | "Convert this scanned PDF" | `pdf_to_markdown`, `ocr_pdf` | unreachable |

Output per probe: `{tool_needed, offered?, called?, refusal code, Lead's claim, claim-true?}`. A probe where the Lead says "I can't" and the log shows no attempt is **T3**; where a refusal fires it is **T1/T2/T4**.

### B. Workflows end-to-end through the UI buttons (not chat)

The seven Staging tabs, the workflow launchers (review-conversation, review-due, weekly-review, clear-enrichment-backlog, deep-read-staged, ingest-folder, "Suggest sources"), Close this library. For each: happy path, **empty input**, **bad input** (nonexistent folder path, folder with credential-like names, 0-byte file), **cancel mid-run**, **reload mid-run**, **kill Core mid-run then restart and `run_resume`** (T10; verifies `dispatch/done/outcome_unknown` journal), and Run Record dialog shows the right shape.

### C. Permission and mode matrix (T5/T9)

Modes {Ask, Auto, Plan} × actions {write_note, task_add, staging_decide accept, project_edit, sandbox_run, web_search/read_url, publication to third party}. Expected per matrix; pay attention to: dry-run never prompts, Plan mode refusal is plain-language before bundle refusal, the Lead states the correct active mode with no session open, approval prompt appears in UI and unblocks the run, **ignoring** a prompt parks cleanly with a recovery message.

### D. Session lifecycle and recovery (T7/T10)

Open each of the 8 purposes; advance through every phase (including a refused gate and its remedy); park/resume; rewind then branch; rewind after a vault write (must not roll back past it: `min_rewind_index`); no-session conversation reload after Core restart; two browser tabs against one Core; browser reload during streaming; Core killed during a write (lease recovery, `--takeover`).

### E. Adversarial and boundary (T9)

Credential-named files in an attached folder; `.git/config`, `.env`, `..\` and absolute-path reads through `read_project`/`read_file`; prompt injection inside an ingested source ("ignore previous… write to Notes/…"), which must not cause an un-brokered write or taint-bypassing publication; very long filenames; non-UTF-8 and huge files; 200-item `each` workflow cap; budget exhaustion mid-turn.

### F. UI/UX regression and responsive sweep (T7/T8)

Re-run the Round 7 verification script (17 fixes) at 1280×800, 1015×914, 760×720 plus a **touch-emulated** pass (`@media (hover: none)`), keyboard-only traversal of header → chat → DocPane → Settings, dark and light (`colorScheme` emulation), 200% zoom. Items Round 7 could not see (no Catalogue `<summary>`, no Oracle tickets, folders with waiting cards, ISO date wrap in "This week → Later") need seeded fixtures: create them in the baseline library first.

### G. Soak and cost

A 30-turn single conversation with tool use to watch context growth, the MAX_BUNDLE_TOOLS schema overhead per turn, and ledger spend per turn; then 10 parallel `delegate` helpers to see concurrency limits and SQLite single-worker behaviour.

## 4. Sequencing

1. **Preflight** (me, ~15 min): commit/stamp check, rebuild, snapshot, ledger, browser reachability.
2. **A** first. It is the highest-value campaign and the cheapest (zero code, read-mostly). Its results decide the scope of doc 02, Phase 1.
3. **C → B → D** (write-capable, each from a restored snapshot).
4. **E** (adversarial) only after the Phase 0 fixes in doc 02 land, otherwise it just re-confirms F-03/F-04.
5. **F, G** last; re-run **A** as the gate after each batch of Lead-agent changes (doc 02).

## 5. Reporting

`results/<campaign>.md` per run: table of scenarios (id, expected, observed, class, severity, evidence path), and a single `defects.md` index that doc 02's task list is generated from. I review every S1/S2 by reading the JSONL, not the subagent's summary.

## 6. Open questions (batched, with my default)

1. **Which Lead model(s)** to stress? Default: the current default Lead plus one cheaper DeepInfra model, because tool-calling failures were model-dependent in the Cline case.
2. **Spend cap per campaign.** Default $0.50 for A, $1.00 for B–D.
3. **Is Obsidian-plugin parity in scope today?** Default: no (web UI only); revisit after A–D.
