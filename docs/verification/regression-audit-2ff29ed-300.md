# Regression audit for 3.0.0: `2ff29ed` (master) → `9e096c2` (branch head before the version bump)

Run on 17 Dec 2026 with `scripts/regression_audit.py`. Both inventories used detached worktrees (`inventory`, run with `-I`), then `compare` and `deletions`. The freeze commit adds only the 3.0.0 version bump and release docs on top of `9e096c2`. Its one standard-file change, `release_leads.json`, is listed below.

**Inventory:** tools 229 → 237 (8 added, none removed); modules 208 → 212; routes 125 → 136; rules 119 → 129. Nothing was lost.

## The 18 differences

| Difference | Change | Commit (finding) |
|---|---|---|
| `standard/manifest.schema.json` | Process-mandate declarations and invocation bounds added. | badcf6b (mandate checks) |
| `standard/phases.yaml` | Project-evidence and rung tools offered. A thread can draft a workflow from its trace. | fde193b, 3cfc7dc (GA-08 ladder), 67eaf63 (F-R3-21, fix 51) |
| `standard/release_leads.json` | Release version. | version bumps 2.9.5 → 2.9.9 → 3.0.0 |
| `agent_runtime.DEFAULT_PROFILES` | Oracle `output_budget` 4096 → 8192. A raise, not a loss. | 9703736 (F-R3-9) |
| `agent_runtime.FOLDER_INTAKE` | Added: `compare_project_components`, `compare_repository_to_project`, `extract_plan`, `run_sprint`, `verify_project_evidence`. | fde193b, 1c622c7, 0453007 |
| `agent_runtime.WORK_INTAKE` | Added: `work_cancel`, `work_update`. | 0453007 (Work reconciliation, F-B4-52) |
| `agent_runtime.MAX_BUNDLE_TOOLS` | 56 → 62, so Work intake no longer clips the library status tools. | 8c01abb, fde193b |
| `broker.RUN_TOOLS`, `closure._EXECUTE`, `loop.UPKEEP_TOOLS` | Added: `run_sprint`. | 1c622c7 |
| `commissions.DECISIONS` | Added: `select_work_route`. | 0523fb1 (qualified route selection inside a Work commission) |
| `evidence.KINDS` | Added: `repository_analysis`. | 3cfc7dc (repository intelligence) |
| `loop.PHASE_TOOL_HINTS` | The scholarly-search hint also matches `search_documents`. | fbcd7e0 (WS5/GA-16) |
| `loop.BASE` | Wording added: mark prevalence claims; keep measured ranges. | d0f9a3d (F-R3-30, fix 63) |
| `intake.GITHUB` | Accepts `github.com/owner/repo` without a scheme. | 293c1e9 (F-R3-32, fix 65) |
| `rules._RULES` | Added: `ATTACHMENT_NOT_FOUND`, `CANDIDATE_OTHER_BRIEF`, `CODE_ENTITY_NOT_OBSERVED`, `CODE_ENTITY_QUOTE_REQUIRED`, `CODE_ENTITY_STALE`, `DETACH_PLAN_STALE`, `RESEARCH_VERDICT_HELD`, `TRIMMED_TEXT_REWRITTEN`, `VAULT_IN_USE`, `WORK_ARTIFACT_ACCESS`. None removed. | e.g. 645e90f (`VAULT_IN_USE`, `DETACH_PLAN_STALE`), 7b0f52d (`RESEARCH_VERDICT_HELD`), 54ec78a (`TRIMMED_TEXT_REWRITTEN`, fix 59) |
| `work_context.SETTINGS` | `assembler_version` raised. | 05068db (contiguous source pages) |

## Test deletions

No test file was deleted. Each removed function or assertion was replaced by a stricter one:

| Test | Change | Commit |
|---|---|---|
| `test_mcp_work.py` | The `work_contract` schema assertion kept, plus paging checks. | 93377fb |
| `test_offering_view.py` | "no staged offering" → "person declined", which is what the refusal now names. | e0607b8 (F-R3-14, fix 43) |
| `test_phase_declaration.py` | The map bundle for `suggest` now also requires the project-evidence tools. | 60aefa3 |
| `test_sessions.py` | The code-entity candidate test was replaced by `test_unobserved_code_entity_handles_are_refused_as_candidates`. | 7bc6c40 |
| `test_storage_quick_wins.py` | Incremental save asserts zero re-parses, plus a new out-of-band edit case. | 60aefa3 |
| Added skips | Platform or host guards only: symlinks, Windows-only identities, no Chromium, no Geo doc-graph. | — |

## Doc lines removed

The 47 removed doc lines are in these files:
- `architecture-contracts.md`
- `model-invocation-architecture.md`
- `policy/agent-roles-and-authority.md`
- `policy/composition.md`
- `release/v3.0-scope.md`
- `terminology.md`

The removals came from the 2.9.1 policy and clause reconciliation (c35be00, 00806c9, abf1f68; event `POLICY-CLAUSE-REVIEW-291`), PRE-06 (1f6f9f8) and the 15–16 Dec Owner rulings (0299d8d). Each was reviewed in its own record.

## Other checks

The adapters diff against `43dea1ef` (`src/resource_librarian/adapters/`) is empty.

## After the freeze: fix 66 (ca28954)

Fix 66 is one code commit after the freeze. It rewrites the `staging_decide` card text, which now says what the batch reads, and aligns the starter guide with it.

The audit is otherwise unchanged:
- no constant, tool, route or rule changed;
- no test was removed (one was added);
- the `staging_decide` fingerprint was refreshed (source hash only);
- the full suite ran: 3,965 passed.

## After the freeze: fix 67 (acbfa3f)

Fix 67 adds the constant `quality.REPOSITORY_NEXT`, which is the repository verdict's next-step text. The other verdicts keep `USABLE_NEXT`.

- No tool, route or rule changed.
- The B7 test was narrowed to the non-repository verdicts, and the repository verdict got its own stricter assertion.
- One test was added.
- Full suite: 3,966 passed.
