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

## Sprint G4: authorship of Inbox files

**Decided (the Owner):** a file in Inbox with no folder decision counts as **third-party by default**, **unless the person claims ownership**, and then it is **promoted from third-party to the Owner's own content**.

**Build:**
- **The default:** where `access._native_authorship` finds no decision, root or note for a file under `Inbox/`, it resolves `third_party`. The verified-identifier basis added on 29 November (`paper_graph.export_document`) stays, as the stronger evidence.
- **Claiming ownership:** a person-only action on a staged or accepted source (a button in Staging and a tool, `curate` tier, refused for an agent as `PERSON_CONFIRMS`). It records who claimed it and when, and changes the source's authorship to `owner_created`.
- **Promotion follows the label:**
  - the note's `authorship` and the conversion's `source_authorship` are updated;
  - a paper already published to the library's `-papers-third_party` graph is republished into `-papers-owner_created` through Geo-Grapher's library-papers path, and the old entry is not left behind as a duplicate;
  - the `graph_paper` link is updated to the new `cite_as`.
- **Nothing is lost:** the previous label stays in the item's history, and the originals are never edited.
- Audit what else reads authorship (`access.py`, `taint`/`unverified_sources`, `catalogue_navigation`) so the change moves nothing but the label.

**Done when:** an Inbox PDF with no identifier publishes as third-party; claiming it moves the label, the graph and the link; an agent cannot claim; both suites pass.

## For the Owner afterwards

Antigravity re-runs the release brief against these fixes (and G1 to G4 once they land), then the switch-over runbook goes one library at a time.
