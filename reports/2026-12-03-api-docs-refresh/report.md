# DeepInfra model cards: API facts refresh, 2026-12-03

Branch `tmp/api-docs-refresh-2026-12-03` in `D:\Resource-Library` (6 commits after the baseline `d9077a8`; nothing pushed or merged).
Captures: `G:\Librarian-work\api-docs-refresh\captures\` (index in `INDEX.md`). Scripts: `build_api_facts.py`, `probe.py`, `make_report.py` in the folder above.

## How far I got

- **Done:** 29 text-generation cards (all the cards for models that list tool calling) carry an `## API facts (verified 2026-12-03)` table. Identity, context window, price, discount, cached price, service tiers and provider tags come from DeepInfra's two model lists. Seed-2.0-mini, which is not live, carries a notice instead. Reasoning behaviour comes from 358 live calls on 28 models.
- **Page pass (second round):** I opened the public DeepInfra model page for MiMo-V2.6-Flash in the browser; its API tab hides the field docs behind a tab, so I took the same data from DeepInfra's public per-model endpoints (`api.deepinfra.com/models/<id>` and `.../schema/openai-chat-completions`, saved under `captures/pages/`) for all 28 models plus Seed-2.0-mini. I also read `docs.deepinfra.com` on reasoning, tool calling, structured outputs, prompt caching and rate limits (`captures/docs/`). A second probe round tested tool-call shape, `json_object`, streaming, the `reasoning` object and `temperature: 5`.
- **Third round (you said "check both"):** (a) the model-makers' sampling advice, taken from the readmes DeepInfra links (`captures/readmes/`) and from public Hugging Face files (`captures/hf/`, no login used); the gated Hugging Face cards (gemma-3 family, Llama-4-Scout) were not read, so those five rows say so. (b) `json_schema` and `regex` response formats: a plain call and an enforcement call per model (a prompt whose natural answer lies outside the schema), checked against the schema by script (`captures/structured_summary.json`).
- **Still not checked:** reasoning replay on later turns, behaviour at the context limit, prompt-cache hits, and whether DeepInfra applies the maker's `generation_config` or its own defaults. No new cards were created.
- **Every behaviour result is n=1** on one trivial prompt (17 times 23). It shows what a setting does on an easy prompt, not on a real task.

## Summary table

| Model | Errors found in the card | Fixes made | Left unverified |
|---|---|---|---|
| `ByteDance/Seed-2.0-code` | Card shows only the first price tier; above 128K input the price doubles ($1 / $6). `json_object` is rejected (HTTP 400). | Tiered price and JSON-mode rows added. | reasoning replay, context-limit behaviour |
| `Qwen/Qwen2.5-72B-Instruct` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `Qwen/Qwen3-235B-A22B-Instruct-2507` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `Qwen/Qwen3-30B-A3B` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `Qwen/Qwen3-32B` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `Qwen/Qwen3-Coder-480B-A35B-Instruct-Turbo` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `Qwen/Qwen3-VL-30B-A3B-Instruct` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `Qwen/Qwen3.5-27B` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `Qwen/Qwen3.5-397B-A17B` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `Qwen/Qwen3.8-Flash` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `XiaomiMiMo/MiMo-V2.6-Flash` | `temperature` range 0 to 100 and default 0.7 come from the provider's older native schema; the chat endpoint accepts 0 to 2, default 1 (`temperature: 5` gave HTTP 422). Self-hosting section for `MiMo-V2.6-Flash-RL` and `MiMo-V2.5`; Core says `native_reasoning: unknown`. | Rows added: range resolved, hosted API is reasoning-capable and `none` disables it (n=1). Self-hosting text left, labelled as not describing the hosted API. | whether hosted = RL checkpoint |
| `XiaomiMiMo/MiMo-V2.6-Pro` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `deepseek-ai/DeepSeek-V3` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `deepseek-ai/DeepSeek-V4-Flash-0731` | Summary card filed as `V4.1-Flash-0731` while its id is `V4-Flash-0731`; V4.1-Flash model page pasted into it. | Renamed to match the id, fenced off the wrong page, fixed 3 links, API facts added. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `deepseek-ai/DeepSeek-V4-Pro` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `deepseek-ai/DeepSeek-V4.1-Flash` | Text says effort is 1 to 100; API section lists named values. | Named values confirmed on the hosted API (n=1); row added. No summary card exists for this model. | numeric effort values (1 to 100) |
| `google/gemma-3-12b-it` | `json_object` returned `{}` instead of the requested keys. | Row added. | n=1 only |
| `google/gemma-3-27b-it` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `google/gemma-3-4b-it` | Tool call came back with empty arguments (`{}`) though `location` is required. | Row added. | n=1 only |
| `google/gemma-4-26B-A4B-it` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `google/gemma-4-31B-it` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `google/gemma-4-31B-it-turbo` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `meta-llama/Llama-4-Scout-17B-16E-Instruct` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `nvidia/Nemotron-3-Nano-30B-A3B` | Deprecated since 2026-10-08 (still answered on 2026-12-03); not in `/v1/openai/models`. | Deprecated row added. | when it stops answering |
| `openai/gpt-oss-120b` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `openai/gpt-oss-20b` | No errors found in identity, context window or price; the card had no API facts section. | API facts table added; price refreshed where the card has a price block. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `zai-org/GLM-5.3` | No API facts; `none` leaks reasoning into `content`. | API facts added with the leak row. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `zai-org/GLM-5.3-Flash` | Price was at a 40% discount on 2026-12-02; the list now shows none. | Price block refreshed; `none` behaviour row added. | reasoning replay, context-limit behaviour, prompt-cache hits |
| `ByteDance/Seed-2.0-mini` | Not on the lists because it is deprecated (since 2026-11-26, no replacement); price is tiered ($0.10/$0.40 up to 128K, $0.20/$0.80 above). | Notice and tiered price added at the top of the card; page left as found. | whether it still answers (not probed) |

