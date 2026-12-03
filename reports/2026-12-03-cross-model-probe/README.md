# D1 failure probe with the updated adapter layer (2026-12-03)

Question (Owner): with the updated adapter layer, do the failures from D1 (the Parallax / AX210 Lead, MiMo-V2.6-Flash) happen again?

Evidence tags: **measured** = counted in this probe's rows; **code reading** = read in the source, not run; **unverified** = a guess. Models are assignments, not properties: every statement below is about a model on this route, with these settings, on these synthetic prompts.

## Answer

Same model, updated layer: **one D1 failure recurred, in a narrow form; the rest did not.** Across 26 models, the D1 failure classes are real but mostly belong to other models than MiMo-V2.6-Flash.

| D1 failure | MiMo-V2.6-Flash, updated layer | The other 25 models | Verdict |
|---|---|---|---|
| FA-01 call written as text | **Recurred once, same form** (`<tool_call><function=get_note><parameter=name>doc:45…`), as the whole tool-free final answer at about 46k tokens with reasoning `none`. Not seen in 62 chain steps with tools offered. | gemma-3-4b/12b/27b never made a native call (0 in 18 executions; every one ended on a call written as text). Llama-4-Scout ended on one in 4 of 6 executions after 0–3 native reads. Qwen2.5-72B once. The other 21 models: none. | Recurs on the same model in a narrow form; model-specific elsewhere (4 of 26 consistently) |
| FA-02 turn ends before the reads are done | **Not seen** (0 in 6 runs, 62 steps). | 7 of 26 models stopped early in some execution: gemma-3 ×3 and Llama-4-Scout (text-form call, above), Qwen2.5-72B 2 of 5 (a call garbled at read 9; a list of the 4 notes it had read), gpt-oss-20b 2 of 8 (empty reply after 6–7 reads), Qwen3-30B-A3B 1 of 7 (declined at step 1). D1's exact form (promise, then stop) appeared once (gemma-3-27b). | D1's form not reproduced; early stops are intermittent and spread across models |
| FA-03 identical refused call repeated | **Not seen.** 3 of 6 runs hit the refusal; each changed the call on the next try. | 34 of 126 runs hit the refusal; 32 recovered. **GLM-5.3-Flash repeated it 13 times** and, at default effort, 2 of 3 runs used all 8 steps on refusals with no answer (at `none`: 1 repeat, 3 of 3 recovered). 15 models never tried `source`, so recovery is untested for them. | Recurs on GLM-5.3-Flash (default effort) |
| FA-04 word-salad at long context | **Not seen** at 20k or about 50k tokens: default effort 11 of 11 values, 11 of 11 cited to the right document. With `none` at 50k it did not write (see FA-01). | No garbling in 69 written answers by facts-found and citation checks (I read about five answers by eye, not all 69). **Wrong-document citations at 50k**: gemma-3-12b 2 of 11 right, gemma-3-27b 0, Llama-4-Scout 4 of 11 (and none at 20k), gpt-oss-120b 7 of 11. | Garbling not reproduced (one run per cell); citation drift found on 4 models |
| FA-05 reasoning eats the output budget | **Not seen.** 83 and 183 reasoning tokens at default; `none` gave 0. | 0 length cuts in 79 long runs and 1,483 chain steps; largest output 1,112 of 4,096 tokens. | Holds on this evidence; the tasks are short, so this is not a stress test of the cap |
| Structured output (Clerk path) | 3 of 3 valid. | 75 of 78 valid; the 9 models run whose records say `true` (set today) 27 of 27. Failures: gemma-3-4b and GLM-5.3 returned malformed JSON once each; Qwen3.8-Flash returned HTTP 429. | No recurrence; `true` flags are supported |

Also reproduced or found: FA-08 (`none` not honoured: GLM-5.3-Flash 34 reasoning tokens across its `none` chain runs against 20 at default; gemma-4-26B/31B report a few tokens either way), FA-09 (gpt-oss-20b sent a call missing a required argument twice in about 69 calls).

