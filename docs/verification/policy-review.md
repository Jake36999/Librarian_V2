# Policy reconciliation for Owner review

| Clause or group | Disposition | Supporting and conflicting evidence |
|---|---|---|
| Seven authority ranks (`docs/policy/README.md`) | Retain | Release policy index lines 5–18; current Owner adopted the hierarchy. Derived catalog placement cannot independently settle a disputed rule. |
| Three tier senses + layer/audit distinction (`agent-roles-and-authority.md#5-18`) | Retain | Agent tier (0–3), registry tier (`consult`/`contribute`/`curate`), trust tier (`gold`/`silver`/`bronze`), process layer (`L0–L3`), and Tier A/B audit remain strictly distinct. |
| Role hierarchy & contextual task lead (`agent-roles-and-authority.md#19-44`, `#55-75`) | Retain | `Tier 0 Overseer` -> `Tier 1 Lead` -> `Tier 2 Scribe` -> `Tier 3 Clerk`; each agent finishes its own assigned work without speaking for reserved person decisions. |
| Core scripted vs agent semantic ownership (`agent-roles-and-authority.md#45-54`) | Retain | Scripted parsing, hashes, counters, stored permissions, and dispatch stay Core-owned; semantic interpretation/proposals belong to agents. |
| Review separation & attestation (`agent-roles-and-authority.md#76-119`) | Retain (clarified) | Worker, Oracle, and Doctor contexts/assignments stay separate; `WorkService` and `repair.py` enforce durable work/fault tickets (`R6` disabled); explicit `attested_by` names actor vs person. |
| Role model assignment & untrusted no-tier0 high risk (`#120-169`) | Retain | Say *assign*, never *bind* in prose/UI (`RoleRouteBinding` retained as code identifier); un-overseen high-risk acts stay on Owner agenda; connected-folder revisions bind content. |
| Process layers, contextual task lead and service decomposition (`composition.md#1-20`) | Revise | Owner clarifications 2026-12-11: retain rules 1–17 qualified by task and manifest; service decomposition is acyclic and traceable; complete `action -> workflow -> pipeline -> sprint` runtime is mandatory for `V3.0.0`. |
| Sprint as planning-only (`composition.md` Nov prose) | Supersede | `workflows.py` + registered `run_sprint` implement executable rank 3 sprint composition and commission bounds. |
| Permission envelope, mounts, promotion and mandate adjudication (`composition.md#22-48`) | Retain | Manifest pinning, never-understate side effects, shown-only compensation, repertoire promotion by Owner, and Oracle scope adjudication before unpredicted outside-envelope calls. |
| Folder classification & stored-card cleanup separation (`folder-classification.md`) | Revise | Homogeneous subtrees roll up to highest unambiguous parent; excluded files/symlinks/hygiene stay metadata; stored-card cleanup dry-run percentages reflect stored backlog and preserve accepted cards + quarantine manifests. |
| Standalone ownership and V1/V2 retirement gate (`system-architecture-and-release.md`) | Retain | Core, Geo-Grapher, and Digital Studio remain standalone apps without `DEV_TOOLS/ToolSet`; V3 requires native dependency closure, bottom-up repo-to-offering ladder, full composition, shared handoffs, and version-tag/metadata parity. |
| Model assignment snapshot / stale STT & glossary build state (`terminology.md`, `model-invocation-architecture.md`) | Retire as policy / Fix prose | `RoleRouteBinding` snapshot dates stay provenance, not standing model policy; stale `until a real service contract exists` STT prose updated to reflect implemented `stt.py`/`review_router.py`; `terminology.md` holds definitions without benchmark build grades (`SP-09`, `RM-01`). |
| Release-archive navigation links (5 preserved references) | Retain | Preserved verbatim once in `composition.md`, once in `agent-roles-and-authority.md`, and three times in `terminology.md` pointing to `diagram-workflows.md` via `ARCHIVED.md`. |

## Fourteen-Clause Development-Harness Profile Crosswalk (`docs/development-agent-harness.md`)