## Changes by card

1. **DeepSeek-V4-Flash-0731** (`DeepSeek-V4-Flash-0731 - DeepInfra.md`, was `DeepSeek-V4.1-Flash-0731 - DeepInfra.md`). Identity conflict: the file name and the Model Index said V4.1, the front matter said V4, and the live list has no `V4.1-Flash-0731` (it has `V4.1-Flash` and `V4.1-Flash-1017`). The pasted page in it was the V4.1-Flash page (552B parameters, effort 1 to 100). Renamed, correction note added, pasted page labelled as not this model, links fixed in the Model Index, `Application - DeepInfra Model Evaluation.md` and the GLM-5.3-Flash card. The page for this model is `DeepSeek-V4-Flash-0731.md`, which was already right. Evidence: `models-list-2026-12-03.json`. Tag: verified.
2. **All 30 text-generation cards:** API facts table added (see the card). Where a hand-written note says something the probes qualify (DeepSeek-V4-Flash-0731 "reasoning-tagged"; GLM-5.3-Flash "needs headroom"), the Owner's text was kept and a row added beside it.
3. **Prices:** the 62 summary cards were refreshed with `update_deepinfra_cards.py` against the 2026-12-03 list. GLM-5.3-Flash had a 40% discount on 2026-12-02 and none now. GLM-5.3 shows 37.5% off ($0.9 / $4 list, $0.5625 / $2.5 now). DeepSeek-V4.1-Flash 30% off, MiMo-V2.6-Pro 10% off.
4. **Seed-2.0-mini:** not on the live list; notice added.
5. **Context windows:** every summary card's `context_length` matches the live list (checked by script, no mismatches).

## Reasoning behaviour measured (n=1, trivial prompt)