## New findings (not in D1)

1. **The tool-free final step often does not produce an answer.** [measured] When the model called a tool at the answer point (16 of 36 runs at about 50k tokens) and was then asked again with no tools, 9 of 16 gave no answer: 5 empty replies with `stop` and no call (MiMo-V2.6-Pro ×2, DeepSeek-V4.1-Flash ×2, GLM-5.3), 3 more tool calls although none were offered (DeepSeek-V4-Pro ×2, gemma-3-4b), 1 raw markup (MiMo-V2.6-Flash). At 20k, 41 of 42 runs returned an answer. Retried with the Loop's own last-step wording (`loop.py:1376-1381`): GLM-5.3 and MiMo-V2.6-Pro (default) then answered; MiMo-V2.6-Flash (markup), MiMo-V2.6-Pro `none` and DeepSeek-V4.1-Flash `none` (empty), DeepSeek-V4-Pro (4 calls) and gemma-3-4b did not (n = 1 each). Probable cause of the empties: the model wrote a call, the provider stripped it, nothing was left (unverified: usage shows 50–146 output tokens, no reasoning, no text). By code reading, the Loop asks again for prose when the final text is call markup (`loop.py:1430-1447`) and stops with an error when the final reply carries calls (`1448-1455`), but an empty final reply is returned as an empty reply with `completed_at_step_limit` false and no replacement text (`1489-1495`); what the UI shows for that I did not check.
   *Artefact warning:* the history is scripted (44 reads in a row), so models see reading as the pattern; the first-call tool use at 50k is partly that. A real Loop would more often stop reading on its own.
2. **Endpoint limit below the card.** [measured] DeepSeek-V3: HTTP 400 at 56,737 prompt tokens, "should not exceed max_num_tokens (32768)", while its card says 163,840. By code reading the Loop fits a request to the route's catalogue `context_length` (or 131,072 when unknown), not to an endpoint-enforced limit (`app.py:2379-2392`), so a request between 32,768 and that window would be sent; I did not look up the catalogue value for this model.
3. **The Clerk transport does not retry HTTP 429** [code reading: `clerk.py:1369-1372`, `retries=()`, deliberate for schema rejections]; the Lead/Scribe provider path does retry 429/5xx (`providers.py:416`). Qwen3.8-Flash returned 429 on 2 of 3 Clerk calls in the first run and again in the parallel rerun; on a serial retry one succeeded and one returned 429 again, so 2 of 3 are valid. Provider-side rate limit on this model; the Clerk path just surfaces it.
4. **Repeating a job changes the outcome.** [measured] 60 jobs were run twice (once after a scorer fix). Excluding scorer-driven differences, the outcome class changed in 7 of 31 chain jobs (Qwen2.5-72B ×2, gpt-oss-20b ×2, Llama-4-Scout ×2, Qwen3-30B-A3B) and in 10 of 29 long jobs (whether the model called a tool or wrote). One run per cell is an anecdote.

## What was run

- **Layer under test:** the Core's `InvocationRuntime` with the expectation records as committed in 05aa7e6 (headroom overrides, `native_reasoning`, `structured_output: "true"` on 10 records) and `[reasoning]` applied through `_with_reasoning_effort`. The Clerk probe goes through the real `clerk.OpenAICompatible` and `code_block_contract`. Provider defaults for sampling (temperature not sent).
- **Models:** 26 of the 28 models in the refreshed settings (excluded: the deprecated Nemotron-3-Nano and the vision model Qwen3-VL); effort `default`, plus `none` for reasoning-tagged models (GLM-5.3 default only). `max_tokens` 4,096 throughout.
- **Chain (FA-01/02/09):** the Lead's 50-tool surface (`select_bundle("contribute", "", lead)`); 10 notes each naming the next; 2 light seeds (800 chars a note) and 1 heavy (12,000 chars); tools answered from fixtures. 157 executions, 1,483 steps.
- **Refusal (FA-03):** a `search` with `source` refused with the real wording; the same refusal on every repeat; 3 seeds; 126 runs.
- **Long (FA-04/05):** 11 facts hidden in 14 documents (about 20k tokens) or 44 documents (46–56k tokens, called "65k" after D1), 11 decoys; the model must answer with `[doc:N]` citations; 79 runs, 5 skipped for context.
- **Structured (Clerk):** 78 calls with the Clerk's strict `json_schema`.
- **Spend:** about **$7.7 of the $10** (first run $5.93, reruns $1.50, diagnostics $0.30), estimated from reported usage at list price, not from billing; about 2,100 calls.

