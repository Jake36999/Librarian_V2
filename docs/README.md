# Librarian V3 Documentation Index

## Core Architecture & Contracts
- [product-contract.md](product-contract.md) — Core/plugin/UI boundary and release invariants
- [access-model.md](access-model.md) — Tiered permission and tool-surface access rules
- [tool-access-declarations.json](tool-access-declarations.json) — Authoritative tool access conformance manifest
- [adapter-contract.md](adapter-contract.md) — Surface adapter contract (UI, MCP, Obsidian, Cowork)
- [capability-matrix.md](capability-matrix.md) — Role and adapter capability matrix
- [index-ownership.md](index-ownership.md) — SQLite index ownership and background refresh architecture
- [macro-runtime.md](macro-runtime.md) — Workflow and macro runtime execution model
- [staging-write-safety.md](staging-write-safety.md) — Staging acceptance and atomic write guarantees
- [terminology.md](terminology.md) — Canonical Librarian V3 glossary
- [migration.md](migration.md) — Vault format and upgrade notes
- [regression-manifest.md](regression-manifest.md) — Release acceptance gate and regression mapping
- [architecture-contracts.md](architecture-contracts.md) — The five cross-cutting contracts (identity, offer trace, receipts, context manifest, plugin handshake) and their V3.0 status
- [plugin-discovery.md](plugin-discovery.md) — How the Core finds and checks plugins (Geo-Grapher, Digital Studio)
- [release/v3.0-scope.md](release/v3.0-scope.md) — What V3.0 contains and what it leaves out
- [policy/README.md](policy/README.md) — Agent authority ([agent-roles-and-authority.md](policy/agent-roles-and-authority.md)) and composition ([composition.md](policy/composition.md))

## Routing, Qualification & Models
- [role-routing.md](role-routing.md) — Multi-role model routing (`lead`, `clerk`, `oracle`, `repair`, `scribe`, `research_helper`)
- [qualification.md](qualification.md) — L0/L1/L2 (`work-role-v1`) model qualification protocol
- [model-invocation-architecture.md](model-invocation-architecture.md) — Unified invocation runtime and pre-flight budget locks
- [model-adapter-requirements.md](model-adapter-requirements.md) — Dialect & transport adapter requirements
- [model-expectations-registry.md](model-expectations-registry.md) — Model expectation packs and validation rules
- [model-performance-registry.json](model-performance-registry.json) — Machine-readable model telemetry baseline

## Work Tickets & Delegation
- [work-tickets.md](work-tickets.md) — Durable work ledger and lifecycle specification
- [delegation-work-package.md](delegation-work-package.md) — Controlled development work package contract
- [schemas/delegation-work-package.schema.json](schemas/delegation-work-package.schema.json) — Work package JSON Schema
- [examples/work-package-ADAPT-05.json](examples/work-package-ADAPT-05.json) — Example work package payload
- [development-agent-harness.md](development-agent-harness.md) — Controller & repair harness design
- [audited-engagement-harness.md](audited-engagement-harness.md) — Audited session contract verification
- [long-horizon-harness-design.md](long-horizon-harness-design.md) — Sustained multi-turn & ticket continuity harness

## Guides
- [operator-guide.md](operator-guide.md) — Operator setup, hosts, budgets, and maintenance
- [agent-guide.md](agent-guide.md) — External/MCP agent integration guide
- [workbench.md](workbench.md) — Local workbench reference

## Archive
- [ARCHIVED.md](ARCHIVED.md) — Historical V2 handoffs, proposals, reviews, phase notes and benchmark logs, now kept outside the repository (`E:\Librarian-archive\Librarian_V2-history-20261207`, with a SHA-256 manifest) and in git history.