| Model | Reasoning at default | What `reasoning_effort` did | `reasoning_tokens` in usage |
|---|---|---|---|
| `ByteDance/Seed-2.0-code` | on | reasoning is on at the default (67 reasoning tokens of 70); `none` turns it off (3 completion tokens); low 123, high 60. | yes |
| `Qwen/Qwen2.5-72B-Instruct` | none seen | no reasoning seen at any setting; `reasoning_effort` accepted and had no effect (3, 3, 3, 3 completion tokens for default, none, low, high). | no |
| `Qwen/Qwen3-235B-A22B-Instruct-2507` | none seen | no reasoning seen at any setting; `reasoning_effort` accepted and had no effect (4, 4, 4, 4 completion tokens for default, none, low, high). | no |
| `Qwen/Qwen3-30B-A3B` | on | reasoning is on at the default (not itemised reasoning tokens of 921); `none` turns it off (4 completion tokens); low 819, high 587. | no |
| `Qwen/Qwen3-32B` | on | reasoning is on at the default (not itemised reasoning tokens of 1216); `none` turns it off (4 completion tokens); low 472, high 519. | no |
| `Qwen/Qwen3-Coder-480B-A35B-Instruct-Turbo` | none seen | no reasoning seen at any setting; `reasoning_effort` accepted and had no effect (4, 4, 4, 4 completion tokens for default, none, low, high). | no |
| `Qwen/Qwen3-VL-30B-A3B-Instruct` | none seen | no reasoning seen at any setting; `reasoning_effort` accepted and had no effect (4, 4, 4, 4 completion tokens for default, none, low, high). | no |
| `Qwen/Qwen3.5-27B` | on | `none` switches reasoning off (0 of 4); `low` and `high` used more than the default (260, 285 vs 230). | yes |
| `Qwen/Qwen3.5-397B-A17B` | on | `none` switches reasoning off (0 of 4 tokens); `low` and `high` did not reduce it (460, 420 vs 425 at default). | yes |
| `Qwen/Qwen3.8-Flash` | on | reasoning is on at the default (44 reasoning tokens of 50); `none` turns it off (3 completion tokens); low 26, high 49. | yes |
| `XiaomiMiMo/MiMo-V2.6-Flash` | on | reasoning is on at the default (12 reasoning tokens of 17); `none` turns it off (4 completion tokens); low 9, high 17. | yes |
| `XiaomiMiMo/MiMo-V2.6-Pro` | on | reasoning is on at the default (11 reasoning tokens of 17); `none` turns it off (4 completion tokens); low 17, high 41. | yes |
| `deepseek-ai/DeepSeek-V3` | none seen | no reasoning seen at any setting; `reasoning_effort` accepted and had no effect (2, 2, 2, 2 completion tokens for default, none, low, high). | no |
| `deepseek-ai/DeepSeek-V4-Flash-0731` | off | reasoning is off at the default and at `none` (2, 2 completion tokens); `low` (75) and `high` (46) turn it on. | yes |
| `deepseek-ai/DeepSeek-V4-Pro` | off | reasoning is off at the default and at `none` (2, 2 completion tokens); `low` (69) and `high` (133) turn it on. | yes |
| `deepseek-ai/DeepSeek-V4.1-Flash` | off | reasoning is off at the default and at `none` (2, 2 completion tokens); `low` (21) and `high` (20) turn it on. | yes |
| `google/gemma-3-12b-it` | none seen | no reasoning seen at any setting; `reasoning_effort` accepted and had no effect (4, 4, 4, 4 completion tokens for default, none, low, high). | no |
| `google/gemma-3-27b-it` | none seen | no reasoning seen at any setting; `reasoning_effort` accepted and had no effect (5, 4, 5, 5 completion tokens for default, none, low, high). | no |
| `google/gemma-3-4b-it` | none seen | no reasoning seen at any setting; `reasoning_effort` accepted and had no effect (5, 5, 5, 5 completion tokens for default, none, low, high). | no |
| `google/gemma-4-26B-A4B-it` | off | reasoning is off at the default and at `none` (4, 4 completion tokens); `low` (133) and `high` (128) turn it on. | yes |
| `google/gemma-4-31B-it` | off | reasoning is off at the default and at `none` (4, 4 completion tokens); `low` (146) and `high` (83) turn it on. | yes |
| `google/gemma-4-31B-it-turbo` | off | reasoning is off at the default and at `none` (4, 4 completion tokens); `low` (161) and `high` (215) turn it on. | no |
| `meta-llama/Llama-4-Scout-17B-16E-Instruct` | none seen | no reasoning seen at any setting; `reasoning_effort` accepted and had no effect (2, 2, 2, 2 completion tokens for default, none, low, high). | no |
| `nvidia/Nemotron-3-Nano-30B-A3B` | off | reasoning is off at the default and at `none` (4, 4 completion tokens); `low` (296) and `high` (220) turn it on. | no |
| `openai/gpt-oss-120b` | on | accepts `none` (HTTP 200) but `usage` reports no reasoning tokens, so the effect cannot be read; completion tokens default 77, none 21, low 22, high 92. | no |
| `openai/gpt-oss-20b` | on | accepts `none` (HTTP 200) with no visible effect (17, 20, 36, 88 completion tokens for default, none, low, high); reasoning tokens not reported. | no |
| `zai-org/GLM-5.3` | on | none returns reasoning text inside `content` (reasoning tokens read 0). Use default or low; do not set `none`. | yes |
| `zai-org/GLM-5.3-Flash` | on | `none` does not fully disable reasoning (3 of 6 tokens still reasoning); the provider does not tag it can-disable-reasoning. | yes |

