# Native code intelligence vs the external toolchain (PRE-02)

Recorded 16 December 2026. The Owner treats code intelligence as central to Core (repository scanning and ingestion, workflows, context passing), and Core must not depend on an external Aletheia/ToolSet folder. Core's code intelligence is the toolchain's ancestor and successor, not its client. This maps each toolchain capability (`D:\Aletheia_project\DEV_TOOLS\ToolSet\aletheia_toolchain`, read only) to native Core code. Geo-Grapher is additive and is not counted as Core.

| Toolchain capability | Native Core | Status |
|---|---|---|
| File map and manifest (`create_file_map_v3`, `manifest_doctor`) | `project_scan` pinned snapshots (revision, hashes, dirty state), `list_files`, `project_map` paging | Covered |
| Semantic slicer bundle: deterministic hashing, syntax validation, safe traversal, polyglot symbols (`semantic_slicer_v7.0`) | `repository_analysis.py` (AST/TS symbols, transitive closure, SCCs, dependency-first packing), context manifests (contract 4: revision, `original_sha256`, omission, paging), `read_project`, code-view path guards | Covered, except as a single exportable bundle file |
| Redaction of shared evidence | Credential exclusion and bounded output checks; keys never enter prompts | Covered for agent context; no redacted export file |
| Bundle staleness (`bundle_diff_auditor`) | `freshness_check`, scan identity vs working tree (dirty state, HEAD-drift check at implement, FND-29) | Covered |
| Architecture rules (`architecture_validator`) | Ingestion ladder rungs (design patterns, what breaks), DIK records; rule evaluation over a codebase exists in Geo-Grapher (`check_architecture`), not in Core | Partial: no native rule evaluator |
| Gate verdicts (`pipeline_gatekeeper`) | Process manifests, `admit_contract`, phase gates, work-ticket preparation and approval | Covered by Core's own gates |
| Command linting (`tool_command_linter`) | Registry schemas, Broker Deny/Plan/Ask, argument validation before dispatch | Covered |
| Runtime evidence (`runtime_packager`, `runtime_slice_correlator`, `runtime_end_watcher`, `oom_forensics_reporter`) | None | Not Core scope: development-machine forensics |
| Notebook and workspace packaging (`notebook_packager_v3.1`, `workspace_packager_v2.4`) | Work-ticket context packets (native `dispatch_plan` packets) for agents inside Core | Partial: no self-contained export for an outside model or notebook |
| Retrieval tiers and vectors (`code_intelligence/`) | Index, embeddings service, desk, lenses | Covered |

**Result:** Core covers the toolchain's role for its own agents. Two gaps are left, and both are product choices rather than defects:
1. **A compiled snapshot export.** This is one self-contained, hashed, optionally redacted file of a project (map, symbols, closure, selected sources) that an outside model or notebook can take away. Everything needed to build it exists natively (`project_scan`, `repository_analysis`, context manifests). Waiting on the Owner (tracker PRE-02).
2. **Native architecture-rule evaluation.** Geo-Grapher has it. Core would need its own only if architecture checks must work without Geo. Not raised as a V3 requirement.
