# Work board — 4 December 2026

Added **Work** to the Kind selector under Staging, as requested. The board has five
columns and simple ticket tiles. Empty columns remain visible. Status, actual delivery
and requested target stay distinct; blockers have short labels on tiles and full
detail when opened. Existing preparation, pinned approval, cancellation, resume and
artifact-reading controls are reused.

Extracted the existing document-pane board into `ui/src/work.ts`, shared by both
locations. This keeps the service contract and decision logic in one place. Selecting
the Staging Work pane closes the document pane to make room; it can be reopened.
No drag-to-execute behavior, new scheduler, board database or model configuration
was introduced. Source review keeps its existing controls when switching back.

Verification:

- `npm --prefix ui run build`: TypeScript check and packaged bundle build passed.
- `npm --prefix ui run smoke:work`: passed against an isolated demo Core, exercising
  the Staging selector, empty columns, returning to Sources, persistence, ticket
  details, cancellation, missing-role blockers, failed reads/retry and phone width.
- `python -m pytest tests/test_mcp_work.py tests/test_work_service.py -q`: 62 passed.
- Live read-only browser check: `studiolive` at `http://127.0.0.1:64049/`, desktop
  and the user's 542px width. Verified five columns, no horizontal overflow and no
  page errors. No live tickets or provider requests were created for this check.
- General `npm --prefix ui run smoke`: passed its earlier checks and then timed out
  looking for the Lovelace staging item at `ui/smoke.mjs:678`. This matches the
  general-smoke failure recorded in the preceding handover; the broad run is not
  reported as green.

The smoke runner's conservative 6 GB headroom guard initially stopped the run with
4.9 GB free. The single-browser checks were then run serially using its documented
`LIBRARIAN_SKIP_HEADROOM=1` override and completed successfully.

Screenshots are retained outside the checkout:
`G:/Librarian-work/work-board-{desktop,phone}-20261204.png` (seeded test board) and
`G:/Librarian-work/studiolive-work-board{-narrow,}-20261204.png` (live empty board).

After the user ended their old UI session, started the feature Core for the same
`studiolive` vault on its existing port. The library's settings, model choices and
stored sessions were retained. Other running libraries were not restarted. Reload
the browser to acquire the new page token and select **Staging → Work**.

Worker/controller changes made concurrently in this shared branch are outside this
UI change. The UI commit stages only its own source, generated assets, smoke test
and documentation. The earlier service CI verdict does not cover this new UI commit.