## Limits

- Synthetic fixtures and one prompt shape; the real Loop's mitigations (stray-markup stripping, four-refusal cut-off, the nudge) were **not** exercised except in the last-step wording test above.
- Small n: 2 light + 1 heavy chain, 3 refusal, one long run per size and effort. A model with 0 failures in n = 3 is not shown to be safe.
- The scripted 44-read history biases the 50k runs towards "call another tool".
- Defects found in my own scoring and fixed, then the affected jobs rerun: non-breaking hyphens (gpt-oss), JSON text-form calls undetected (gemma-3), chain order scored from the first occurrence of a code word (repeats in a preamble failed 6 correct answers), a refusal "correct" metric that could not work (dropped), a novel-word garbling metric that measured prose richness (dropped). Rows are kept as written; `summary.md` counts a repeated job once (latest run).
- Not tested: other efforts (low, high), other temperatures, the Scribe's draft path, tools outside `get_note`/`search`/`read_result`, streaming.

## For the Work Tickets agent (inputs, not rules)

1. **Classify the no-call outcome per attempt.** The adapter boundary can record, for every model call: finish reason, whether calls came back, text length, whether the text contains call syntax, usage. The probe saw five distinct no-call outcomes: native call; call written as text (gemma-3, Llama-4-Scout, MiMo on a tool-free step); empty reply with `stop`; prose that promises or lists only part; a refusal to start. A fault ticket should name which one.
2. **Do not rely on a tool-free final pass for the answer.** At 20k it worked in 41 of 42 runs; at about 50k after a call, in 7 of 16. Assemble the evidence into a bounded context first, check the reply is non-empty and call-free, and keep a prose retry. (Smaller assembled context performed better here; the causes were not isolated.)
3. **Use measured endpoint limits, not card limits,** for context budgets (DeepSeek-V3: 32,768 against 163,840). A 400 naming `max_num_tokens` is evidence worth recording on the route.
4. **Give transport failures a retry class apart from schema rejections** (the Clerk path has none for 429; Qwen3.8-Flash showed it).
5. **Judge a route over repeated attempts of one task shape,** not one attempt: the same job changed class in 17 of 60 reruns.
6. **Which routes ran clean** (no call written as text and no early stop in any chain execution, both runs counted): 19 of 26 models; all 19 wrote a correct list in the latest run of every chain job. That is a starting list for attempt history, not an assignment. The seven that did not: gemma-3-4b/12b/27b, Llama-4-Scout, Qwen2.5-72B, gpt-oss-20b, Qwen3-30B-A3B.
7. **Refused-call loops** need the cut-off the Loop has; GLM-5.3-Flash showed 8 refusals in 8 steps without it.

## Files

- `summary.md`: per-model tables (generated). `results.jsonl` (first run, 414 jobs), `results-rerun.jsonl` (63 jobs after the scorer fixes), `results-rerun2.jsonl` (Qwen3.8-Flash Clerk retry), `forced-with-loop-wording.jsonl` (the last-step wording test), `smoke-mimo-flash.jsonl`.
- `probe_harness.py` (run with `PYTHONPATH=src`; key from the Core key store, never printed), `analyse.py RESULTS... > summary.md`, `redo-jobs.json`.
- Registry: `docs/model-performance-registry.json` (`failed_actions` `tested_on` and FA-11 to FA-14).
