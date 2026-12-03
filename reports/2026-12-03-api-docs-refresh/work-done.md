# Model card API refresh: work done (2026-12-03)

Short answer to "are all the cards updated and accurate?": **no, not all of them, and "accurate" holds only within the limits below.** The 30 text-generation cards have a full API facts table. The other 53 cards (video, audio, speech, embedding, reranker, image tools) were not touched beyond a price refresh. Most behaviour facts rest on one call with one trivial prompt.

Detail per card and per disagreement is in `report.md` in this folder. Machine-readable settings are in `settings.json`.

## Where the work lives

| What | Where |
|---|---|
| Cards, 6 commits after the baseline `d9077a8`, not pushed, not merged | `D:\Resource-Library`, branch `tmp/api-docs-refresh-2026-12-03` |
| Detailed report, settings, this note | `D:\Librarian_V2\reports\2026-12-03-api-docs-refresh\` (untracked) |
| Captures, probes, scripts, index | `G:\Librarian-work\api-docs-refresh\` (`captures\INDEX.md`) |
| `core.json` and one test, edited on your word, not committed | `D:\Librarian_V2` (see "Changes outside the report folder") |

## Card coverage

`10-Models` holds 84 Markdown files: the Model Index plus 83 cards (30 + 50 + 3 below).

| Group | Cards | What was done |
|---|---|---|
| Text-generation cards with an `## API facts (verified 2026-12-03)` table | 30 | Identity, context window, price and discount, cached price, service tiers, tags; reasoning behaviour with `none`, `low`, `high`; tool-call shape; `json_object`, `json_schema`, `regex`; streaming; tiered price; deprecation; max output; sampling defaults and the makers' advice; one dated "Correction" or note row where a card was wrong |
| Cards with prices refreshed only (video, audio, speech, embedding, reranker, tools) | 50 | Managed price block refreshed from the 2026-12-03 list. No API documentation checked |
| Cards with no change | 3 (`Qwen3-Embedding-4B`, `Qwen3-Reranker-0.6B`, `nomic-embed-text-v1.5 - LMStudio_Local`: no price block to refresh) | None |

The Model Index also changed (one link fixed after the DeepSeek rename).

**Not done:** API docs for the 53 non-text cards. Summary cards for models that exist only as a pasted page (MiMo-V2.6-Pro, GLM-5.3, Qwen3.5-397B, DeepSeek-V4.1-Flash, V4-Pro) and for `V4.1-Flash-1017`. Your Reading Notes were kept everywhere; nothing of yours was deleted.

## Errors found and fixed in the cards

1. **DeepSeek identity conflict.** The card called `V4.1-Flash-0731` carried the V4 model id and a pasted V4.1-Flash page. The live list has no `V4.1-Flash-0731`. You approved the fix: card renamed to `DeepSeek-V4-Flash-0731 - DeepInfra.md`, pasted page labelled as not this model, links fixed in three places.
2. **MiMo-V2.6-Flash `temperature` 0 to 100, default 0.7.** That is DeepInfra's older native schema. The chat endpoint takes 0 to 2, default 1; `temperature: 5` returns HTTP 422.
3. **Single prices where prices are tiered.** Seed-2.0-code doubles above 128K input ($1 / $6).
4. **Seed-2.0-mini.** I first wrote that it was missing from the live list. It is deprecated since 2026-11-26 (per-model endpoint). Corrected on the card and in the report. Nemotron-3-Nano is deprecated since 2026-10-08 but still answered.
5. **Discounts.** GLM-5.3-Flash's 40% discount of 2026-12-02 is gone; GLM-5.3 shows 37.5%, DeepSeek-V4.1-Flash 30%, MiMo-V2.6-Pro 10%.
6. **Reasoning defaults.** Several models reason by default and spend 400 to 1,200 tokens on a three-character answer (Qwen3-32B, Qwen3-30B-A3B, Qwen3.5-397B). DeepSeek V4 Flash, V4.1-Flash, V4-Pro, Nemotron and the Gemma-4 family reason only when asked. This contradicts the docs page, which calls `high` the default.
7. **GLM-5.3 and `none`.** `reasoning_effort: none` and `reasoning: {enabled: false}` both leak the model's working into `content`. GLM-5.3-Flash's `none` only partly disables reasoning.