## Card versus Core/adapter disagreements

Read-only. Line numbers are in `D:\Librarian_V2\src\resource_librarian`.

1. **Output budget.** `agent_runtime.py:243` defaults `output_budget` to 4096 and `openai_chat.py:66` renders `max_tokens=4096`. Qwen3-32B used 1,216 tokens and Qwen3-30B-A3B 921 on a 3-character answer at the default setting, so a small budget can be spent before the answer starts. Neither has a `reasoning_reserve` dialect: `core.json:244` (Qwen3-32B) has none, and Qwen3-30B-A3B has no record at all. Tag: verified (n=1) for the token counts; whether it truncates real tasks is unmeasured.
2. **Dialect missing for reasoning models.** `reasoning_reserve` (`model_invocation.py:921-924`, 1,024 tokens at `:270`) exists only for `openai/gpt-oss-120b` (`core.json:222`) and `Qwen/Qwen3.5-397B-A17B` (`core.json:286`). Reasoning was measured on MiMo-V2.6-Flash (`core.json:75`), MiMo-V2.6-Pro, DeepSeek-V4.1-Flash (`:96`) when effort is raised, DeepSeek-V4-Flash-0731 (`:117`), GLM-5.3-Flash (`:138`), GLM-5.3, Seed-2.0-code (`:180`), Qwen3-32B (`:244`), Nemotron (`:265`), Qwen3.5-27B, Qwen3.8-Flash, gemma-4 models. All have `native_reasoning: unknown` or no record. Tag: verified (n=1).
3. **`native_reasoning` for MiMo-V2.6-Flash** is `unknown` (`core.json:75`); the hosted API returns `reasoning_content` and honours `none`. Tag: verified (n=1).
4. **`native_reasoning: false` for Qwen3-Coder** (`core.json:159`) agrees with the probes and the provider's `non-reasoning` tag.
5. **GLM-5.3 and `reasoning_effort: none`.** `providers.py:758-774` lets a config set `[reasoning.models]` per model. Setting `none` for `zai-org/GLM-5.3` would put the model's working in `content` (probe), and the adapter would treat that text as the answer. Do not set it.
6. **Reasoning tokens missing from usage.** `providers.py:143-150` reads `reasoning_tokens` from usage. gpt-oss-20b/120b, Qwen3-32B, Qwen3-30B-A3B, Nemotron and gemma-4-31B-it-turbo return none, so anything that derives reasoning share from it will read zero for them. Tag: verified (n=1); what the Core does with the zero was not traced.
7. **Reasoning text is kept only with tool calls.** `openai_chat.py:142-148` returns `reasoning_content` only when the reply has tool calls; `openai_chat.py:47-51` replays it. Whether any of these models need it replayed was not tested. Tag: unverified.
8. **Effort values.** `providers.py:747` lists the same seven values the provider documents. `none`, `low`, `high` returned HTTP 200 on every probed model; `minimal`, `medium`, `xhigh`, `max` were not tried.
9. **Output budget against published maximum output.** `agent_runtime.py:321` clamps a profile's `output_budget` to 200,000, but some models publish a lower maximum output: Qwen3-32B 16,384, gemma-4-31B-it-turbo 16,384, Qwen3-Coder 65,536, Qwen3.5 81,920. A budget above the published maximum may be refused or truncated; not tested. Tag: verified (published) for the limits, unverified for the effect.
10. **`reasoning: {enabled: false}` does not help GLM-5.3.** It leaked the working into `content` just as `reasoning_effort: none` did.
11. **JSON mode and `json_schema`.** `core.json:186` records `structured_output: false` for Seed-2.0-code; the live API rejects both `json_object` and `json_schema` for it (HTTP 400), which agrees. Every other probed model accepted `json_object`; gemma-3-12b-it returned `{}`. The other 13 records (3 of them wildcards; `structured_output` at `core.json:18, 39, 60, 81, 102, 123, 144, 165, 207, 228, 250, 271, 292`) say `unknown`, although `json_schema` was accepted and enforced on all 27 other models (the Qwen3.5-397B result needed `reasoning_effort: none` to be readable). Tag: verified (n=2). Whether to set them to `true` is the Owner's call; it is a gap, not a contradiction.
12. **Docs versus measurement.** `docs/chat_reasoning.md` calls `high` the default for reasoning models and lists DeepSeek-V4-Flash-0731 first; the default produced no reasoning on a trivial prompt (n=1).
13. **Deprecated models.** Seed-2.0-mini (2026-11-26) and Nemotron-3-Nano-30B-A3B (2026-10-08) are deprecated on the per-model endpoint. The Core has a Nemotron record (`core.json:265`) and `deepinfra.json` may still offer it; I did not check the picker.
14. **GLM-5.3 picker price.** An earlier note records the picker showing $0.45 / $2, which matches neither the list ($0.9 / $4) nor the discount ($0.5625 / $2.5). I did not read the picker code in this pass. Tag: unverified.
15. **`regex` is not a usable constraint for most models.** The published chat schema lists a regex response format, but the gateway's validator for 17 of 28 models accepts only `text`, `json_object`, `json_schema` and `structural_tag` (HTTP 400). It was accepted and enforced on 6 (Qwen2.5-72B, MiMo-V2.6-Flash, DeepSeek-V3, V4-Flash-0731, V4.1-Flash, GLM-5.3-Flash), accepted but returned an empty reply on gpt-oss-120b and gpt-oss-20b (6 completion tokens, no content), and failed with HTTP 500 on Seed-2.0-code and Qwen3.8-Flash. A harness that sends `regex` must treat HTTP 200 with empty content as a failure. Tag: verified (n=2).

