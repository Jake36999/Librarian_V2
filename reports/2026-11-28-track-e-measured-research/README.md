# Track E live-provider research measurement

Run `e-measure-4f548a24de` completed on 28 November 2026 in a fresh isolated scratch library. The runner is `scripts/run_e_measured_research.py`; set a new `E_MEASURE_ROOT` before each run. It refuses an existing directory and reserves at most $1 in the shared $15 track pool before any provider call. Keys are loaded in-process and not recorded. No existing library, shared intake queue, project source file or live corpus was read or changed.

This is a **live-model workflow measurement over an authored synthetic fixed corpus**. It is not a study of real-world papers, evidence of research accuracy on the development corpus, or a measurement of Tier-0 model turns. Deterministic Python performs Registry navigation and candidate selection. Qwen generates the five separate research syntheses and claims; the independent assigned Gemma Oracle supplies actual remote claim verdicts through the production `draft_offering` review path. Screening also uses real Gemma responses. The runner imports existing fixture constructors to prepare already-read synthetic PDF records; it does not measure ingestion, OCR, reading, or Geo-Grapher publication. Synthetic `cite_as` handles in the fixtures do not establish graph publication; quote verification uses the saved conversion/page locator.

## Result

- Five questions: latency, memory, recovery, concurrency, indexing.
- Five separate corpus-scoped briefs, five distinct model-written syntheses, and five staged offerings, reproduced as `B1.md` through `B5.md` here.
- All five claims received the Oracle verdict `holds` (the passage supports the claim): each report has `review.holds=1`, `unchecked=0`, `queued=0`, and `challenged_kept=0`. Here `holds` is a supporting verdict, not a review hold. No claim was challenged or left unchecked. All five offerings remain `status: draft` in staging; none was accepted or promoted. Unknowns are explicitly retained rather than guessed. Every claim retains `unaccepted/read`, paper/third-party classification, original staged ID and conversion/page source locator in frontmatter and body. The sources remain unaccepted; no acceptance decision was fabricated.
- No budget extensions (`extended = {}`); the final research envelope used 37 of 336 calls. This is observed Core budget use, separate from provider calls.
- 15 provider calls: 5 Qwen writer calls, 5 Gemma screenings and 5 Gemma claim reviews. No Scripted endpoint or fallback verdict was used.
- Provider usage: **5,129 prompt tokens + 1,090 completion tokens**. DeepInfra's response-reported `estimated_cost` totals **$0.00085697**; this is a metered provider estimate, not an invoice. Reservation settled as completed at that value.
- Elapsed time: **60.422 seconds**. The runner records 41 explicit Registry calls; five setup/navigation calls made by the helper are additional and are visible in the session log. These are deterministic calls, not 46 model turns.
- Scope limitations stated by the generated syntheses include unmeasured tail latency/throughput, power-failure recovery, multiple writers, and incremental indexing. No unsupported extensions of those experimental claims were staged.

`summary.json` preserves actual model IDs, provider token/cost usage, request hashes, generated text, per-brief offerings/classification and source PDF hashes. Full Registry result trace remains in `G:/Librarian-work/tmp/track-e-live-measurement/summary.json`. The offering excerpts and synthetic passages are safe to share as authored test data.

## What this closes

The previous implementation had only Scripted-model test evidence. This run adds actual paid research writing and independent Oracle review through the production Core research interface, on five scoped questions without budget extension. It does not close G6, validate real code-entity placements, measure external Tier-0 token reduction, or prove quality on large real corpora. Those separate expectations remain explicit.

Focused post-measurement verification: `python -m pytest tests/test_track_e_m7.py -q` with branch `PYTHONPATH` and isolated G: temp root: **11 passed in 8.69s**. No production implementation changed during this measurement.

Full precommit suite (branch source via PYTHONPATH, isolated TMP/TEMP/basetemp, explicit tests/test_*.py): **2,968 passed, 2 skipped, 5 deselected in 997.58s**. Captured output: `G:/Librarian-work/tmp/e-measure-full.log`. Regression inventory versus prior verified E head: **0 differences, 0 tools added** (203 tools, 172 modules, 98 routes, 92 rules). No production source or existing tests changed.
