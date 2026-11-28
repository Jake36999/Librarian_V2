# Review of the five tracks, and the consolidation (28 November 2026)

**Reviewer:** Claude, as tier 0. **The consolidation:** local branch `review/consolidation-2026-11-28` in `G:\Librarian-work\consolidation-2026-11-28`, not pushed.

**How it was built:** from `c22781f`, the C/D4 chain (`82b7650`), then Track A (`1aa099d`), B1 (`6c8ec12`), B3 with its installed seam (`d20e54a`), and Track E (`9ef1055`) were merged in. Track D's own branch (`75506e6`) is superseded: its changes were applied in `2deb6df`, on the C chain. The only merge conflicts were §19 appends, kept on both sides.

## Results

| Check | Result |
|---|---|
| Full suite, whole consolidation | 3,038 passed, 2 skipped, 5 deselected |
| Regression audit vs `c22781f` | No tool, rule or route removed. 8 tools and 25 rules added. 6 differences, all intended: `actions.yaml`, `manifest.schema.json`, `GEO_NOTE`, `STATE_CLASSES`, `_RULES`, and `_SECRET_NAME` (which now also redacts `commission_id`, a tightening) |
| UI smoke, `node ui/run-smoke.mjs` | Track A alone: 56/56. C/D4 + A (`ebc0696`): 56/56. + B1 + B3 (`6585305`): 56/56. **With Track E: fails at step 2**, and Track E's own branch fails there too |
| Live libraries since the supervised run | None written. Only Resource-Library's Geo-Grapher `catalog.sqlite-shm`, a reader's shared-memory index, changed |
| Spend | E: $0.00086. The D4 behaviour review: $0.0083. Within the approved budget |
| Geo-Grapher | `codex/g5-b3-finish` (`96a3fd8`) holds G4, G5 and B3 as one line from `0dcfb9a`, with its suite at 1,009 passed (the agent's run; not re-run here) |

## Findings

1. **Blocking, Track E: the chat notice "Choose a chat model first" no longer appears** when a message is sent without a model, at UI smoke step 2.
   - Track E changed the registry's JSON-schema generation: a multi-type union now becomes `anyOf`, along with the matching argument coercion.
   - `App.chat` still accepts the turn on both `c22781f` and `9ef1055`, so the regression is later in the turn, or in the error the UI reads back.
   - Reproduce with `G:\Librarian-work\tmp\smoke_at.sh 9ef1055`.
2. **To be confirmed by the Owner, Track E's "Locked Owner Decisions"** (`reports/2026-11-28-track-e1-m7-inventory/README.md`):
   - **D6:** claim review always on, with no Clerk fallback;
   - **W-RES-05 / W-CIT-02:** read but unaccepted papers become candidates;
   - **W-RES-06:** quotes taken from a card alone are rejected.

   They remove tested behaviour: `test_oracle.py` (three tests) and `test_review_gate.py` ("without review turned on nothing is asked"). Consequence: no live library has an oracle assigned, so after D6 every offering's claims are held until the Owner assigns one.
3. **Minor, B3:** `test_publication_never_uses_failed_or_unreviewed_folder` was replaced. The rule still holds in `paper_graph.publish_artifact` (a covered source never takes the library route), and two other tests pin it for the agent-policy case, but the "failed card" case lost its own test. Restore it.
4. **Process:** the finisher wrote two reports into `D:\Librarian_V2`, against the rule; it says so itself. `uv.lock` there is untracked, of unverified origin. Neither is committed.
5. **C3's measurement** honestly reports unmeasured model turns as null. The "at most 2 tier-0 turns" done-when is therefore not yet shown with measured numbers.

## Recommendation for the merge

- **Land now, as one change:** C/D4 + A + B1 + B3 (`6585305` plus the handover commit), with Geo-Grapher's `codex/g5-b3-finish` at the same time, because B1 and B3 need its wheel. Before landing, restore finding 3's test, and run the installed-wheel seam once more against the final Geo-Grapher commit.
- **Hold Track E** until finding 1 is fixed and the Owner confirms finding 2's decisions. Then merge it on top, with the UI smoke passing three times.
- **Public `master`:** unchanged, at the product review (the Owner, 28 November).
