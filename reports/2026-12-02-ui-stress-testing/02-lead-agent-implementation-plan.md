# Implementation plan: Librarian Lead agents do the work, Claude reviews and directs

Date: 2026-12-02 · Companion to `01-ui-stress-test-plan.md` · Status: **plan for approval, nothing executed**

## 0. The delegation model this plan follows (corrected 2026-12-02, on the Owner's reading)

Delegation exists to take work **off tier 0**: tiers 1 to 3 are far cheaper to run, so tier 0 (Claude, here) acts as a high-level orchestrator and reviewer, and more work gets done per tier-0 token. This is written policy, not a preference:
- `docs/policy/agent-roles-and-authority.md` (normative): tier 0 "may delegate on the owner's behalf"; "a Lead owns completion of that work; routine execution and repair should not require tier 0 to perform each lower-tier step"; each tier directs the one below (Lead 1, Scribe 2, Clerk 3).
- `reports/2026-11-28-tracks/README.md` and `track-d-self-maintenance.md`: the aim is the Librarian working on itself with tier 0 reviewing; in the code loop "tier 0 receives only the result: the diff, the checks and the audit", target "tier 0 spending one review turn"; the repair loop is carried out by tiers 1 to 3 and checked by the Oracle, with the Doctor.
- Used directly (a person in the app), the Lead does much of the work itself **and** orchestrates Scribe/Clerk helpers (`delegate`, the effort setting's tier-1/2 agents) to support it.

Consequences for this plan:
1. **Leads are the default executors** for every card that is bounded and mechanically verifiable. Claude directs, reviews results and runs the gates; Claude does not redo a Lead's work to save a step.
2. **Leads use their own helpers, the Doctor and the Oracle.** A card may tell the Lead to fan out read work to helpers, and a repair-shaped finding goes through the Doctor/Oracle loop rather than through Claude.
3. **The earlier "delegation costs more review effort" worry is withdrawn as a reason to hold work back.** It came from one measured shape (E2' Stage A0: whole-file code drafts for small tasks, written up and checked by tier 0, hitting the 16,384-token output cap). It is not a measurement of Lead-led audited sessions with Doctor/Oracle support, which the 2026-11-28 tracks completed and tested. The sound residue is narrow: use **edit-based** output for code (never whole-file replies), and **record** tier-0 turns per card (requests, minutes) so the saving is *reported*, not assumed (the C3 review makes the same point: report observed model turns separately from scripted phases). The record is a measurement, not a gate on delegating.
4. **Known gaps in the self-maintenance loop** (from `2026-11-28-track-progress-review.md`, relevant to what Leads can be trusted with): D4's real product-code exercise and E's measured research exercise are still pending; only a synthetic code-change pilot is complete. Cards that edit product code are therefore *real D4 exercises* and should be run and reported as such.

## 1. The shape of the work

The goal is two things at once: fix what the analysis found, and prove the Librarian can do real work on itself with the tools it now has. Those pull against each other because **the Lead cannot safely edit this repo until the development surface works**, and that surface is exactly what is broken (`read_project` leaks `.git/config` and hangs on `rglob`, `project_edit` and `sandbox_run` are not in any chat bundle, no Tier-A verifier exists for "tests passed").

So the plan is staged:

| Stage | Who | Purpose |
|---|---|---|
| **S0 Baseline & keystone** | Claude directly (TDD, small diffs) | Fix the few defects in the trust boundary and the dev surface. Leads must not be the ones editing the code that gates them. |
| **S1 Discover** | Leads, via UI (Campaign A of doc 01) | Zero-code probes that find which gaps the Lead hits in real work. Output: `defects.md`, ranked. |
| **S2 Build** | Leads, one `audited` session per task card | Bounded changes on a clean clone; Claude reviews every diff and runs every gate. |
| **S3 Prove** | Leads + browser subagents | Re-run Campaign A as the regression gate; then doc 01's B–G. |

Rule of thumb for who owns a task: **trust boundary, enforcement mode, bundle composition and anything that moves where files land → Claude + Owner. Bounded, mechanically verifiable, reversible, read-heavy → Leads.**

## 2. S0: Baseline and keystone (Claude, before any Lead edits)

Why first: Lead diffs need to be attributable, and the Lead's own tool offering must be correct before its results mean anything.

**S0.1 Attribute the working tree.** The tree holds uncommitted Round 4–7 work (≈40 files) plus the analysis reports. Group into logical commits by explicit path (memory: parallel-agent, never `git add -A`): tool-availability fixes, Round 5/6 tests and bundles, UI Rounds 5–7 (+ rebuilt `obsidian/dist`, `ui` bundle), analysis reports. Run `scripts/regression_audit.py` and the fast suite before the milestone commit, push after it passes, check hosted CI. *Needs your go-ahead to commit/push (decision D0).*

**S0.2 Keystone fixes (each: failing test first, fix, full related suite).**

| # | Fix | Where | Test that must exist |
|---|---|---|---|
| K1 | **F-01.** Stop `UPKEEP_TOOLS` stripping tools that `phases.yaml` (`tail`, bundles) or `FOLDER_INTAKE` explicitly offer. Preferred: `narrowed()` skips the filter for any name in the declared offer set; keep `UPKEEP_TOOLS` for the no-bundle path. | `loop.py:158-167,303`, `agent_runtime.py:569` | Invariant test: for every purpose × phase, `bundle_selection(..., working=True)` ⊇ `phase.tools + TAIL + FOLDER_INTAKE-when-applicable` (after registry/tier filtering). Existing test only used `working=False`. |
| K2 | **F-03.** `read_project` refuses dot-segment paths (`.git`, `.env`, `.venv`…) like the listing and `tools/browse.py` already do. | `tools/sessions.py:869-872` | `read_project(".git/config")` → refusal; `.env` still refused. |
| K3 | **F-04.** Replace `root.rglob("*")` with an `os.walk` that prunes `.git .venv node_modules __pycache__ dist build librarian-app` in place; same in `projects.py:300`. | `tools/sessions.py:864`, `projects.py` | `read_project("")` on this repo returns < 1 s (timeout-guarded test on a synthetic tree with a 20 k-file `node_modules`). |
| K4 | **F-05.** Live-verify the Ask-mode path: `project_edit(dry_run=True)` must not enter the broker wait. Fix at the broker-preview branch if it does. | `registry.py:~640-660`, `broker.py:86` | Ask-mode test: dry-run returns a diff with no approval request and the session stays open. |
| K5 | Delete `src/resource_librarian/app.py.tmp` (309 KB, inside the package); confirm nothing imports or packages it. | `src/resource_librarian/` | Packaging/manifest test has no `.tmp` under `src/`. |
| K6 | Expose the read side of the dev surface to `apply`/`find`: `project_scan`, `project_map`, `read_project`. **Write side (`project_edit`, `sandbox_run/read`) is decision D1.** | `phases.yaml` | `test_phase_bundles` extended; G5 cap test still passes (schema budget). |

Gate for S0: `pytest` fast suite, `tsc`, `audit_tool_access.py`, `regression_audit.py` all green; Core restarted on the new commit and `/api/state code.commit == HEAD`.

## 3. S1: Discover (Leads through the UI)

Run Campaign A (doc 01 §3.A) against the post-S0 Core. Deliverable: `reports/2026-12-02-ui-stress-testing/defects.md`, one row per defect with class (T1–T10), severity (S1–S4), evidence path. This is the **only source of S2 task cards beyond the pre-listed ones below**, so the work stays tied to what Leads actually trip over, not to a tool-count percentage.

Also in S1, a Lead **triages the unreachable-tool list itself** (task card L3). It is a librarian-shaped job (read a registry, classify, cite), and checking its answer against my own probe is a good measure of the Lead's reliability.

## 4. S2: Task cards for Leads

### 4.1 Mechanics (applies to every card)

- **Workspace:** a clean clone at `G:\Librarian-work\lead-dev\repo` (memory: scratch on G:; D: is nearly full). The Lead's project root is that clone, not `D:\Librarian_V2`. Claude applies approved patches to the real tree with explicit paths.
- **Session:** `audited` purpose (`manage → preflight → execute → audit → reduce`). Requirements are set by Claude (`set_requirement` is curate-only), so the Lead cannot grade itself. Until `dev.tests_passed` exists as a Tier-A verifier (card L9), **Claude runs the tests and attests**; the Lead's "tests pass" is never accepted (the Cline failure: "3112 tests passed" at 12%).
- **Writes:** staged as diffs (`project_edit` dry-run, then applied only after Claude's review in the UI approval prompt). No commits, no pushes, no branch changes by Leads.
- **Ownership:** two Leads never hold the same file. Each card lists its files; forbidden files are listed too.
- **Brief template** (kept short, per memory: cut tier-0 turns): *Goal · Files you may change · Files you must not touch · Acceptance (named tests / commands) · Evidence to return (paths, command output) · Budget cap · Stop conditions (3 identical errors, cap hit, anything touching `registry.py`/`broker.py`/`loop.py`).*
- **Review:** I read the diff and the session JSONL; run the named tests myself in the clean clone; run `regression_audit.py` before any milestone commit.
- **Concurrency cap:** 2 Leads at once (SQLite single worker, ledger, my review bandwidth).

### 4.2 Cards

| ID | Task | Class | Files (allowed) | Acceptance | Wave |
|---|---|---|---|---|---|
| **L1** | Fix stale docs: `docs/access-model.md:134` "12-tool cap"; `docs/access-conformance-sweep.md` census to today's 213-tool registry; document `UPKEEP_TOOLS` vs `tail` precedence after K1. | docs | `docs/access-model.md`, `docs/access-conformance-sweep.md` | Every number in the docs reproduced by a command shown in the session log; `audit_tool_access.py` clean. | 1 |
| **L2** | Sync `plugin/` with `phases.yaml`: document all 8 purposes in `plugin/skills/research-session/SKILL.md`, `README.md`, `commands/`. | docs | `plugin/**` | Purposes list diff-checked against `phases.PURPOSES` by a script in the card; no purpose missing. | 1 |
| **L3** | **Unreachable-tool triage.** For each tool unreachable at `working=False`/`True`, classify: person-only / upkeep / should-be-offered (name the phase) / macro or pipeline candidate / CLI-UI-only, with the evidence line. Writes a Note, no code. | research | `Notes/` in the disposable library | I spot-check ≥ 20 rows against code; ≥ 90 % agree. Output feeds K6/D1 and wave-2 bundle changes. | 1 |
| **L4** | F-15: make the 2000-file watcher CPU test load-insensitive (process CPU time, not wall-share) or mark it `slow`. | test | `tests/test_adoption.py` | Passes 5× in a row under `pytest -n` load; unchanged assertion intent. | 1 |
| **L5** | F-10: `content_roots.plan_adopt` warns/stops when the folder is a git code repository, unless explicit override. | code (small) | `content_roots.py`, `tests/test_adoption.py` (new test only) | Adopting `D:\Librarian_V2` plans a refusal naming the override; vault folders still adopt. | 2 |
| **L6** | Repo hygiene *proposal*: list root clutter (`week-03-concepts/`, `week-03-.51a2c990/`, `test-prog/`, `tmp/`, `.canvas.*.bak`, `uv.lock`) with tracked/untracked state, size, last modified, and whether anything references it. **Proposal only; deletion is mine/yours.** | research | none | Table with `git ls-files`/`rg` evidence per path. | 2 |
| **L7** | Seed the fixtures Round 7 could not see (Catalogue `<summary>`, a folder with waiting cards, an Oracle ticket, long filename source) in the **disposable** library; document how, so Campaign F is repeatable. | fixture | disposable library only | Campaign F items previously "not observable" become observable. | 2 |
| **L8** | UI residuals from Campaigns B/F (e.g., the ISO-date wrap in "This week → Later"): one card per defect, TypeScript/CSS only. | UI | `ui/src/**` | `tsc`, both builds, the relevant `ui/*-smoke.mjs`, and a browser check at 3 viewports. | 2–3 |
| **L9** | Tier-A verifiers `dev.tests_passed` and `dev.typecheck_clean` in `research_grains.py` backed by `sandbox_run` receipts, so the **system itself** refuses an unverified "tests pass". | code (trust-adjacent) | `research_grains.py`, tests | Verifier rejects a receipt whose exit code ≠ 0 or whose test count differs from the pinned command. **Claude co-authors; Lead drafts, I own the review.** | 3, after D1 |
| **L10** | Dogfood the long-horizon loop: a `start_pursuit` "Stress-test round 2026-12-02" project; tasks and desk pins created by the Lead from `defects.md`; a `weekly-review` at the end. | workflow | library notes | `weekly-review` completes without the missing-pursuit error; the reflection cites real log entries. | 3 |

**Claude-only (not delegated):** K1–K6, `delegate.py HELPER_TOOLS` additions (F-11: widens what helpers can read, a trust change), F-06 sidecar default, bundle composition for write-capable tools, `report → refuse` switchover (Owner), `app.py`/`tools/sessions.py` decomposition (deferred: a large refactor with no failing test motivating it today; revisit after S3).

## 5. S3: Gates and cadence

1. After **each** merged card: the named tests, then Campaign A probes touching that area (≈10 min, zero-code), then `git diff --stat` sanity (no files outside the card's list).
2. After **each wave**: fast suite, `tsc`, both builds, `audit_tool_access.py`, `regression_audit.py`, Core restart + stamp check, Campaign A full, plus the matching slice of B–D.
3. **Stop-the-line rules:** a Lead touching a forbidden file, a diff the Lead cannot explain, ledger > cap, or any S1 defect → freeze Leads, I investigate.
4. Commit per wave (explicit paths), push after the suite passes, check hosted CI (memory: push at checkpoints).

## 6. Decisions I need from you (batched, with my recommended answers)

| ID | Question | Recommendation |
|---|---|---|
| **D0** | OK to commit the Rounds 4–7 working tree in logical commits on this branch and push, so Lead diffs are attributable? | Yes, grouped as listed in S0.1. |
| **D1** | Where does write-capable dev tooling live? (a) add `project_edit`/`sandbox_*` to `apply`/`find`; (b) a new `develop` purpose with its own phases (the analysis's suggestion); (c) keep them out and have Leads hand patches in notes. | **(b) in the long run, (c) for this round.** A new purpose is design work (memory: hardening, not addition; designs live in plan-forward), so this round the Lead stages diffs through the UI and I apply them. Decide (b) after S1 shows demand. |
| **D2** | F-06: project sidecars default to `.librarian/project-sidecars/` instead of `<repo>/librarian-app/`? | Yes. Reading a repo must not write into it; Geo-Grapher opt-in stays an explicit switch. |
| **D3** | Lead model(s) and spend per wave. | Current default Lead + one cheaper DeepInfra model for the same cards, to measure model dependence; $1 cap per card, $5 per wave. |
| **D4** | May Leads edit a clean clone on G: this round (patches reviewed and applied by me), or research/docs cards only until `dev.tests_passed` exists? | Clone edits for docs/test/small-code cards (L1, L2, L4, L5); research-only for the rest. |
| **D5** | Defer decomposing `app.py`? | Yes. |

## 7. Risks and how the plan handles them

- **The Lead's results look good but are wrong** (summary says done, log says otherwise): acceptance is always a command I run, never the Lead's statement; I read JSONL for every card.
- **Stale or wrong Core** (round-4's recurring failure; also the live MCP `librarian` server still points at ACCEPT-02 on old Core `bdfd834`): stamp check before every campaign; I do **not** use the `mcp__librarian__*` tools for this work.
- **Budget regression from larger bundles** (F-02 recurring): G5 cap test is in every wave's gate; K1 must not grow the offered set beyond `MAX_BUNDLE_TOOLS`.
- **Review bandwidth:** two concurrent Leads, small cards, diff-size limit (~200 changed lines per card).
- **Approval prompts stall runs** (T5): campaign C measures it; until then I answer prompts from the browser pane while Leads work.

## 8. Order of the first day

1. D0–D5 answered (one batch).
2. S0.1 commits; S0.2 K1–K5 with tests; Core restart, stamp check.
3. Preflight + Campaign A (doc 01), cap $0.50.
4. Read `defects.md` with you; freeze wave-1 cards (L1–L4 + L3's output).
5. Launch two Leads on L3 and L1; review; then L2, L4.
