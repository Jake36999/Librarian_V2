# Card review and adapter alignment (2026-12-03)

Context: another agent refreshed the model cards in `D:\Resource-Library\10-Models` (branch `tmp/api-docs-refresh-2026-12-03`, six commits, nothing merged). The Owner asked for a review of the cards and for the adapter to be brought up to date before any cross-model probe is designed or run.

The agent's `work-done.md` and `report.md` are in `D:\Librarian_V2\reports\2026-12-03-api-docs-refresh\` (untracked; I first looked in the wrong repository). This review rests on those, the cards, and the capture folder `G:\Librarian-work\api-docs-refresh\`.

## What the cards are good for

| Fact class | Source | How far to trust it |
|---|---|---|
| Price, discount, context, max output, deprecation, service tiers, cached price | DeepInfra's own lists and per-model endpoint, 2026-12-03 | As accurate as of that date; prices drift |
| Chat-endpoint sampling defaults (temperature 1, top_p 1, top_k 0) | The OpenAI chat schema, the same for every model | Good. It corrects the 0.7 / 0.9 and 0-to-100 range in the pasted pages, which are the provider's older native schema |
| Default reasoning, effort honoured, `reasoning_content` field, tool-call shape, json_object, json_schema, regex, streaming | One live call each with a trivial prompt (n=1; n=2 for json_schema and regex) | Evidence of what a model does, not qualification. No hard prompts, no limit tests, no repeats, no multi-turn replay |
| Maker's sampling advice | Maker's README | Three cards borrow a sibling's advice (tagged plausible) |

Not covered: 50 non-text cards got a price refresh only; five models exist only as pasted pages.

## What the cards changed

1. **Default reasoning differs a lot, and it decides what a setting does.** On by default: MiMo-V2.6-Flash and Pro, GLM-5.3-Flash, Seed-2.0-code, Qwen3.5-27B and 397B, Qwen3-32B and 30B. Off at the default: **DeepSeek-V4.1-Flash**, DeepSeek-V4-Flash-0731, gemma-4. So `[reasoning] lead = "none"` is a no-op on the DeepSeek Lead (its steps showed 0 reasoning tokens with or without it); the setting only changed MiMo.
2. **MiMo-V2.6-Flash is reasoning-capable and can be switched off.** The Core's record said `native_reasoning: unknown` with no dialect, although the Owner's own card says "same headroom override as GLM". That is now declared.
3. **Reasoning is not reported by some models** (DeepSeek-V4-Flash-0731, Qwen3-30B and 32B, Nemotron, gpt-oss, gemma-4-31B-it-turbo): `reasoning_content` comes back but no `reasoning_tokens`, so the usage log's `think` column is empty for them.
4. **`reasoning_effort: none` is not honoured the same way everywhere.** GLM-5.3 puts its working into the answer text; GLM-5.3-Flash still reasons; gpt-oss ignores it; Qwen3.5-397B `low` is no cheaper than default.
5. **Deprecations**: Nemotron-3-Nano (since 2026-10-08, replaced by Nemotron-3.5-Lightning), Seed-2.0-mini (since 2026-11-26). The Seed failures already in the registry predate the deprecation.
6. **My FA-04 premise was wrong.** I had treated 0.7 / 0.9 as the API defaults and the maker's 1.0 / 0.95 as a possible fix. On the chat endpoint the defaults are 1 / 1, so sampling is not a candidate cause of the long-context garbling.

## Adapter changes made

`src/resource_librarian/standard/model_expectations/core.json` (eight records, test `test_models_whose_card_shows_default_reasoning_declare_the_headroom_override`):