## Settings the harness must send per model

Machine-readable in `settings.json`. In short:
- Always set `max_tokens` explicitly; unset was accepted by every model, but reasoning counts against it.
- Reasoning on by default (Qwen3-32B, Qwen3-30B-A3B, Qwen3.5-27B, Qwen3.5-397B, Seed-2.0-code, MiMo-V2.6-Flash and Pro, GLM-5.3, GLM-5.3-Flash, Qwen3.8-Flash): either send `reasoning_effort: none` where it works, or add reasoning headroom. For these, `settings.json` recommends 2,048 tokens of headroom; that figure is **plausible**, not measured on hard prompts.
- Reasoning off by default, on with `low` or `high` (DeepSeek-V4.1-Flash, V4-Flash-0731, V4-Pro, Nemotron, gemma-4 family): leave unset for cheap runs; budget headroom only if you raise the effort.
- No reasoning (Qwen3-Coder, DeepSeek-V3, Llama-4-Scout, Qwen2.5-72B, Qwen3-235B-Instruct, Qwen3-VL, gemma-3 family): `reasoning_effort` is accepted and ignored; omit it.
- Special cases: GLM-5.3 (never `none`), GLM-5.3-Flash (`none` only partly disables), gpt-oss (effect of `none` unreadable).
- Sampling: API defaults are `temperature` 1 (range 0 to 2), `top_p` 1 and `top_k` 0 for every model; `temperature` above 2 is refused (HTTP 422). The makers publish different values, summarised below and in each card's "Model-maker's sampling advice" row and `settings.json` (`makers_sampling_advice`). Whether DeepInfra applies the maker's `generation_config` when a request omits these fields is untested, so the harness should send the values it wants.
  - Qwen3 and Qwen3.5 families: thinking `temperature` 0.6 and `top_p` 0.95 with `top_k` 20 (Qwen3.5-27B general tasks: 1.0 with `presence_penalty` 1.5); non-thinking 0.7, 0.8, 20. Qwen3-30B-A3B and Qwen3-32B: "do not use greedy decoding". Qwen3-235B-Instruct-2507: 0.7 / 0.8 / 20.
  - MiMo-V2.6-Flash and Pro: 1.0 / 0.95. DeepSeek-V4-Flash-0731: 1.0 with `top_p` 0.95 for agentic use, 1.0 otherwise; V4-Pro 1.0 / 1.0; V4.1-Flash 1.0 with 0.95 or 1.0. Gemma-4: 1.0 / 0.95 / `top_k` 64. GLM-5.3 and Flash: the maker's `generation_config` has 1.0 / 0.95. Nemotron: 1.0 / 1.0 for reasoning, 0.6 / 0.95 for tool calling.
  - No advice found: gpt-oss (nothing published), DeepSeek-V3, Qwen3.8-Flash, Seed-2.0-code. Not read (gated card): gemma-3 family, Llama-4-Scout. Qwen3-Coder, gemma-4-31B-it-turbo and Nemotron carry advice taken from a sibling card, tagged plausible.
