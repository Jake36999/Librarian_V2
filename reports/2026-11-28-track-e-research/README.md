# Track E — Research Fitted to a Brief

**Status:** E1, E2 and E3 are complete in the isolated `feat/track-e-research` checkout. Focused and full-suite verification passed, and the regression audit found no removed interfaces or documentation. The two reported registry constants changed intentionally as described below. The branch remains local; no push or merge was made.

## E3 implementation

- **One synthesis per brief.** `Session.syntheses` stores synthesis events by brief ID while retaining the old `Session.synthesis` projection for resumed legacy sessions. `record_synthesis(brief=...)` selects only that brief's kept candidates. In a multi-brief session the brief is required. The synthesise exit gate asks for each open brief's synthesis and offering independently. `draft_offering(brief=...)` composes from that brief's synthesis and enforces only that brief's corpus.
- **Verified code placements.** A claim may cite the exact `<library-code-graph>/entity:<entity-id>` returned by Geo-Grapher. The Core checks the active graph label, exact entity ID, original source chunks, quote, repository path, revision and line range through `get_entity_content`. It does not run repository code. Missing graph access, mismatched entities, missing source chunks, mixed source locations or absent quotes become an explicit code-placement gap and `partial_or_unmet` ticket. If another claim is verifiable, the offering carries the gap in frontmatter and a `Gaps` section; if no claims remain, no unsupported offering is staged.
- **Bounded claim redrafts.** A stable `claim_id` is preferred; otherwise the brief, source and input position identify the claim across attempts. Oracle challenges allow two redrafts. If the Oracle still challenges the claim after both redrafts, the Core drops that claim, records the reason as a brief gap, and opens a `partial_or_unmet` ticket. Other supported claims may still be staged with that gap visible. D6 remains always-on and requires the independent Oracle; there is no Clerk fallback, and an incomplete review remains held.
- **G6 comparison gate.** A brief can request project comparison with `compare_projects=true`. Until the question-sized federated comparison over accepted bridges is available from Geo-Grapher G6, synthesis records the limitation as a gap and ticket. No cross-library search is guessed or substituted.

## E2 issues closed during verification

The focused E2 suite exposed two implementation defects and three stale test assumptions; all are now resolved:

- The `corpus` argument accepted mappings in its annotation but the Registry reduced multi-type unions to text, converting a scope object into its string representation. Union schemas now preserve object, array and string values; a read-but-unaccepted paper is discoverable only when its real source path or handle is inside the selected brief's corpus. Draft citations are checked against that same brief before evidence verification.
- A corpus test's brief was already fully covered, so the normal phase transition correctly skipped Search and entered Judge. The test now uses a deliberately thin brief when it intends to exercise `research_round`.
- Navigation calls do not consume model-call budget. The five-question test now checks that returning to a phase does not halve its budget and records a separate synthesis for each remaining brief.
- The report-mode budget test now exercises the real recorder at the envelope threshold, then verifies that `refuse` mode blocks an over-envelope call. It no longer tries to exhaust a six-phase manifest by repeating calls in a single phase.
- The card-only quote fixture now uses the supported `pdf_text` evidence kind, which represents the same extracted source passage.

The E2 test module was added during this track and is not present at base commit `c22781f`, so those five original failures could not be run verbatim against that base. The two code defects were isolated in current-branch behavior and corrected; the three test adjustments reflect the existing phase, budget and evidence-kind contracts.

## Verification

Focused E3 command: `python -m pytest tests/test_track_e_m7.py -q --tb=short --basetemp G:/Librarian-work/tmp/e3-final-focused`

Result: **11 passed in 8.91s** on the final focused rerun. This covers corpus-only search/citations, multi-brief budget and synthesis, report/refuse envelope behavior, unaccepted-read papers, card-only quote rejection, B3 citation seam, D6 Oracle/rebuttal behavior, per-brief synthesis, exact code-entity/source/revision verification and gap fallback, bounded redrafts, and the G6 gap/ticket.

The affected-module regression run passed **156 passed, 1 deselected in 80.73s**. It covered Oracle/review behavior, access declarations, CLI union arguments, Core/MCP and revision flows, research-loop behavior, phase bundles, and the Track E tests.

The full clean-clone suite was run with isolated `TMP`, `TEMP`, and pytest `--basetemp` under `G:\Librarian-work\tmp`, with full output captured at `G:\Librarian-work\tmp\track-e-full-final-2026-11-28.log`:

```text
2968 passed, 2 skipped, 5 deselected in 892.37s (0:14:52)
```

The skips were `test_model_recommendation_rank.py` (node and UI esbuild unavailable) and `test_scout.py` (the recorded Gemini trace is absent from this checkout).

Regression audit against base `c22781f`:

- Inventory: base **203 tools, 172 modules, 98 routes, 86 rules**; head **203 tools, 172 modules, 98 routes, 92 rules**.
- Compare: **2 intentional differences; 0 tools added or removed**. `graph_evidence.GEO_NOTE` now documents exact Geo-Grapher code-entity citation and source-locator verification. `rules._RULES` adds `CODE_GRAPH_UNAVAILABLE`, `CODE_ENTITY_UNVERIFIED`, and `RESEARCH_GAP_ONLY` for explicit code-placement gaps and unsupported-offering refusal.
- Deletion audit: **no deleted test files, removed test functions, removed or weakened assertions, added skips, or deleted documentation lines**.

The complete result and intended audit differences are recorded in §19 of `docs/unified-implementation-plan.md`. The branch is ready for review and remains local; nothing was pushed or merged.