## Findings that change what the harness sends

- `json_schema` is accepted and enforced on 27 of 28 models; Seed-2.0-code refuses it. Qwen3.5-397B needs `reasoning_effort: none` or a large budget to return anything.
- `regex` works on only 6 models, returns an empty reply on gpt-oss, and is rejected or fails on the rest. Do not rely on it.
- Every probed model returned a standard `tool_calls` reply; gemma-3-4b-it sent empty arguments.
- The makers' sampling advice differs from the API defaults (1 / 1 / 0) for most models; the cards now list it.

## Core and adapter disagreements (read-only findings, not fixed)

Fifteen items in `report.md`, with file and line. The main ones: a 4,096-token default output budget against reasoning-heavy models; `reasoning_reserve` present for only two of the reasoning models; `native_reasoning` unknown for MiMo; reasoning text kept only with tool calls; missing `reasoning_tokens` in usage for several models; a GLM-5.3 picker price of $0.45 / $2 that matches neither the list nor the discount (unverified).

## Changes outside the report folder

On your word ("Yes, set it"), in `D:\Librarian_V2`, uncommitted:

- `src/resource_librarian/standard/model_expectations/core.json`: `structured_output` set to `true` on 10 records; Seed-2.0-code stays `false`; the 3 wildcards stay `unknown`; `+json-schema-probe-2026-12-03` appended to each `source_revision`.
- `tests/test_model_invocation.py`: one test forced a fingerprint change by setting MiMo's field to `true`. It now sets `false`.

Effect: for those 10 routes, the Clerk raises on a `response_format` rejection instead of retrying without the schema. The model-invocation, dialect, authoring, wheel-smoke and Clerk tests pass (98). The full suite was not run.

## How accurate is "accurate"?

| Kind of fact | Basis | Tag |
|---|---|---|
| Identity, context window, price, discount, tags, max output, tiered price, deprecation | DeepInfra's public lists and per-model endpoints, captured 2026-12-03 | verified (published) |
| Reasoning behaviour, tool-call shape, JSON modes, streaming, `temperature` limit | One live call per setting, one synthetic prompt ("17 times 23"); `json_schema` and `regex` have two calls each | verified (n=1), or (n=2) |
| Makers' sampling advice | Readmes and public Hugging Face files; 5 gated cards not read; 3 cards use a sibling model's advice | verified (published) or plausible |
| Anything on a hard prompt, near the context limit, over several turns, or with a cache hit | Not tested | unverified |

Behaviour can differ on real tasks and can change when DeepInfra changes a model. I did not repeat any probe to measure run-to-run variation. Prices and discounts will drift; the managed price block is the part to refresh on your 3-day routine.

## Process notes

- Probes: 358 calls, about **$0.068** of the $5 budget (list-price estimate, before discounts). The key was read from the Core key store and never printed, logged or written. Prompts were synthetic only.
- Public pages and endpoints only; no sign-in beyond the session you had already opened, no account, no terms accepted.
- The failure probes FA-01 to FA-05 were not run.
- A bulk `git checkout` restore was blocked by the auto-mode classifier after a script bug truncated three raw cards; I did not retry it. I regenerated the cards from the committed baseline instead and checked that every diff is additions only (apart from the replaced "Not yet checked" row).
- Other uncommitted changes in `D:\Resource-Library` (`.obsidian/appearance.json`, `06-Papers/Paper Index.md`, `09-Applications/Application Index.md`) are not mine and were left alone.

## Open questions with recommended answers

1. Summary cards for the five page-paste-only models and `V4.1-Flash-1017`? Recommend yes.
2. Extend the API facts to the 53 non-text cards? Recommend yes, but as a separate pass, since the harness needs text models first.
3. Repeat the probes on three representative prompts per model before changing dialects or budgets? Recommend yes.
4. Commit the `core.json` and test edit? Recommend yes, as its own commit, after a full-suite run.
5. Merge the Resource-Library branch? Recommend merging after you review the DeepSeek rename and the price refresh. I have not merged or pushed.
