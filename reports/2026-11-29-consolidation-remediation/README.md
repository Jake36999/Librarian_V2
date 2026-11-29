# Consolidation remediation — 29 November 2026

Isolated branch `codex/consolidation-remediation`, based on reviewed consolidation d6cade0. No merge, push, live-library write or paid call.

## Corrected issues

1. Browser smoke's missing-model notice failed because `tests/walks.library` began assigning Lead and Oracle roles for research tests, and the UI demo reused it while assuming no model was selected. Role seeding is now explicit/optional; the demo starts without either role. Production union schemas and independent offering review remain intact. New tests preserve both unconfigured-demo and configured-research states.
2. Restored explicit failed/unreviewed folder publication tests. Both states retain `awaiting_accepted_folder` and cannot silently publish through the library-papers fallback.
3. Corrected Track E decision provenance. The Owner explicitly confirmed D6 and read-but-unaccepted citation in the response to the 28 November plan. Card-only quote rejection is an existing M7/Track E requirement authorized with implementation, not an invented separate quoted Owner decision. Changed legacy tests cover the newly authorized behavior rather than claiming the old fallback behavior still holds.
4. Missing-Oracle refusal now gives an actionable next step for a held generated offering. No model is silently assigned in live libraries, and the removed Clerk fallback is not reinstated.

## Owner clarifications: source ingestion and new input reads

The independent Oracle gate applies to generated research offering claims. It must not strand paper capture, conversion, reading, enrichment, publication or Source-note acceptance. The planted real-Core pipeline test now explicitly asserts Oracle remains unassigned, readable papers reach enriched then accepted states with retained graph links, and no Oracle/held-claim tickets are created by source ingestion. Genuinely unreadable/scanned sources retain honest partial coverage; missing Oracle is never the reason.

Agents can read authorized input files before catalogue or Source acceptance. New registered-tool tests read an original PDF inside Inbox or a connected read-only input folder while there are zero staged sources, no graph catalogue and no Oracle. Original bytes are unchanged and the reads do not create staging/catalogue records. Input-root authorization and source acceptance are distinct. Existing credentials/path-containment checks remain active.

## Verification

- Browser smoke: **three consecutive runs, 56 steps each**, all passed, against the complete consolidated candidate.
- Focused reviewer/demo/publication/source-pipeline set: **44 passed**.
- Pre-acceptance read-budget and planted pipeline set: **47 passed**.
- Installed combined Geo wheel publication/receipt/accepted-Source graph link: **1 passed** (real subprocess, zero provider calls).
- Regression audit vs d6cade0: **0 differences, 0 tools added**; 211 tools, 175 modules, 98 routes and 111 rules preserved.
- Final full suite: **3,045 passed, 1 skipped, 5 deselected in 883.18s**; captured at G:/Librarian-work/tmp/consolidation-remediation/full-recheck.log. The first run exposed an updated diagnostic fingerprint and 10 calendar-dependent mocked-rate tests at the 29 November rollover. The declaration was refreshed, fixture dates made fresh only inside provider-mock tests, and the explicit stale-card refusal remains tested. Production pricing guards were not changed. Affected modules plus existing injection coverage: 73 passed.

## Review qualifications retained

C3 proves a successful scripted Core path, not measured Tier-0 model turn/token savings. M0's 8–10 turn comparison is itself modeled. That numerical optimization claim stays unproven; no fabricated measurement replaces it.

The existing main-checkout dirty/untracked files were not reset, deleted or adopted. All remediation and report edits are isolated here. No unknown uv.lock origin is asserted.

Track F broader provenance/judgment/authority redesign was subsequently authorized and implemented after written design review as a follow-up to this initial remediation commit. Its complete evidence is in ../2026-11-29-track-f/README.md; the initial a17c099 closeout above remains distinct. Written design: source-trust-design.md.
