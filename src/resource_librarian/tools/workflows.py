"""Workflows and pipelines as tools: list, validate, save, accept, run."""
from __future__ import annotations

from dataclasses import replace

from .. import clerk, workflows
from ..registry import Card, Context, tool
from ..rules import Refusal


def _library(ctx: Context) -> workflows.Library:
    return workflows.Library(ctx.vault)


def _router(ctx: Context) -> workflows.Router:
    """A surface's router, else a `[routing]` model in config.toml, else the Clerk this
    library reads with (the one chosen in Settings, then `[clerk]`, then a fallback).
    2026-11-19 (WF-D4): the Settings Clerk was never read here, so every reasoned
    pipeline started from the app paused with "no routing model is configured"."""
    if "router" in ctx.extras:
        return ctx.extras["router"]
    routing = ctx.vault.config().get("routing") or {}
    endpoint = None
    if routing.get("provider"):
        try:
            endpoint = clerk.from_config(routing)
        except clerk.ClerkUnavailable:
            endpoint = None
        # Metered like the library's Clerk (clerk_endpoint binds the same runtime).
        clerk.bind_invocation_runtime(endpoint, ctx.extras.get("invocation_runtime"), "clerk")
    if endpoint is None:
        from .staging import clerk_endpoint
        try:
            endpoint = clerk_endpoint(ctx)
        except clerk.ClerkUnavailable:
            endpoint = None
    return workflows.Router(endpoint)


@tool("list_workflows", tier="consult", effect="read", returns=("definitions",),
      card=Card("The workflows and pipelines this vault can run: the standard set and its own",
                "choosing automated work to run"))
def list_workflows(ctx: Context) -> dict:
    library = _library(ctx)
    out = []
    ordered = sorted(library.all().values(), key=lambda definition: (
        workflows.PROCESS_KINDS.index(definition.kind), definition.name))
    for d in ordered:
        if not library.can_discover(ctx, d):
            continue
        report = workflows.validate(d, library)
        out.append({"name": d.name, "kind": d.kind, "origin": d.origin,
                    "purpose": d.data.get("purpose", ""), "tier": report["tier"],
                    "valid": report["valid"], "accepted": library.is_accepted(d),
                    "inputs": d.data.get("inputs") or {}})
    return {"definitions": out}


@tool("process_manifest", tier="consult", effect="read",
      returns=("manifest", "valid", "problems", "suitable", "unsuitable"),
      card=Card("A workflow or pipeline's manifest: its components, every action it can take with "
                "each action's tier, effect and the state it can change, and a roll-up; with a "
                "parent's mandate, whether the process is suitable for it",
                "before composing a process into a parent, or approving what a run may do",
                "Compiled from the definition and the registry, never written by hand. Its digest "
                "covers every action's implementation, so a changed action makes it stale. A mandate "
                "is {max_tier, effects, changes, open_world, deny, parent_layer}"))
def process_manifest(ctx: Context, name: str, mandate: dict | None = None) -> dict:
    from .. import manifests
    library = _library(ctx)
    if not library.can_discover(ctx, library.get(name)):
        raise Refusal("PERSON_CONFIRMS", "the process is outside the accepted repertoire mount")
    manifest = manifests.compile_process(name, library)
    problems = manifests.problems_in(manifest)
    out = {"manifest": manifest, "valid": not problems, "problems": problems}
    if mandate is not None:
        unsuitable = manifests.check(manifest, mandate)
        out.update(suitable=not unsuitable, unsuitable=unsuitable)
    return out


@tool("show_workflow", tier="consult", effect="read",
      card=Card("One workflow or pipeline: its YAML and its validation", "before running it"))
def show_workflow(ctx: Context, name: str) -> dict:
    library = _library(ctx)
    d = library.get(name)
    if not library.can_discover(ctx, d):
        raise Refusal("PERSON_CONFIRMS", "the process is outside the accepted repertoire mount")
    return {"name": d.name, "kind": d.kind, "origin": d.origin, "yaml": d.text,
            "accepted": library.is_accepted(d), **workflows.validate(d, library)}


@tool("validate_workflow", tier="consult", effect="read",
      card=Card("Check a workflow or pipeline definition without saving it",
                "drafting a new definition", "Lists every problem at once"))
def validate_workflow(ctx: Context, yaml_text: str) -> dict:
    return workflows.validate(workflows.parse(yaml_text), _library(ctx))


@tool("save_workflow", tier="contribute", effect="write", scope="library",
      card=Card("Save a workflow or pipeline into this vault",
                "a definition validates and should be kept",
                "Refused unless valid. Saved by an agent it waits for a person's acceptance "
                "before anything but a person may run it"))
def save_workflow(ctx: Context, yaml_text: str) -> dict:
    can_accept = (ctx.tier == "curate" and ctx.extras.get("caller_kind") in {None, "person"}
                  and not ctx.extras.get("actor"))
    return _library(ctx).save(yaml_text, accepted_by_person=can_accept, ctx=ctx)