Evaluated against `PROPOSAL_COMPONENT_CROSSWALK.json` (`DEV-01`..`DEV-14`) without adopting the full hardened container/network profile wholesale (`RM-04`):

| Clause | Disposition | Core Component Witnesses | Retained Boundary / Unadopted Profile |
|---|---|---|---|
| `DEV-01` Workspace identity | Component partial; profile not adopted | `work_context.py`, `work_service.py`, `docs/work-tickets.md` | Native repo/base/dirty-state binding and isolated candidate worktrees exist; multi-repo hardened profile not certified. |
| `DEV-02` Bounded authority | Component partial; profile not adopted | `commissions.py`, `broker.py`, `manifests.py` | Commissions bind caller/library/process/inputs/expiry/steps/spend; full network/destination capability sandbox not adopted. |
| `DEV-03` Complete isolation | Component partial; profile not adopted | `development/`, `sandbox.py`, `mcp_server.py` | Import-path and worktree discipline exist (`REX-12`); a git worktree is not OS containerization. |
| `DEV-04` Network & secrets | Component partial; profile not adopted | `keys.py`, `credentials.py`, `providers.py` | Provider secrets never enter vaults; full default-deny DNS/IPv6/metadata egress firewall qualification is out of Core V3 scope. |
| `DEV-05` Environment reproducibility | Component partial; profile not adopted | `build_identity.py`, `requirements*.txt`, `scripts/make_sbom.py` | Hash-locked build/dev deps and build stamps exist; container image attestation profile is separate. |
| `DEV-06` Resource & process control | Component partial; profile not adopted | `work_service.py`, `coordination.py`, `app.py` | Cancellation, lease takeover, and step/spend bounds exist (`BRANCH-OPERATIONAL-MATRIX-450`); arbitrary OS cgroup/descendant quotas stay separate. |
| `DEV-07` Capable editing interface | Component partial; profile not adopted | `tools/sessions.py`, `repository_analysis.py`, `notes.py` | Bounded file/project reads and hash-checked writes exist; full general IDE/shell agent profile not adopted. |
| `DEV-08` Trustworthy validation | Component partial; profile not adopted | `work_service.py`, `verification_receipts.py` | Candidate/proposal/check receipts exist; external trusted-runner attestation profile stays separate. |
| `DEV-09` Safe export & integration | Component partial; profile not adopted | `staging.py`, `promote.py`, `file_access.py` | Path-escape, symlink, target-base, and dirty checks exist; arbitrary archive-export server profile stays separate. |
| `DEV-10` External effects | Retained invariant | `broker.py`, `commissions.py`, `work_service.py` | Local edits never implicitly authorize merge/push/release/deploy; reconciliation required before retry. |
| `DEV-11` Tool-path parity | Component partial; profile not adopted | `registry.py`, `broker.py`, `mcp_server.py` | UI, CLI, workflows, and MCP traverse Core registry/broker; OS-level argv sandboxing (`REX-12`) stays separate. |
| `DEV-12` Durable intent & collaboration | Component partial; profile not adopted | `work_context.py`, `session.py`, `workflows.py` | Tickets, sessions, contexts, and grouped scope state persist cleanly; every-goal multi-agent harness remains under qualification. |
| `DEV-13` Transparent user control | Retained (UI reconciled) | `ui/src/work.ts`, `ui/src/main.ts`, `ui/src/chat.ts` | Work UI exposes status, attempt reconciliation (`GA-15`), grouped checkpoints (`GA-03`), pause/cancel, and sanitized rendering. |
| `DEV-14` Incident handling | Component partial; profile not adopted | `repair.py`, `tickets.py`, `work_service.py` | Fail-closed uncertainty, held reservations, and critical fault escalation exist; full automated host quarantine profile is separate. |

Self-contained V3 docs invariant: normative operation and acceptance rules live directly in `docs/policy/`, `docs/architecture-contracts.md`, `docs/release/`, and `docs/verification/` without requiring archived proposals for essential runtime semantics.
