# Track G: release polish, from the Antigravity test run (decided 29 November)

**Why:** the release test run (`reports/2026-11-29-release-and-handoff/README.md` §5) passed the core journeys and found five things the Owner has now decided. The bugs it also found are already fixed (`b4e60e1`).

**Repository:** Librarian, on `feat/geo-per-library-service` at `b4e60e1` or later. The rules of `reports/2026-11-28-tracks/README.md` hold, and **do not stop to ask**: decide what is reversible, record it, and put the real questions in one batch at the end, each with a recommended answer.

## Sprint G1: a fast path for plain questions

**Decided:** a plain question gets a read-only answer path.

**Today:** in Ask mode at effort 2, "summarise HippoRAG in 3 bullets, citing the note" opened a seven-phase session (`frame, map, need, search, judge, synthesise, check_out`), stalled at `frame`, asked an internal question (`BRIEF_REQUIRED`), and needed three write approvals (`open_brief` twice, `decide`).

**Build:**
- the chat answers a plain question with the read tools only (`search`, `get_note`, `read_source_section`, `verify_source_pages`), citing notes and their `graph_paper` handles;
- no brief, no phases, no write approval;
- when a question needs a brief (research, a comparison, an apply to a project), the chat says so and opens the session, as today;
- build on the session purposes and phase bundles (`standard/phases.yaml`, `agent_runtime.BUNDLES`), not beside them.

**Done when:** that question gets a cited three-bullet answer in one turn with no approval, a research request still opens its session, and the UI smoke and suite pass.

## Sprint G2: the oracle in Settings

**Decided:** add it.
- an **Oracle** and a **Repair** slot in Settings → Models & services, using the model tile like the other slots;
- each shows its **qualification** and whether it **differs from the Lead's model** (`oracle.independence`), and says plainly that with none assigned, offering claims are held;
- it calls the existing `/api/routes/role`; no new server route unless that is missing something;
- right-click clears it, as the other slots do.

**Done when:** an oracle is assigned and cleared in the UI, a collision with the Lead's model is shown, and a browser smoke covers it.

## Sprint G3: chat polish

**Decided:** both.
- **Continue from next step:** a server-side continue action, so its instruction text never appears as a user message. The transcript shows a short "Continued the session" line.
- **Checkpoints menu:** it lists a permission request and an ask that is blocking the turn (today it says "No decisions are waiting" while both block).
- **Cheap polish, only if quick:**
  - the top bar overflowing at 1015 px;
  - the missing spaces in "Models & services" text (`choices.Service`, `usesEach`);
  - the mid-word wrapping on the Tools & integrations buttons;
  - Staging → Sources showing batch controls at "0 waiting";
  - duplicated chapter labels (`pp. 1-10 · pp. 1-10`) and trailing commas on arXiv URLs in the Document pane;
  - inline answer echoes truncating mid-word.

**Done when:** the smoke asserts the continue text is absent and a blocking ask appears under Checkpoints.

## Sprint G4: authorship is a label, never a gate (revised by the Owner, 29 November)

**Decided:** ingestion and publication are the same for every approved source, whatever its origin. The raw file, a PDF or anything else, is always gold data; everything else is inference and decomposition into the searchable tables of the Librarian and Geo-Grapher. Withholding a source from them because its origin is unclassified would make the search surfaces redundant.

**Done (29 November):** a file with no folder decision, root or note is labelled `third_party`, the standard default, and published like any other. Nothing is held for authorship.

**Left to build:**
- a person-only action to **change the label** (for example claim a file as the Owner's own), which moves the note's `authorship`, the conversion's `source_authorship`, and republishes into the matching `-papers-<label>` graph with the `graph_paper` link updated, with no duplicate left behind;
- the label change is recorded in the item's history, and originals are never edited;
- audit what else reads authorship (`access.py`, `unverified_sources`, `catalogue_navigation`) so a change moves nothing but the label.

**Done when:** claiming moves the label, the graph and the link; an agent cannot claim; both suites pass.

## For the Owner afterwards

Antigravity re-runs the release brief against these fixes (and G1 to G4 once they land), then the switch-over runbook goes one library at a time.