@tool("accept_workflow", tier="curate", effect="write", scope="library",
      card=Card("Accept a saved workflow or pipeline so it may run unattended",
                "you have read it",
                "Person-only: an accepted workflow runs without anyone watching each step, so "
                "only a person who has read it may accept it. Tied to its exact text; an edit "
                "revokes it"))
def accept_workflow(ctx: Context, name: str) -> dict:
    if ctx.extras.get("caller_kind") not in {None, "person"} or ctx.extras.get("actor"):
        raise Refusal("PERSON_CONFIRMS", "only the person may accept a process")
    return _library(ctx).accept(name)


def _run(ctx: Context, name: str, inputs: dict | None, kind: str) -> dict:
    library = _library(ctx)
    d = library.get(name)
    if d.kind == "sprint":
        raise TypeError(f"{name!r} is a sprint; start it from the installed app’s Actions surface")
    if d.kind != kind:
        raise TypeError(f"{name!r} is a {d.kind}; use run_{d.kind}")
    commission_id = str(ctx.extras.get("commission_id") or "")
    if commission_id:
        from ..commissions import CommissionStore, inputs_digest
        tool_name = "run_pipeline" if kind == "pipeline" else "run_workflow"
        authorized = CommissionStore(ctx.vault).authorize(
            ctx, tool=tool_name, process=name, inputs_digest=inputs_digest(inputs or {}))
        ctx = replace(ctx, extras={**ctx.extras, "commission_process": name,
                                   "commission_inputs_digest": authorized["inputs_digest"]})
    # A pipeline or workflow is an audited definition (a shipped one, or one a person accepted): its steps
    # are the sanctioned expansion of this one call, so the turn's task-sized tool bundle does not apply to
    # them, as it does not to a macro's inner calls. Each step still passes the registry: tier, permissions,
    # taint and the session's gates. Without this, `ingest-folder` was refused at its first step
    # (TOOL_BUNDLE_REFUSED on folder_accept_policy and folder_queue_accepted; Owner, 30 November).
    ctx = replace(ctx, extras={**ctx.extras,
                               "macro_expansion_depth": int(ctx.extras.get("macro_expansion_depth") or 0) + 1})
    runner = workflows.Runner(library, ctx, _router(ctx),
                              require_accepted=ctx.tier != "curate")
    return runner.start(name, inputs or {})


@tool("run_workflow", tier="consult", effect="write", scope="session", open_world=True,
      orchestrates=True,
      returns=("run", "status", "outputs", "steps"),
      card=Card("Run a workflow: a standard set of actions, with no model",
                "a known sequence of actions should happen",
                "Each step runs with the caller's own tier and the session's gates"))
def run_workflow(ctx: Context, name: str, inputs: dict | None = None,
                 commission_id: str = "") -> dict:
    if commission_id:
        ctx = replace(ctx, extras={**ctx.extras, "commission_id": commission_id})
    return _run(ctx, name, inputs, "workflow")


@tool("run_pipeline", tier="consult", effect="write", scope="session", open_world=True,
      orchestrates=True,
      returns=("run", "status", "outputs", "steps"),
      card=Card("Run a pipeline: workflows in sequence, routed by declared conditions or by "
                "a model choosing among fixed options",
                "a multi-stage job should run, possibly in the background",
                "Pauses (never guesses) when a routing model is unavailable"))
def run_pipeline(ctx: Context, name: str, inputs: dict | None = None,
                 commission_id: str = "") -> dict:
    if commission_id:
        ctx = replace(ctx, extras={**ctx.extras, "commission_id": commission_id})
    return _run(ctx, name, inputs, "pipeline")


@tool("run_status", tier="consult", effect="read",
      card=Card("Where a workflow or pipeline run is: finished, paused, failed or running",
                "checking on a run"))
def run_status(ctx: Context, run_id: str) -> dict:
    return workflows.RunStore(ctx.vault).status(run_id)


@tool("run_resume", tier="consult", effect="write", scope="session", open_world=True,
      orchestrates=True,
      card=Card("Continue a paused run, optionally with a person's route choices",
                "a run paused at a routing step",
                "`choices` maps a paused step key to an option; only a person may give them"))
def run_resume(ctx: Context, run_id: str, choices: dict | None = None) -> dict:
    if choices and ctx.tier != "curate":
        raise Refusal("PERSON_CONFIRMS", "choosing a route by hand is a person's decision")
    # A resumed run is an audited continuation of a previously accepted definition: its steps
    # are the sanctioned expansion of this one call, so the turn's task-sized tool bundle does not apply to
    # them, as it does not to a macro's inner calls. Each step still passes the registry: tier, permissions,
    # taint and the session's gates.
    ctx = replace(ctx, extras={**ctx.extras,
                               "macro_expansion_depth": int(ctx.extras.get("macro_expansion_depth") or 0) + 1})
    runner = workflows.Runner(_library(ctx), ctx, _router(ctx),
                              require_accepted=ctx.tier != "curate")
    return runner.resume(run_id, choices)