| Record | `native_reasoning` | `output_headroom: reasoning_reserve` |
|---|---|---|
| MiMo-V2.6-Flash | unknown to true | added (Owner's card says so; default reasoning on) |
| GLM-5.3-Flash | unknown to true | added (Owner's card; still reasons at none) |
| Seed-2.0-code | unknown to true | added (67 of 70 tokens at default) |
| Qwen3-32B | unknown to true | added (1,216 tokens at default for a 3-character answer) |
| DeepSeek-V4.1-Flash, DeepSeek-V4-Flash-0731 | unknown to true | not needed: off at the default |
| gpt-oss-20b, Nemotron-3-Nano | unknown to true | not added: not measured as budget-eating |

`native_reasoning` has no behavioural consumer in the code (informational). The headroom reserve adds 1,024 to `max_tokens` on those four routes. `tool_use` and `tool_results` were left as they were; `structured_output` is covered in the next section.

## The other agent's `structured_output` edit (applied, with a risk you should know)

The other agent set `structured_output` to `true` on ten records (not Seed-2.0-code, which stays `false`; not the three wildcards) on the Owner's word ("Yes, set it"), appended `+json-schema-probe-2026-12-03` to each `source_revision`, and changed one test that forced a fingerprint change. I had reverted it by mistake, judging it risky; it is now re-applied from the saved copy (`other-agent-structured-output.patch`, kept for the record).

Risk, as information and not a veto: `legacy_structured_output_policy` treats a reviewed `true` as "a rejection is contract drift", so for those ten routes the Clerk raises on a `response_format` rejection instead of retrying without the schema. The evidence is a trivial schema twice per model; the Clerk sends large nested schemas. If a real Clerk run on one of those routes fails with a schema rejection, that is the signal to look here first.

## Disposition of the other agent's 15 Core/adapter findings

| # | Finding | Disposition |
|---|---|---|
| 1, 2 | Default 4,096 budget; `reasoning_reserve` on only two models | Four more records got it (above). The rest (Qwen3-30B-A3B, Qwen3.5-27B, MiMo-V2.6-Pro, GLM-5.3, Qwen3.8-Flash, gemma-4) have no record and fall to the wildcard; a record is a "reviewed" claim and one trivial probe is thin for that. **Owner decision** |
| 3 | MiMo `native_reasoning` unknown | Done (true) |
| 4 | Qwen3-Coder false agrees | No change |
| 5, 10 | GLM-5.3 `none` leaks working into the answer | Not changed: there is no record for GLM-5.3, and a guard needs a per-model honoured-values dimension (FA-08). Until then: do not configure `none` for GLM-5.3 |
| 6 | No `reasoning_tokens` for several models | Not built (FA-10 candidate) |
| 7 | Reasoning text kept only with tool calls | Unverified; no model shown to need replay. Left |
| 8 | Effort values | Same seven values as the provider; four untried. Left |
| 9 | Budget above published maximum output | Unverified effect; left. Worth a one-line clamp later |
| 11 | `structured_output` | Applied (above) |
| 12 | Docs say `high` is the default | Docs-only; `docs/chat_reasoning.md` should be corrected by whoever owns it |
| 13 | Deprecated models | Recorded in the registry; Nemotron record left (the model still answers) |
| 14 | GLM-5.3 picker price $0.45 / $2 | Explained, not traced to the picker: the provider page's Flex (0.8x) tier is $0.45 / $2.00 (0.8 times the discounted $0.5625 / $2.50). The catalog stores list $0.9 / $4. Whether the picker shows the Flex tier by mistake is untraced |
| 15 | `regex` constraint unreliable | The adapter does not send `regex`; nothing to change |

## What I did not change, and why
- **`tool_use` from the one-call tool probe.** The Core's L1 qualification walk is the authority; the picker's compatible / experimental label follows it.
- **A per-model table of honoured `reasoning_effort` values** (FA-08). That is a new dialect dimension, a Core change.
- **A reasoning-token estimate** when none is reported (FA-10). Small and useful; not built.

## Failures recorded (docs/model-performance-registry.json)

FA-01 to FA-07 from before, corrected (FA-04, FA-05), plus FA-08 (effort none not honoured / leaks), FA-09 (missing required tool argument, 1 of 29) and FA-10 (no reasoning token count). The cards already hold a one-prompt run of the effort and tool-call probes on 29 models, recorded under `tested_on`; that is a partial cross-model result, not the probe the Owner wants.

## Before a probe is designed

- Fix the registry-to-adapter gap above (done) and get the Owner's decision on the open items: records for the unrecorded reasoning models (finding 1, 2), FA-08's guard, FA-10's estimate.
- Re-use the 29-model one-prompt data as the first column of any probe; design new probes only for what it cannot show: FA-01 (text-form calls over many steps), FA-02 (premature stop), FA-03 (repeated refusal), FA-04 (long-context quality). Each needs multi-step runs and costs real credit.
- The refresh itself says: no hard prompts, no repeats, no replay, no context-limit run. Treat every card behaviour fact as one sample.