- `max_tokens` unset is accepted by every model and means the smaller of (context minus input) and 65,536. Qwen3.5-397B spent about 1,400 tokens on "Say hello in three words" at the default, so leave it unset only with `reasoning_effort: none`.
- Tool calls: all 28 models returned a standard `tool_calls` reply; gemma-3-4b-it sent empty arguments. JSON mode: all accept `json_object` except Seed-2.0-code (HTTP 400); gemma-3-12b-it returned `{}`.
- Structured output: `json_schema` (`response_format` with `type` `json_schema` and `json_schema` holding `name` and `schema`) is accepted and enforced by 27 of 28 models; Seed-2.0-code refuses it (HTTP 400). Give Qwen3.5-397B `reasoning_effort: none` or a large budget when you use it: at `low` it spent 3,000 tokens on reasoning and returned nothing (tested at 3,000, n=1). `regex` works only on 6 models (see item 15); do not use it as a general constraint.
- Streaming works on the 9 models tried; usage arrives in a final chunk with `stream_options.include_usage`.
- Rate limit: 200 concurrent requests per model; HTTP 429 `Rate limited` can also occur on busy models below that (docs/account_rate-limits.md).

## Models to leave out of the first harness run

- `ByteDance/Seed-2.0-mini`: deprecated since 2026-11-26 and off the lists.
- `nvidia/Nemotron-3-Nano-30B-A3B`: deprecated since 2026-10-08; it still answered, but may stop.
- `deepseek-ai/DeepSeek-V4.1-Flash-0731`: does not exist; the intended model is `V4-Flash-0731` or `V4.1-Flash` / `V4.1-Flash-1017`.
- `Qwen/Qwen3.8-Flash`: rate-limited (HTTP 429) on several calls across three rounds, and it has no `regex` support; keep it, but run with retries.

## Open questions for the Owner

1. Should I add summary cards for models that have only a raw page paste (MiMo-V2.6-Pro, GLM-5.3, Qwen3.5-397B, DeepSeek-V4.1-Flash, V4-Pro) and for `V4.1-Flash-1017`? Recommend yes, after the page pass.
2. Should the `structured_output` field in `core.json` be set to `true` for the 27 models where `json_schema` was accepted and enforced (not Seed-2.0-code)? **Done on the Owner's word (2026-12-03):** set to `true` on 10 records (every model record except Seed-2.0-code, which stays `false`; the 3 wildcards stay `unknown`), with `+json-schema-probe-2026-12-03` appended to each `source_revision`. `regex` is not claimed. Effect: for these models the Clerk now treats a `response_format` rejection as drift and raises instead of retrying without the schema (`model_invocation.py:775-777`, `clerk.py:1412-1415`). Each edited record's fingerprint changed. `tests/test_model_invocation.py` had a test that set MiMo's field to `true` to force a fingerprint change; it now sets `false`. Not committed.
3. Should the single-prompt probes be repeated on a representative task before dialect or budget changes? Recommend yes, three prompts per model.
4. Retire the `Seed-2.0-mini` card from lists? Recommend mark stale (done) and drop from the harness.
5. Merge: the branch includes the 62-card price refresh and the rename. Recommend merging after review of the DeepSeek rename.

## Spend

358 calls, 13,600 prompt and 28,317 completion tokens, about **$0.068** (estimated from list prices, before discounts, so a slight over-estimate). Budget was $5. No key was printed, logged or written.

## Speculation (kept apart)

- The 1,216-token cost on Qwen3-32B may reflect a hidden chain of thought that usage does not itemise; I did not read it.
- Qwen3.5's `low` costing more than the default may be noise at n=1.
- GLM-5.3's `none` leak may come from the serving template ignoring the disable flag; cause not investigated.
