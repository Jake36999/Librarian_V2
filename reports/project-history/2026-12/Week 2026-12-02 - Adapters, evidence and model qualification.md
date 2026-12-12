# Week 2026-12-02 - Adapters, evidence and model qualification

Period: **Wednesday 2–Tuesday 8 December 2026**. Evidence cutoff: **Friday 4 December**.
This is an account of the open week, not a claim that the whole week or the system
is complete. It extends [[Librarian History - 2026-12]].

## What changed

The week's most important change was how failure was attributed. A bad answer could
come from the model, but also from its request budget, exposed tools, reply contract,
parser, grading script, source coverage or permission context. The work moved from
collecting those failures to separating their causes and building a bounded route
for changing an unsuitable model. Catalogue expansion made more candidates
inspectable; it did not qualify them automatically.

The seven requested packages document different stages of this sequence. Their
filenames are filing dates: several 2/3 December documents contain 3/4 December
corrections. Current files are hashed in [[december-evidence-inventory.json]].
Historical run counts below are attributed to the source packages unless marked
**reproduced in this review**. No paid model call was made for this review.

## Parallax: ingestion succeeded, but the research task exposed another boundary

[[Source - 2026-12-02-parallax-ingest-and-ax210 - ingest-log - ab638223|Parallax ingestion and AX210 use]] records actual use in the Parallax library, followed by Frank/AX210
research. The initial guard-race diagnosis blamed `HostRegistry`; a later entry
corrected that to concurrent mutation of `QualificationStore.runs`. That reversal
belongs in the history. It is not accurate to preserve the first explanation as
an established adapter defect.

After the fix and restart, the log reports five items enriched fully, followed by
**34 accepted sources**. It also records **118 staged lenses**, 96 passing blind
challenge, 16 undiscriminating and six unrun; those challenge results are not 118
accepted lenses. One strong lens was accepted as a test. Approval, enrichment,
acceptance, graph publication and successful use remain separate events.

The Frank/AX210 task then exposed text-form tool calls, repeated promises to read
more, expensive hidden reasoning and incomplete source coverage. In the later
stronger-Lead run, the model read the four notes in bounded chunks and produced
**4 of 11 rubric rows correctly**, compared with **1 of 11** previously. This was
an improvement on the recorded exercise, not a controlled model-only comparison:
the source context and other conditions differed, and the remaining limitation was
also corpus coverage. About $0.03 is the report's usage estimate for that later run,
not a general cost-per-research-task figure.

The same package's moved-PDF audit is a separate, read-only discovery. Resource-Library
had ten missing roots and 73 missing queued files; 72 had candidate relocated paths
and one was unfound. Nonlinear Field Lab had 70 missing queued files with new paths.
Parallax was unaffected by that move. The proposed migration of root records,
accepted Source paths and derived references was **not performed by that report**.
The package also records an explicit Owner override of a sensitivity hold; credentials
are not reproduced here, and the override is not evidence that every such source
became safe to transmit.

## Resource-Library: a model card became an evidence record, not an assignment

[[Source - 2026-12-03-api-docs-refresh - work-done - 959e995c|The first API facts refresh]] began with detailed API facts for the existing text-model cards and price
refreshes for other modalities. The 29-versus-30 count is reconcilable. **Reproduced at pre-expansion card commit
`5ba4070`: 30 API-fact sections comprise 29 live-model card sections for 28 distinct
live IDs, plus the retained deprecated Seed-2.0-mini section.** DeepSeek-V4-Flash-0731
has two cards. These are card/model counts, not qualification counts.

The refresh reports **358 synthetic calls** costing about **$0.068** at list-price
estimates. Most behavior cells have n=1 per setting; JSON-schema and regex checks
have n=2. Published context, pricing and tags have a different evidential basis from
measured reasoning, actual returned tool calls and enforcement of a schema. A common
published request schema does not prove that every model honors every option.

[[Source - 2026-12-03-adapter-card-alignment - README - 16457589|Card and adapter alignment]] translated selected findings into expectation records. It corrected reasoning
headroom and informational reasoning flags, restored the Owner-approved structured
output edits after an accidental reversion, and left several behavior claims open.
That restoration is a development event, not a clean uninterrupted implementation.
A reviewed `structured_output: true` flag originally made a schema rejection contract
drift on the strict legacy Clerk path. That was a stronger policy than the small
probe's evidence alone could establish for arbitrary nested schemas.

The separate toolset check found usable Geo-Grapher traversal and a Librarian MCP
connection that needed its vault's running Core. It was a point-in-time connectivity
check; it did not establish universal tool reachability, complete indexed coverage
or a permanently available live service.

## Cross-model testing: the scorer and the adapter were both under test

[[Source - 2026-12-03-cross-model-probe - README - 06b8338e|Cross-model failure probe]] investigated D1's failure classes on **26 models**. It exercised fixture-fed
chains, repeated refusals, long-context fact/citation tasks and strict Clerk output.
The report estimates roughly $7.7 of a $10 budget across about 2,100 calls; this is
reported-usage pricing, not invoice reconciliation.

**Reproduced in this review:** merging the three saved result files by the script's
job key produces **414 unique latest-result jobs across 26 models**, and rerunning
`analyse.py` produces a byte-identical `summary.md`. The files contain 414, 63 and two
rows respectively. Adding those rows together would count reruns as new jobs. The
README also counts some executions across both runs, so its execution denominators
are not interchangeable with the latest-result summary.

The updated route reproduced MiMo-V2.6-Flash's text-form tool syntax narrowly on a
tool-free final step, while most original D1 behaviors did not recur on that model.
Other models showed premature stops, repeated refusals or citation drift. At around
50k tokens, nine of sixteen forced tool-free follow-ups produced no answer; at 20k,
41 of 42 returned one. Those figures support concern about final-answer handling,
but do not isolate context length as the cause: the long fixture had a scripted
44-read history that encouraged another read.

