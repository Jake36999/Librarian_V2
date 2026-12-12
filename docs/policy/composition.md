# Composition: how processes are built and kept

**Status:** normative (owner, 21 November 2026). The words are defined in [../terminology.md](../terminology.md#composition). The design and its reasoning are in the diagram-workflows proposal ([archived: `docs/archive/v2-history/proposals/diagram-workflows.md`](../ARCHIVED.md)), section 11. Implementation evidence is indexed in [verification status](../verification/STATUS.md).

## The order

Every unit of work is a **process**, of one of four kinds, in this order:

**action → workflow → pipeline → sprint**

1. **All process graphs are acyclic. Process construction and orchestration follow the layer order.** This includes analytical and platform processes, and agent orchestration where a task lead coordinates lower-tier work: Tier 0 may coordinate Tier 1–3 agents, while the in-app Tier 1 Lead coordinates lower tiers. Actions compose into workflows; pipelines may combine workflows and individual actions; sprints plan pipelines. A later kind never becomes a component of an earlier kind.
2. **A process may use any earlier kind directly.** An action may sit in a pipeline or a sprint, not only inside a workflow.
3. **Granularity is chosen by which process is invoked.** The same `review` workflow can run as one step, or its actions can run one by one where more granularity is wanted. Neither copy is a different process.
4. **New work is composed from what exists.** A new action, or a new use of existing actions, becomes a workflow. Workflows, in new orders and mixed with single actions, become pipelines. A particular sprint instance is created when planning requires it.

## Owner clarification and V3.0.0 gate (11 December 2026)

- **Platform service decomposition:** ingestion, ticketing and internal review may use acyclic workflow composition where their function requires it. This does not change the four process definitions or the order used to construct a process. The service manifest must map the service back to its original actions and workflows so it can be inspected and decomposed later.
- **Agent orchestration:** the same hierarchy applies when a Tier 0 outside agent or a Tier 1 in-app Lead coordinates lower-tier work. Do not treat agent tiers as process layers; record the agent tiers and process layers separately in the manifest.
- **Complete composition runtime:** before the V3.0.0 tag, action → workflow → pipeline → sprint must be executable, compilable and pinned end-to-end, with plan-forward preflight. This supersedes the November statement that a sprint executor need not exist.

## What a process may contain

5. **Only registered actions do anything.** A process holds no code between steps and cannot run shell text. Every step goes through the registry, so tiers, phases, budgets and the permission broker apply as if a model had made the call.
6. **A process is validated before it is saved, and pinned when it runs.** A run executes the exact text it started with, never whatever a name means later.
7. **A step's labels never understate it.** A step's side-effect class is derived from its action. A declared class may overstate it, never understate it.
8. **A compensation is shown, never run by the runner.** A person decides whether to undo a step after a failure.

## Using a process inside a parent process

9. **A component must fit its parent's mandate.** A parent process states the highest tier, the effects and the outside access it allows, and what it denies. A component whose manifest exceeds that is not integrated, and each action that does not fit is named.
10. **The fit is judged from the manifest, not by reading the component.** A manifest is compiled from the process's definition and the registry, carries the same digest a run pins, and is regenerated whenever the definition changes. It is never edited by hand.

## Keeping a process: the repertoire

11. **A process joins the repertoire only by promotion.** It is validated, accepted by the Owner, and its digest pinned, with its manifest and provenance recorded. An agent may propose a promotion; it never makes one.
12. **Composition starts from the repertoire.** Before drafting a process, look for an accepted one that covers the need, lowest layer first. A draft that duplicates an accepted process is not kept: the existing one is used.
13. **A role is limited by its mount, not by a list of prohibitions.** A role sees, and composes from, only its subset of the repertoire, as a session phase offers only its bundle. A prose "forbidden" list is never the safeguard.

## Permission for a run

15. **A run's permission is asked once, for what its manifest predicts** (owner, 21 November 2026). The person, or tier 0 for an agent-run sprint, approves the envelope: tools, effects, outside access and step budget. Inside it, nothing is asked again.
16. **An envelope never holds what a person reserves,** nor a per-call always-ask tool, nor anything above the parent's mandate.
17. **A call outside the envelope is judged before it is asked.** The oracle decides whether it is in scope of the run's specification, and may allow only what the mandate already permits. Each allowance is reported at the end of the run. Anything else goes to the orchestrating agent or the Owner, and anything critical to the Owner at once.

## What a model decides

14. **Code checks what code can check.** A threshold, a schema, a reference or a count is checked as code first. A model is given a closed choice between named options, never an open-ended check.
