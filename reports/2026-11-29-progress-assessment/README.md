# Progress assessment, and the brief for the Web UI test run (29 November 2026)

**State:** the Librarian's `feat/geo-per-library-service` is at `d3d57f0` and Geo-Grapher's `feat/per-library-service` is at `96a3fd8`. Both are landed, and both are green on hosted CI. Public `master` waits for the product review.

## 1. Are the development tracks complete?

| Track | Status | Evidence |
|---|---|---|
| A, the UI smoke | Done | 56/56, three runs. The inspector refresh race is fixed |
| B1, G4 integration | Done | One group per accept; `target_groups` sent |
| B2, G5's one active paper database | Done in Geo-Grapher | Geo suite 1,009. **Not yet in the live runtime** (section 3) |
| B3, the library papers graph (W-PUB-02) | Done | Installed-wheel seam verified; the receipt survives acceptance |
| C, the commission and the consolidated question | Done | The C3 commissioned ingestion completed in 2 harness turns ($0.155). **Tier-0 model turns and tokens are not measured**: the harness was scripted |
| D, self-maintenance | D1–D4 done | The repair loop (R5), and a real D4 code loop accepted by the controller. **D5, the repertoire (UC8.2), was not built** |
| E, research fitted to a brief | Done, except comparison | Five briefs measured with a live independent Oracle. Federated comparison waits for G6 |
| F, source trust (the Owner's addition) | Done, and reconciled | Provenance is separate from judgment; the injection review is restored for non-ingestion writes |

## 2. Does the system follow the planned runtime patterns?

Yes, in structure. What is in place:
- **Declared contracts:** actions (`actions.yaml`), stages (`stages.yaml`) and manifests with digests.
- **One service per surface:** folder review is the same set of tools for the Web UI, agents and MCP.
- **A folder's ingestion as one pipeline:** survey, draft, policy, queue, scoped capture, the batch, and a reconciled ledger.
- **Tickets with owners and review dates,** and one agenda.
- **Authority granted once:** the envelope and the commission, with reserved decisions held, not prompted.
- **Review kept apart from the work:** the oracle slot and receipts tied to content.
- **Stored links,** from Geo-Grapher's v1.2 receipts.
- **The Librarian maintaining itself:** a repair loop and a code loop through the DELEG-06 controller.
- **Every change audited before and after** (`scripts/regression_audit.py`).

The caveat: several of the new checks run in **report mode**. They record, and refuse nothing. These are the stage tool guard, the acceptance entry check, the provenance comparison, and the generic composition check outside ingestion. That was deliberate (nothing is removed until a clean run), and the switch to refuse is the Owner's.

## 3. Is everything expected to still be working?

**Expected to work:**
- the full suite (3,081 passed) and hosted CI on both repositories;
- the UI smoke, 56/56;
- regression audits clean at every landing;
- the M5 acceptance and draft runs on real data, with no live library written to during the tracks.

**Not yet proven, or needing setup before the test run:**
1. **The live Geo-Grapher runtime is old** (`G:\Libraries\_geo-runtime`, wheel of 19 November). It has none of v1.2 receipts, G4, G5 or B3. The landed Librarian expects them: stored links, `target_groups`, the library papers graph. On the old wheel, expect `unlinked_paper` tickets, and possibly a refused application when `target_groups` is sent. The test run must use a runtime built from `96a3fd8`. Updating the live runtime is the Owner's decision; G5 changes how paper databases are stored.
2. **The Obsidian plugin bundle is stale.** `obsidian/dist` was last built at `b49b6cf` (26 November), before Track A changed `ui/src`. Rebuild it (`npm run build` in `obsidian/`) before testing the plugin.
3. **No live library has an oracle assigned.** By decision D6, offering claims are held until one is. Ingestion is not affected.
4. **Live libraries have not run the new code.** The supervised Resource-Library run exercised survey, tickets and the ledger only, and skipped capture and publication.

## 4. What is left, most critical first

**Critical, before relying on it:**
1. A Geo-Grapher runtime from `96a3fd8` for any library that runs the new code. This is the test run's first step, and the live update is the Owner's.
2. Rebuild `obsidian/dist`.
3. The Web UI test run itself (section 5).

**Important:**
4. Assign an oracle in the libraries that draft offerings. Otherwise claims are held, by D6.
5. Switch the report-mode checks to refuse, after a clean ACCEPT-02 run: the stage tool guard, the acceptance entry check (spec audit D4), and the generic composition check.
6. Measure C3's tier-0 model turns and tokens with a real tier-0 model. This is M5's done-when, and the Owner's goal.
7. The Resource-Library live run of fresh capture through publication. Keep or clear the leftover cards and tickets.
8. G5's retention numbers, now that the storage growth is fixed. Old generations stay until the Owner decides.

**Later:**
9. D5, the repertoire: validated processes pinned by digest (UC8.2).
10. M4's remaining items: verdicts as rebuttable claims with rechecks, and scope judgments for the envelope.
11. G6: an agent interface sized to the question, and bridge review. Then E's federated comparison.
12. M1b's remaining CI pathway checks: every MCP tool in a bundle or stage, and a recipe bump when a stage's code changes.
13. The Owner's open decisions:
    - D1, the Web UI's Broker bypass;
    - D5, the attester on the 96 notes of 20 November;
    - W-EXT-03;
    - the folder-description production target;
    - public `master` at the product review.
14. UC10–UC16 refits, then UC5–UC7.

## 5. Brief for the Web UI test run (Antigravity)

**Goal:** confirm the landed system works end to end through the Web UI and the Obsidian plugin, on real data, with nothing live changed.

**Setup:**
- Build the Librarian at `d3d57f0`, and a Geo-Grapher wheel from `96a3fd8` into a **separate** runtime under `G:\Librarian-work`, as `geo-runtime-m5` was.
- Use a **new** test library under `G:\Librarian-work`, never a live one.
- Rebuild `obsidian/dist`.
- DeepInfra spend up to about $0.50, with the Owner's approval. Keys loaded in-process only.

**Run, through the Web UI as the person:**
1. Connect `E:\DataManagement\03-Retrieval-Routing-and-Graph-Query-Systems`, survey it, draft the cards, and decide them.
2. Ingest with the batch started from the pipeline. Watch the ledger, the agenda and the tickets.
3. Accept the sources, and open their notes: the readable titles, the paper fields of the arXiv papers, and the `graph_paper` links.
4. Drop an unreviewed PDF into Inbox and confirm it publishes to the library papers graph (B3).
5. Draft a research offering with an oracle assigned, then with none, and confirm its claims are held.
6. Cancel and resume a batch.
7. Repeat steps 1 and 3 from the Obsidian plugin.

**Report:** what passed, what failed with screenshots and the Core's log, and anything confusing to a person. Change no code; open findings as a list for review.