The probe's scorers were revised for punctuation, tool-call detection and ordering;
some original failures were grading defects. Seventeen of sixty repeated jobs changed
outcome class independently of those scorer corrections. One clean cell therefore
was not a reliability claim.

The report also explicitly states that the **pre-probe gate was missed**: it ran on
`05aa7e6`, which contained only part of the requested adapter changes. It cannot be
presented as verification of the later finished adapter. The real Loop's full
mitigations, other efforts, the Scribe draft path and streaming were not all exercised.

## Adapter implementation: proposals became code in stages

[[Source - 2026-12-03-adapter-role-proposal - README - 7342be32|Adapter and role proposals]] converted the findings into P1–P13. Section 14 records the Owner-authorized
implementation of P1–P5: per-model effort rewriting, DeepInfra-only `no_replacement`,
published output/context limits, separately labeled reasoning-token estimates and
Qwen-family `never_replay` records. Two implementation choices differed from the first
proposal: the effort map became adapter code, and limits went into a dedicated data
file rather than rewriting adopted catalogue Sources.

The proposal also reports 46 targeted synthetic calls (about $0.0015 at list rates)
testing wire choices and a read-only billing comparison. Those figures are separate
from the 358-call card refresh and the larger failure probe. Its account-wide billing
rows include other activity and cannot be summed into the probe's own cost. The
recommended role assignments were proposals tied to those tasks and settings, not
permanent capabilities of the models; later patch-format work revised some of them.

The report leaves the visible-mismatch half of P2 and P6–P13 open at its own cutoff.
Later work closes parts of those items, but not every route. Work-ticket JSON mode
is not equivalent to unifying both legacy Clerk paths or enforcing arbitrary JSON
schemas. A static measured DeepSeek-V3 limit is not adaptive learning from every
provider's error response. [[System completeness - 2026-12-04]] traces these distinctions.

## Catalogue expansion: wider documented choice, still bounded qualification

[[Source - 2026-12-04-api-docs-under-5 - README - 5867de88|Under-$5 API documentation expansion]] expanded the documentation to **75 live public text-generation models
whose captured output list price was below $5 per million tokens**. This is a dated
selection, not a statement about today's whole provider catalogue or all modalities.
It includes 28 existing card sections covering 27 models, 48 new model-card stubs,
and a shared schema reference. DeepSeek-V4-Flash-0731 has two cards, giving **76
per-model sections**. The Resource-Library commit `a61973a` adds 2,565 lines across
78 files and removes none; it remains on an unpushed, unmerged card branch at review.

**Reproduced in this review:** the verifier finds all 75 captures, 76 card sections
and no current card-edit problems. Separately, the committed diff—not the verifier's
now-empty working-tree diff—is the evidence for the no-deletions claim.

Two logged-in API headers were spot-checked against the public records. Later blank
dashboard pages limited that capture path; the rest relies on saved public model
records and documentation blocks. Thirty-six models published no separate output
maximum. Discounts remain published figures with billing interpretation unverified.
The 48 new cards are explicitly untested and unassigned. Adding their limits to the
Core's limits data did not qualify or assign them, and did not prove every model was
present in every picker/recommendation surface. Non-text API documentation remains
outside this expansion.

## Ticket development: successful candidates corrected an earlier failure story

[[Source - 2026-12-04-demo-diagnosis - README - 0d13892d|Saved-demo diagnosis and re-grading]] re-read the saved pilot without paid reruns. Its audit classifies **39
runs**: eight intended outcomes, 16 harness failures, 12 model-pair failures, one
quote/contract failure, one provider rate limit and one unresolved patch failure.
Those counts and the 42 qualification replies are preserved in the audit JSON.

The harness failures were the Oracle's fenced-JSON reader (seven), prerequisite
screening order (six), and a price-key mismatch (three). The gemma Clerk / Seed Doctor
pair failed all twelve recorded development runs. This was evidence against that
pair under its actual patch contract, not a universal verdict on either model.
Qualification had used a different reply format and had failed to expose the mismatch.

Later, DeepSeek-V4-Pro plus Qwen3-Coder produced the three intended development
outcomes, one run per case. This corrects the earlier assessment that the inspected
pilot had no successful candidate; that earlier statement had an earlier evidence
cutoff. Three different cases passing once do not constitute repeated reliability
or measured Tier-0 effort savings.

Re-grading also rehabilitated three Oracle candidates rejected by harness defects.
The hunk recount proved load-bearing: Qwen3-Coder's Clerk replies changed from 0/3
to 3/3, and DeepSeek passed only 1/3 without recounting. Keeping start lines, content
and base hashes checked matters; recounting a hunk is not permission to repair an
arbitrary invented patch. The “reasoning replayed” flag was likewise corrected:
it had copied “reasoning returned,” not measured what went back on the wire.

## Interrupted completion on 4 December

The pasted handover ends after local JSON-mode commits, adapter/harness fixes and
Doctor remedy `b0bc864`; its independent R6 reviewer terminated before returning a
verdict. The code therefore existed without a completed review. [[Interrupted adapter work - review and test closeout]] records the takeover review, new regression cases,
three bounded fixes, the CI timing-test correction and the remaining runtime-budget
blockers. Its tests are new evidence, separate from the historical trials above.

This week ends, at the cutoff, with a stronger tested foundation and a working
bounded-development path, a much wider documentation surface, and an incomplete
remedial/reliability story. It does not end with proof that every plan is complete,
every documented model is qualified, or all branch work is deployed. Follow
[[System completeness - 2026-12-04]] for the remaining acceptance work.
