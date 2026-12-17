# Owner decisions for the 2.9.x campaign

The Owner adopted the seven-rank documentation hierarchy subject to clause review. Source Log is retired and non-blocking. Doctor remains the display name for the persisted repair slot. R6 stays off. N3 retains conservative shared untagged liability. Evidence reading stays audited-only. Geo browses attached project folders only. Both live runtime repoints wait for GA-18. GA-16 tries verified read-only doc-graph first, then a dedicated fixture.

Six sustained successes control V3: REX-07 three times, LH-2 dossier/template/restart once, LH-3 completed two-file ticket once and GA-08 independent re-entry once. This supersedes the broader five per sustained family. Short Development needs five consecutive passes. Keep model selection configurable. Review final verdicts against source conditions; check code facts before delivery.

The Owner subsequently authorized continuing through the checkpoints on the implementation branch and pushing that branch without merging. Work through the offline gates remains zero-spend. The Owner also authorized the proposed $1.83 r3 acceptance tranche, subject to the plan's offline prerequisites, per-workstream caps, reserve and liability reconciliation. Production signing still requires the Owner's signing credential and the actual final frozen build. Preserve the original checkpoint evidence and record the later authorization as a superseding decision.

## Earlier Parallax findings

| ID | Baseline witness | Disposition |
|---|---|---|
| D16 | ui/src/main.ts:1263; tests/test_phase4_runtime_polish.py:202 | Retain retry flag and prompt-reuse coverage. |
| D21 | ui/src/chat.ts:439,454 | Retain toolTarget(args) and effect-aware summaries. WS7 checks changed argument shapes. |
| D30 | ui/src/chat.ts:290,478,490 | Retain pending-permission working indicator control. WS7 checks visible transitions if affected. |
| D1 #2 | providers.py:916,942; tests/test_deepinfra_api.py:299 | Endpoint observation and allocation clamping exist. The cited test injects a tokenizer limit. WS7 replays the lower-than-card HTTP 400 through to the next allocation. |

## 13 December 2026: campaign decision update

The Owner approved a total $6.00 ceiling for the fresh r3 campaign, including qualification, acceptance, retries and uncertain liabilities, with the $1.50 DeepInfra reserve retained outside that ceiling. The allocation and stop conditions are those in the final consolidation plan. This supersedes the earlier $1.83 tranche; do not transfer sub-caps automatically.

Build Geo 0.3.2 in an isolated G:/Librarian-work environment to qualify the 2.9.x compatibility range. Preserve Geo main, the existing shared Geo runtime and live library configurations. Continue the implementation branch without merging; production signing, final master update, tagging and live-library operations remain separate Owner actions.

Hosted Core CI run 49024479814 passed all eight jobs for e1568a4588a6614a02a95f636d5a750600b7cf75. This result does not include subsequent uncommitted edits or prove live acceptance. The older OWNER-CP1 digest refers to earlier bytes and must not be used as a current authority digest.

## 15 December 2026: audit remediation & architecture ruling

Owner review, 16 December 2026: confirmed as written except the DeepInfra reserve, corrected below to `$3.00`.

- **Three-layer architecture (strictly preserved):**
  - **Tier 0 (External Agents / Overseers):** Any external agent not deployed by Librarian Core connecting via MCP across any provider/application (3–4+ external clients); requires zero API keys inside Core and acts as contextual Task Lead without pinned models.
  - **Tiers 1–3 (In-App Harness Models):** Selectable, unpinned in-app roles (`lead`, `scribe`, `clerk`, `research_helper`, `oracle`, `repair` [display: Doctor, `R6` off]). Owners and commissioned Tier 0 agents may select, swap, or fail over models dynamically without vendor/model lock-in.
  - **Service-Type Models (`AM-01`):** Non-chat `ocr`, `tts`, `stt`, `embeddings`, and media/review services metered and configured independently of chat roles.
- **Provider-neutral release verification (Option 1B):** Neither `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, nor any hardcoded `openai`/`anthropic`/`deepinfra` 5×L3 bundled `release-leads.json` record is a V3.0 release gate. `scripts/verify-release.ps1` retains fail-closed CMS signature (`$cms.CheckSignature($false)`), artifact SHA-256, lock/wheelhouse, and hashed `release-leads.json` envelope/schema verification (`optional_not_bundled` / `development_template` / `stable` allowed; any `verified_release` entry is still validated strictly).
- **Campaign budget authority (`v3-gate2-r3`):** **`$6.00` is the expected working target** for the full `r3` acceptance campaign and **`$15.00` is the hard total safety ceiling** (never exceed without re-approval), with a **`$3.00` DeepInfra balance reserve kept outside campaign spend** (Owner correction, 16 December 2026: raised from `$1.50`). No `$1.40` OpenAI/Anthropic allocation is reserved or locked; per-family estimates are monitoring benchmarks rather than rigid auto-abort sub-caps. Local atomic pre-dispatch reservations, unpriced-model refusal, and runaway-defect stop rails remain enforced.
- **Host trust store boundary:** Mutating live Windows `Cert:\CurrentUser\Root` or `Cert:\CurrentUser\My` during signing rehearsals is strictly prohibited; positive OS chain-trust remains an Owner-credential step at final release signing.

## 17 December 2026: r3 ceiling raised to $20

Asked whether to stay within `$15` (LH-2 and the short families only) or raise the ceiling so REX-07 could run again as well, the Owner answered: "push to $20 if you need too". **The r3 hard ceiling is now `$20.00`.** The `$6.00` target and the `$3.00` DeepInfra reserve outside campaign spend are unchanged. Spend past `$20.00` needs a new approval. Committed spend at the time of the decision: `$11.23`.

## 17 December 2026: 3.0.0 accepted with the measured Lead shortfalls (F-R3-30)

The question put to the Owner: accept 3.0.0 on the final candidate b302 with the measured Lead-model rates under strict grading, or hold it for a change of Lead or review. Those rates are:
- REX-07: one strict pass in seven V4-Pro runs;
- LH-2: not met;
- chat: 5/8;
- research: 6/13.

The Owner answered "Accept, I'll sign". **3.0.0 is accepted.** The Lead shortfalls stay recorded as measured, under F-R3-30; they are not counted as passed. The Owner signs build-302 with their own certificate. Tagging, the trunk, the bundles and the library installs follow the signature check.

## 17 December 2026: 3.0.0 released unsigned for now

The Owner attempted to sign build-302. The certificates in the Owner's personal store are device and account certificates; none carries the Code Signing usage. So there is no code-signing certificate yet.

Asked whether to sign with a self-signed certificate, buy one, or tag now, the Owner chose to skip signing for now. 3.0.0 is finished without it:
- master is fast-forwarded;
- `v3.0.0` is tagged on the built commit;
- copies are archived to E:;
- the build is installed on the libraries;
- the release is recorded as "unsigned: no certificate yet".

The release manifest's per-file SHA-256 records still detect tampering. **GA-24, stable signature verification, stays open** until a code-signing certificate exists. Signing build-302 later needs no rebuild.
