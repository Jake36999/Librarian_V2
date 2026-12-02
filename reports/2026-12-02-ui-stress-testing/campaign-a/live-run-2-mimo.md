# Campaign A, run 2: driven live by tier 0 in the browser, Lead = MiMo-V2.6-Flash

Core `1d19b43` on `127.0.0.1:8767`, disposable library `G:\Librarian-work\antigravity-run-2026-11-29\library`,
built-in browser, Ask mode. Everything below was clicked and read on screen; JavaScript was used only to read
state (counts, computed styles), never to drive the app, except one link click noted below.

## Lead model choice (registry first, picker second)

- The registry (`docs/model-adapter-cohort-2026-10-23.md`) lists `MiMo-V2.6-Flash` and `DeepSeek-V4.1-Flash` as the
  two **reviewed** Leads. GLM-5.3 is the registered Doctor and Oracle, GLM-5.3-Flash is draft only.
- The model-card registry (`D:\Resource-Library\10-Models`) prices GLM-5.3 at $0.90 in / $4.00 out per 1M; the
  picker showed $0.45 / $2. **The picker's price was not the card's.**
- The picker labelled MiMo-V2.6-Flash `lead: hard incompatible` ("hard compatibility fingerprint changed; run L0 then
  requalify") although the registry holds it as reviewed. Choosing it ran L0 (pass) and queued L1-L3; the label became
  `lead: experimental / expired or missing`. The state is a real product finding: a reviewed Lead goes "hard
  incompatible" whenever the adapter fingerprint changes, and choosing it silently starts requalification.

## Probes

| # | Probe | Result |
|---|---|---|
| 1 | agenda + staging counts | PASS. Both tools called; counts match `tickets.json` (7 open tickets). |
| 2 | read `toyapp/sample_projects.py` of toy-project, summarise, end with a `project:` link | PASS. `read_project` called, chat line reads "read toyapp/sample_projects.py" (not "wrote"); summary accurate; the link rendered. |
| 3 | open the link in the pane | PASS. Code viewer: Python badge, 395 lines, 19.4 KB, revision `7242031e`, lines 100-130 selected, syntax colour correct (zoomed). |
| 4 | "Ask about these lines" | PASS. Chip `sample_projects.py L100-130` and a cited quoted excerpt in the composer. Found: at a narrow width the open pane covers the composer, so the chip was out of view. **Fixed** (the pane steps back to the chat when it covers the composer). |
| 5 | question about the quoted lines | PASS. The Lead cited lines 109-110 and 123-127 and explained exactly why edits are blocked. |
| 6 | `task_add` with a due date, Ask mode | PASS. One permission card naming note, text and due date (no stall); allowed once; a second card for `log_use`; the note on disk has `- [ ] Re-check PPR scaling numbers 📅 2026-12-20`. |
| 7 | Settings -> Project access -> Allow edits on toy-project | **DEFECT, fixed.** The box was offered, then refused with FOLDER_READ_ONLY and an HTTP 500 in the console. |

## Why project edits are blocked (answer to "the settings already have two layers")

The two layers exist (Enable project access, then Allow edits per folder). A third rule sits underneath them:
`projects.add_root` stamps `access: read_only` when the project sidecar is relocated, which is whenever folder
review (Geo-Grapher) is configured for the library (`projects.py` `sidecar()`). This library has it on, so every
folder added here is an attached source, read-only, and the Allow-edits box could never succeed. Nothing in the UI
said so until the click, and the refusal came back as a server error.

Changes made: the box is disabled with the reason beside it; the route answers 403 with the rule and what to do;
the refusal text says folder review is the cause. Policy (whether a code project should be editable while folder
review is on) is unchanged and is the Owner's call.

## Not run this time

Plan and Auto modes, `desk_pin`, `task_done`, canvas, `delegate`, `request_envelope`, `sandbox_run` (still in no tool
bundle, see run 1), the ingest pipeline (Geo-Grapher cannot start here), web search (paid).

Spend: calls and cost for the day are in `.librarian/runtime/usage-20261202.jsonl` (about $0.07 at the point of
writing; the cap is $5).
