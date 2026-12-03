# Past agent failures read as system and adapter failures (tier-0 review, 2026-12-03)

Frame set by the Owner: a failed agent call is a failure of the system, and the adapter is where most of them start. Sources: `docs/model-performance-registry.json` (15 logged attempts plus 6 non-sprint attempts), `reports/2026-11-19-stress-test/`, `reports/2026-11-30-agent-tool-availability/`, `reports/2026-12-02-deep-analysis-round2/deepinfra-and-librarian-support.md`, and today's Parallax batch. Cause classes in the registry are provisional: they come from the reports' own words, not from run traces.

## What the record shows
| Class | Instances | System or adapter reading |
|---|---|---|
| Output cap or reasoning budget exhausted | DeepSeek V4.1 Flash cut at 4,096 tokens (two round-2 audits); GLM-5.3 cut at 400 and at an unstated cap; MiMo-V2.6-Pro spent all 1,500 completion tokens on reasoning (`finish_reason=length`, no text) | The caller chose a cap that ignores the model's reasoning behaviour. The adapter should size headroom per model (dialect `output_headroom: reasoning_reserve`, ADAPT-08) and return a typed "truncated" outcome, never a half answer. The registry marks these `config`, but the config is the adapter's job to derive from the model card |
| Permission and session context not reaching the worker | `ingestion_begin` refused; `process_approved` hit the provenance Ask; batch worker lacked the verified session (reads refused); stale worker waited 150 s repeatedly on `deep_read` (PERMISSION_UNANSWERED); two controller escalations on a staged-record read PermissionError | System. Context propagation across the commission boundary. Fixed in code (session propagated, staging read guard `ec45223`), but all logged attempts predate the 2026-11-30 tool-availability fixes, so none measures current code |
| Tool surface wrong | Stress test T1 (tool not offered), T2 (offered then stripped), T3 (model claims a capability it lacks), per-phase bundles and `UPKEEP_TOOLS` stripping | Adapter and loop. ADAPT-11 (bundles by default, oversized results by handle) is implemented |
| Tool markup leaking into chat, validation loops | MiMo emitted tool-call markup as text (2026-11-18); `research_round` argument-validation loop (x10) | Parser side of the adapter. Needs a dialect rule "tool call in content" (ADAPT-08) |
| Timeouts and cancel | gpt-oss-120b about 40 s timeouts; no way to cancel an in-flight call | ADAPT-04B (cancellable transport), implemented |
| Qualification and fingerprint invalidation | Route or pack change invalidates a qualification, the picker then says "hard incompatible" | Design working as intended, but the user sees a refusal with no path to re-qualify. ADAPT-07, -10 address the evidence side |
| **New today: thread race on a model call** | D1: `clerk profile cannot use this route: dictionary changed size during iteration` on the first call of the Parallax batch. The item ended partial 0/1, queued, and has not been retried | System, and not in any earlier log. The profile guard calls `HostRegistry.all()` (`hosts.py:264`) which iterates a dict other threads can mutate. An adapter-boundary guard turned a transient into a hard per-chunk failure with no retry. Fix: snapshot under a lock, and classify guard exceptions as retryable rather than "cannot use this route" |
| Process, not fault | `closeout-probe-1/-2`: Core correctly refused a person-only accept and held undrafted sensitivity judgments | Not failures; the Core worked |

Headline from the registry: 11 of 15 attempts not successful, 7 system (one cancelled), 2 unknown, 2 process, none agent-caused. The one agent error (closeout inspection listed top-level files only) was caught and corrected before the trial.

## What this says about the adapter
1. The adapter currently reports what the provider returned. It must also own what the model needs: output headroom, replay of reasoning content, tool-call parsing, and a typed outcome for each failure. Most of ADAPT-04 to -11 is implemented; the gap is **proof on live runs**. The registry holds almost no post-2026-11-30 attempts, so the code may be right and unmeasured.
2. Guards that wrap a model call must separate "this route is unusable" from "the guard itself broke". D1 shows them collapsed into one message that nothing retries.
3. A failed or partial call must leave a visible, retryable item. Today's stranded Parallax item is queued but only a later "process approved" run would pick it up, and the UI does not say so.

## Where the plans are
- `reports/2026-12-02-ui-stress-testing/01-ui-stress-test-plan.md`: UI stress test and failure taxonomy (T1-T10, S1-S4).
- `reports/2026-12-02-ui-stress-testing/02-lead-agent-implementation-plan.md`: Lead-agent buildout. K1-K6 (dev surface), L1-L10 (UI updates), D0-D5 decisions. The K and L items were the reason UI testing started.
- `reports/2026-12-02-ui-stress-testing/campaign-a/`: Campaign A results (live run 2 with MiMo).
- `docs/model-adapter-requirements.md`, `docs/adapter-contract.md`, `docs/unified-implementation-plan.md` (ADAPT rows, all implemented), `docs/development-agent-harness.md`.

## Resume order (proposed)
1. Finish the Parallax ingest through the UI (batch is at 16 of 34, healthy). Verify enrichment and data tables, accept via UI, then retry the D1 item and process the 3 newly approved sources.
2. Fix D1 and the D2 message once the batch ends (small, tests first), and re-run the stranded item as the check that the fix works.
3. Run the Frank and AX210 workflows (they exercise Lead tool bundles, write tools and the develop loop on real data) and log each failure with the T-class and the adapter or system cause.
4. Then the plan 02 items still open: K6 remainder, `/api/sandbox/landing`, the D1 decision (where write-capable dev tooling lives), update plan cards 01 and 02, defects list.
