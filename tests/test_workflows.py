import json
from pathlib import Path
import subprocess

import pytest

from resource_librarian import clerk, intake, tools, workflows  # noqa: F401
from resource_librarian.registry import REGISTRY, Context
from resource_librarian.staging import StagingStore
from resource_librarian.vault import render_config

from conftest import add_source
from test_intake import RESPONSES, clerk_answers


def person(vault, **extras):
    return Context(tier="curate", vault=vault, extras=extras)


def agent(vault, **extras):
    return Context(tier="contribute", vault=vault, extras=extras)


GOOD = """
workflow: find-and-review
purpose: search for something and review the first staged item
inputs:
  query: {type: string}
steps:
  - id: found
    action: search
    args: {query: {from: inputs.query}, limit: 3}
  - id: waiting
    action: staging_list
    args: {kind: source}
outputs:
  verdict: {from: steps.found.verdict}
"""


def test_standard_set_is_valid(vault):
    out = REGISTRY.call("list_workflows", {}, person(vault))
    names = {d["name"]: d for d in out["definitions"]}
    assert {"sync-vault", "ingest-cited", "review-staged", "deep-read-staged",
            "clear-enrichment-backlog"} <= set(names)
    assert all(d["valid"] and d["accepted"] for d in names.values())
    # Every shipped definition, pipelines included, is listed and valid (CI pathway 8): a file in
    # standard/ that fails to load would otherwise only show at its first run.
    standard = Path(__file__).resolve().parents[1] / "src" / "resource_librarian" / "standard"
    shipped = {p.stem for kind in ("workflows", "pipelines") for p in (standard / kind).glob("*.yaml")}
    assert len(shipped) >= 21
    assert shipped <= set(names), sorted(shipped - set(names))


@pytest.mark.parametrize("bad, expected", [
    ("workflow: x1\npurpose: p\nsteps:\n  - id: a\n    action: rm_rf\n", "not a registered action"),
    ("workflow: x1\npurpose: p\nsteps:\n  - id: a\n    action: search\n    args: {qury: x}\n",
     "takes no argument 'qury'"),
    ("workflow: x1\npurpose: p\nsteps:\n  - id: a\n    action: search\n", "needs 'query'"),
    ("workflow: x1\npurpose: p\nsteps:\n  - id: a\n    action: search\n"
     "    args: {query: {from: steps.later.x}}\n", "names no earlier step"),
    ("workflow: x1\npurpose: p\nsteps:\n  - id: a\n    action: search\n    args: {query: q}\n"
     "  - id: b\n    action: get_note\n    args: {name: {from: steps.a.nonsense}}\n",
     "returns"),
    ("workflow: x1\npurpose: p\nsteps:\n  - id: a\n    action: search\n"
     "    args: {query: {from: inputs.missing}}\n", "no declared input"),
    ("workflow: x1\npurpose: p\nsteps:\n  - id: a\n    action: search\n"
     "    args: {query: q, intent: poetry}\n", "is not one of"),
    ("workflow: x1\npurpose: p\nsteps:\n  - id: a\n    action: search\n    args: {query: q}\n"
     "    python: print(1)\n", "unknown key 'python'"),
    # Composition rule 1: a workflow is never built from a pipeline, a later kind.
    ("workflow: x1\npurpose: p\nsteps:\n  - id: a\n    workflow: clear-enrichment-backlog\n",
     "never built from a later kind"),
    ("workflow: x1\npurpose: p\nsteps:\n  - id: a\n    workflow: x1\n", "would run itself"),
    ("pipeline: x1\npurpose: p\nsteps:\n  - id: r\n    route:\n      decide: reason\n"
     "      question: q\n      options:\n        a: {workflow: run-queue}\n        b: {end: true}\n",
     "when_to_choose"),
    ("workflow: Bad Name\npurpose: p\nsteps: []\n", "lower-case"),
])
def test_invalid_definitions_are_refused_at_save(vault, bad, expected):
    out = REGISTRY.call("save_workflow", {"yaml_text": bad}, person(vault))
    assert out["error"] == "invalid_arguments" and expected in out["detail"], out
    assert not (vault.librarian / "workflows").exists() or \
        not list((vault.librarian / "workflows").glob("x1.yaml"))


def test_standard_names_cannot_be_shadowed(vault):
    text = "workflow: sync-vault\npurpose: p\nsteps:\n  - id: a\n    action: rules\n"
    out = REGISTRY.call("save_workflow", {"yaml_text": text}, person(vault))
    assert "standard" in out["detail"]


def test_agent_saved_definitions_wait_for_a_person(vault):
    a = agent(vault)
    assert REGISTRY.call("save_workflow", {"yaml_text": GOOD}, a)["accepted"] is False
    refused = REGISTRY.call("run_workflow", {"name": "find-and-review",
                                             "inputs": {"query": "x"}}, a)
    assert refused["refused"] == "PERSON_CONFIRMS"
    assert REGISTRY.call("accept_workflow", {"name": "find-and-review"}, a)["refused"] == \
        "TIER_REFUSED"
    REGISTRY.call("accept_workflow", {"name": "find-and-review"}, person(vault))
    ran = REGISTRY.call("run_workflow", {"name": "find-and-review", "inputs": {"query": "x"}}, a)
    assert ran["status"] == "finished" and ran["outputs"]["verdict"]
    edited = (vault.librarian / "workflows" / "find-and-review.yaml")
    edited.write_text(edited.read_text().replace("limit: 3", "limit: 4"))
    assert REGISTRY.call("run_workflow", {"name": "find-and-review", "inputs": {"query": "x"}},
                         a)["refused"] == "PERSON_CONFIRMS"            # an edit revokes it


def test_d5_clean_process_is_validated_accepted_and_refuses_definition_drift(vault):
    """A cleanly run process enters the Owner-pinned repertoire only at its exact digest."""
    owner = person(vault)
    worker = agent(vault)
    assert REGISTRY.call("validate_workflow", {"yaml_text": GOOD}, owner)["valid"] is True
    saved = REGISTRY.call("save_workflow", {"yaml_text": GOOD}, owner)
    assert "error" not in saved
    first_run = REGISTRY.call("run_workflow", {
        "name": "find-and-review", "inputs": {"query": "pilot"},
    }, owner)
    assert first_run["status"] == "finished"

    accepted = REGISTRY.call("accept_workflow", {"name": "find-and-review"}, owner)
    definition = workflows.Library(vault).get("find-and-review")
    assert accepted["accepted"] is True
    assert accepted["digest"] == definition.digest
    assert workflows.Library(vault).is_accepted(definition) is True
    assert REGISTRY.call("run_workflow", {
        "name": "find-and-review", "inputs": {"query": "pilot"},
    }, worker)["status"] == "finished"

    path = vault.librarian / "workflows" / "find-and-review.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("limit: 3", "limit: 4"),
                    encoding="utf-8")
    drifted = workflows.Library(vault).get("find-and-review")
    assert drifted.digest != accepted["digest"]
    assert workflows.Library(vault).is_accepted(drifted) is False
    refused = REGISTRY.call("run_workflow", {
        "name": "find-and-review", "inputs": {"query": "pilot"},
    }, worker)
    assert refused["refused"] == "PERSON_CONFIRMS"


def test_the_composition_rules_direct_uses_validate_and_run(vault):
    # Policy composition.md rules 1-2 (M1b): an action directly in a pipeline, a workflow inside a
    # workflow and a pipeline inside a pipeline, each without a cycle. Before, all three were refused.
    p = person(vault)
    assert "error" not in REGISTRY.call("save_workflow", {"yaml_text": GOOD}, p)
    inner = ("workflow: wraps-review\npurpose: p\ninputs:\n  query: {type: string}\nsteps:\n"
             "  - id: inner\n    workflow: find-and-review\n    args: {query: {from: inputs.query}}\n")
    assert "error" not in REGISTRY.call("save_workflow", {"yaml_text": inner}, p), inner
    child = ("pipeline: child-line\npurpose: p\nsteps:\n  - id: look\n    action: rules\n")
    assert "error" not in REGISTRY.call("save_workflow", {"yaml_text": child}, p)
    parent =("pipeline: parent-line\npurpose: p\nsteps:\n  - id: first\n    action: rules\n"
              "  - id: then\n    workflow: child-line\n  - id: last\n    workflow: wraps-review\n"
              "    args: {query: x}\n")
    saved = REGISTRY.call("save_workflow", {"yaml_text": parent}, p)
    assert "error" not in saved, saved
    for name in ("find-and-review", "wraps-review", "child-line", "parent-line"):
        REGISTRY.call("accept_workflow", {"name": name}, p)
    ran = REGISTRY.call("run_pipeline", {"name": "parent-line"}, p)
    assert ran["status"] == "finished", ran
    # A cycle can only be made by re-saving a definition so that it reaches its own parent.
    closing = ("pipeline: child-line\npurpose: p\nsteps:\n  - id: back\n    workflow: parent-line\n")
    out = REGISTRY.call("save_workflow", {"yaml_text": closing}, p)
    assert "error" in out and "run itself" in out["detail"], out


def test_sprint_pins_its_nested_pipeline_and_refuses_reverse_rank(vault):
    from resource_librarian import manifests

    library = workflows.Library(vault)
    child = "pipeline: delivery-pipeline\npurpose: assemble result\nsteps:\n  - id: list\n    action: rules\n"
    sprint = ("sprint: delivery-sprint\npurpose: complete objective\nsteps:\n"
              "  - id: produce\n    workflow: delivery-pipeline\n")
    library.save(child, accepted_by_person=True)
    assert library.save(sprint, accepted_by_person=True)["kind"] == "sprint"
    manifest = manifests.compile_process("delivery-sprint", library)
    assert manifest["kind"] == "sprint"
    runner = workflows.Runner(library, person(vault), require_accepted=True)
    result = runner.start("delivery-sprint")
    assert result["status"] == "finished"
    started = runner.store.events(result["run"])[0]
    assert started["kind"] == "sprint"
    assert set(started["closure"]) == {"delivery-sprint", "delivery-pipeline"}

    invalid = child.replace("action: rules", "workflow: delivery-sprint")
    with pytest.raises(workflows.DefinitionError, match="later kind"):
        library.save(invalid, accepted_by_person=True)
    with pytest.raises(workflows.DefinitionError, match="run itself"):
        library.save(sprint.replace("workflow: delivery-pipeline", "workflow: delivery-sprint"),
                     accepted_by_person=True)


def test_registered_sprint_respects_acceptance_and_runs(vault):
    library = workflows.Library(vault)
    library.save("pipeline: sprint-child\npurpose: child\nsteps:\n  - id: list\n    action: rules\n", accepted_by_person=True)
    library.save("sprint: sprint-parent\npurpose: parent\nsteps:\n  - id: child\n    workflow: sprint-child\n", accepted_by_person=True)
    result = REGISTRY.call("run_sprint", {"name": "sprint-parent"}, person(vault))
    assert result["status"] == "finished"
    assert workflows.RunStore(vault).events(result["run"])[0]["kind"] == "sprint"
    wrong = REGISTRY.call("run_sprint", {"name": "sprint-child"}, person(vault))
    assert "pipeline" in wrong.get("detail", "")


def test_commissioned_sprint_pins_process_and_inputs(vault):
    from datetime import datetime, timedelta, timezone
    from resource_librarian.tools.envelope import grant_commission
    from resource_librarian.session import SessionStore

    library = workflows.Library(vault)
    library.save("sprint: scoped-sprint\npurpose: scoped\ninputs:\n  folder: {type: string}\nsteps:\n  - id: list\n    action: list_files\n    args: {folder: {from: inputs.folder}}\n", accepted_by_person=True)
    owner = person(vault)
    owner.extras["caller_kind"] = "person"
    grant = grant_commission(owner, process="scoped-sprint", inputs={"folder": "Inbox"},
        permitted_decisions=[], expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        spend_ceiling_usd=0)
    assert "run_sprint" in grant["allowed_tools"]
    session = SessionStore(vault).new("explore").id
    worker = agent(vault)
    worker.session = session
    worker.extras.update(caller_kind="mcp", commission_id=grant["commission_id"])
    bad = REGISTRY.call("run_sprint", {"name": "scoped-sprint", "inputs": {"folder": "Sources"}}, worker)
    assert bad.get("refused") == "COMMISSION_INPUTS", bad
    good = REGISTRY.call("run_sprint", {"name": "scoped-sprint", "inputs": {"folder": "Inbox"}}, worker)
    assert good.get("status") == "finished", good


def test_registered_sprint_requires_accepted_nested_definitions(vault):
    library = workflows.Library(vault)
    child = "pipeline: child-for-sprint\npurpose: child\nsteps:\n  - id: read\n    action: rules\n"
    parent = "sprint: guarded-sprint\npurpose: parent\nsteps:\n  - id: child\n    workflow: child-for-sprint\n"
    library.save(child, accepted_by_person=True)
    library.save(parent, accepted_by_person=False)
    refused = REGISTRY.call('run_sprint', {'name': 'guarded-sprint'}, agent(vault))
    assert refused.get('refused') == 'PERSON_CONFIRMS', refused
    library.accept('guarded-sprint')
    assert REGISTRY.call('run_sprint', {'name': 'guarded-sprint'}, agent(vault))['status'] == 'finished'
    library.save(child.replace('purpose: child', 'purpose: changed'), accepted_by_person=False)
    refused = REGISTRY.call('run_sprint', {'name': 'guarded-sprint'}, agent(vault))
    assert refused.get('refused') == 'PERSON_CONFIRMS', refused


def test_inputs_are_checked(vault):
    REGISTRY.call("save_workflow", {"yaml_text": GOOD}, person(vault))
    out = REGISTRY.call("run_workflow", {"name": "find-and-review", "inputs": {}}, person(vault))
    assert "needs input 'query'" in out["detail"]
    out = REGISTRY.call("run_workflow", {"name": "find-and-review",
                                         "inputs": {"query": "x", "extra": 1}}, person(vault))
    assert "no input" in out["detail"]


def _git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def repo_vault(vault, tmp_path):
    remote = tmp_path / "remote.git"
    _git("init", "--bare", str(remote), cwd=tmp_path)
    for args in (("init", "-b", "main"), ("config", "user.email", "t@example.org"),
                 ("config", "user.name", "Test"), ("remote", "add", "origin", str(remote))):
        _git(*args, cwd=vault.root)
    _git("checkout", "-B", "main", cwd=vault.root)
    return vault, remote


def test_sync_vault_commits_and_pushes_as_a_person(repo_vault):
    vault, remote = repo_vault
    (vault.derived / "junk.bin").write_text("derived")
    out = REGISTRY.call("run_workflow", {"name": "sync-vault"}, person(vault))
    assert out["status"] == "finished" and out["outputs"]["committed"] is True, out
    tracked = subprocess.run(["git", "ls-files"], cwd=vault.root, capture_output=True,
                             text=True).stdout
    assert "About/Rules.md" in tracked and "junk.bin" not in tracked
    log = subprocess.run(["git", "--git-dir", str(remote), "log", "--oneline", "main"],
                         cwd=vault.root, capture_output=True, text=True).stdout
    assert "sync the vault" in log
    # The run's own log (tracked, like sessions) gained its closing events after
    # the commit, so the next commit carries them; after that, nothing is left.
    assert REGISTRY.call("vault_commit", {"message": "tail"}, person(vault))["committed"]
    assert REGISTRY.call("vault_commit", {"message": "none"}, person(vault))["committed"] is False


def test_agent_push_needs_the_vault_setting(repo_vault):
    vault, _ = repo_vault
    out = REGISTRY.call("run_workflow", {"name": "sync-vault"}, agent(vault))
    assert out["status"] == "failed" and out["at"] == "push"
    assert out["result"]["refused"] == "PERSON_CONFIRMS"
    config = vault.config()
    config["vault"]["agent_push"] = True
    vault.config_path.write_text(render_config(config))
    (vault.root / "Inbox" / "note.md").write_text("new")
    assert REGISTRY.call("run_workflow", {"name": "sync-vault"}, agent(vault))["status"] == \
        "finished"


def test_commit_refuses_secrets(repo_vault):
    vault, _ = repo_vault
    (vault.root / "Inbox" / "server.key").write_text("-----BEGIN KEY-----")
    out = REGISTRY.call("vault_commit", {"message": "x"}, person(vault))
    assert out["error"] == "refused" and "server.key" in out["detail"]


def backlog(vault):
    for ref in ("acme/rowstream", "arXiv:2405.01234", "nobody/nothing"):
        intake.enqueue(vault, ref)
    for i in range(3):
        add_source(vault.root, f"filler {i}", f"Draws pictures number {i}.")


def routing_ctx(vault, router, tier="curate"):
    return Context(tier=tier, vault=vault, extras={
        "clerk": clerk.Scripted(clerk_answers), "fetcher": intake.Replay(RESPONSES),
        "router": router})


def test_pipeline_routes_by_reasoning_with_minimal_framing(vault):
    backlog(vault)

    def choose(payload):
        item = json.loads(payload["user"].split("---\n", 1)[1].rsplit("\n---", 1)[0])
        if item.get("status") != "staged":
            return {"option": "done", "reason": "not staged"}
        if "Lovelace" in item.get("name", ""):
            return {"option": "flag", "reason": "test"}
        return {"option": "review", "reason": "ordinary"}
    router = workflows.Router(clerk.Scripted(choose))
    out = REGISTRY.call("run_pipeline", {"name": "clear-enrichment-backlog"},
                        routing_ctx(vault, router))
    assert out["status"] == "finished", out
    assert out["steps"]["next"]["chosen"] == ["review", "flag", "done"]
    store = StagingStore(vault)
    flagged = [i for i in store.items("source") if i["sensitivity"] == "review"]
    assert [i["name"] for i in flagged] == [n for n in [flagged[0]["name"]]
                                            if n.startswith("Lovelace")]
    for payload in router.endpoint.payloads:
        text = payload["user"] + payload["system"]
        assert "found_for" not in text and "session" not in text.lower()
        assert set(payload["schema"]["properties"]["option"]["enum"]) == {"review", "flag",
                                                                           "done"}
    events = workflows.RunStore(vault).events(out["run"])
    assert [e["option"] for e in events if e["type"] == "routed"] == ["review", "flag", "done"]


def test_pipeline_pauses_without_a_model_and_a_person_can_route(vault):
    backlog(vault)
    ctx = routing_ctx(vault, workflows.Router(None))
    paused = REGISTRY.call("run_pipeline", {"name": "clear-enrichment-backlog"}, ctx)
    assert paused["status"] == "paused" and paused["at"] == "next[0]"
    assert "no routing model" in paused["reason"]
    assert "found_for" not in json.dumps(paused["item"])
    fetched = len(ctx.extras["fetcher"].calls)
    refused = REGISTRY.call("run_resume", {"run_id": paused["run"],
                                           "choices": {"next[0]": "done"}},
                            routing_ctx(vault, workflows.Router(None), tier="contribute"))
    assert refused["refused"] == "PERSON_CONFIRMS"
    choices = {"next[0]": "review", "next[1]": "review", "next[2]": "done"}
    done = REGISTRY.call("run_resume", {"run_id": paused["run"], "choices": choices}, ctx)
    assert done["status"] == "finished", done
    assert len(ctx.extras["fetcher"].calls) == fetched          # finished steps not redone
    status = REGISTRY.call("run_status", {"run_id": paused["run"]}, ctx)
    assert status["status"] == "finished"
    assert [r["by"] for r in status["routes"]] == ["person"] * 3


DECLARED = """
pipeline: sort-queue
purpose: run the queue and review what was staged, by declaration alone
steps:
  - id: intake
    workflow: run-queue
  - id: next
    route:
      each: {from: steps.intake.outputs.results}
      decide: declared
      options:
        review:
          workflow: review-item
          args: {item_id: {from: item.item}}
          when: {from: item.status, is: staged}
        done: {end: true}
      otherwise: done
"""


def test_declared_routing_needs_no_model(vault):
    backlog(vault)
    ctx = routing_ctx(vault, workflows.Router(None))
    REGISTRY.call("save_workflow", {"yaml_text": DECLARED}, ctx)
    out = REGISTRY.call("run_pipeline", {"name": "sort-queue"}, ctx)
    assert out["status"] == "finished" and out["steps"]["next"]["chosen"] == [
        "review", "review", "done"]


def test_ingest_cited_is_v1s_script_declared(vault):
    from test_scout import SYNTHETIC_TRACE
    from conftest import write_note
    write_note(vault.root, "Inbox/Trace.md", "type: report", SYNTHETIC_TRACE)
    atom = RESPONSES["https://export.arxiv.org/api/query?id_list=2405.01234"]
    ctx = routing_ctx(vault, None)
    ctx.extras["fetcher"] = intake.Replay({
        "https://export.arxiv.org/api/query?id_list=2401.00001": atom,
        "https://export.arxiv.org/api/query?id_list=2402.00002": atom.replace(
            "Log-Based Change Capture at Scale", "A Gym For Hierarchical Problems")})
    import resource_librarian.intake as intake_mod
    saved, intake_mod.ARXIV_INTERVAL = intake_mod.ARXIV_INTERVAL, 0.0
    try:
        out = REGISTRY.call("run_workflow", {"name": "ingest-cited",
                                             "inputs": {"path": "Inbox/Trace.md"}}, ctx)
    finally:
        intake_mod.ARXIV_INTERVAL = saved
    assert out["status"] == "finished", out
    assert out["outputs"] == {"cited": 3, "ingested": 2, "failed": 0,
                              "errors": []}                       # the Wikipedia link skipped
    assert out["steps"]["papers"]["considered"] == 3


EACH_REFUSED = """
workflow: read-missing-notes
purpose: read notes that are not there, carrying on past each failure
steps:
  - id: read
    each: {from: inputs.names}
    action: read_file
    args: {path: {from: item}}
    on_error: continue
inputs:
  names: {type: list}
outputs:
  read: {from: steps.read.count}
  failed: {from: steps.read.failed}
  errors: {from: steps.read.errors}
"""


def test_each_counts_only_what_succeeded(vault):
    """WF-D2: under on_error: continue a refused item is reported as failed, never counted
    as done (deep-read-staged once reported read: 5 when none of the five was read)."""
    ctx = person(vault)
    saved = REGISTRY.call("save_workflow", {"yaml_text": EACH_REFUSED}, ctx)
    assert "error" not in saved, saved
    out = REGISTRY.call("run_workflow", {"name": "read-missing-notes",
                                         "inputs": {"names": ["Inbox/No Such A.md", "Inbox/No Such B.md"]}}, ctx)
    assert out["status"] == "finished", out
    assert out["outputs"]["read"] == 0 and out["outputs"]["failed"] == 2
    assert len(out["outputs"]["errors"]) == 2 and all(out["outputs"]["errors"])
    assert out["steps"]["read"]["attempted"] == 2


def test_succeeded_reads_failed_states():
    assert workflows.succeeded({"item": "x", "state": "staged"})
    assert not workflows.succeeded({"error": "refused", "detail": "no"})
    assert not workflows.succeeded({"state": "failed", "reason": "not found"})
    assert workflows.failure_reason({"state": "failed", "reason": "not found"}) == "not found"


def test_review_staged_retries_items_whose_draft_was_queued():
    text = (Path(workflows.__file__).parent / "standard" / "workflows" / "review-staged.yaml").read_text(encoding="utf-8")
    assert "item.drafted, is: false" in text


BRIEF = """
workflow: open-a-brief
purpose: open a brief with a standing disqualifier
inputs:
  need: {type: string}
steps:
  - id: brief
    action: open_brief
    args: {need: {from: inputs.need}, disqualifiers: ["needs a GPU"]}
"""


def test_steps_obey_the_session_phase_gate(vault):
    ctx = agent(vault)
    REGISTRY.call("save_workflow", {"yaml_text": BRIEF}, person(vault))
    REGISTRY.call("open_session", {"purpose": "explore", "question": "q"}, ctx)
    early = REGISTRY.call("run_workflow", {"name": "open-a-brief", "inputs": {"need": "x"}}, ctx)
    assert early["status"] == "failed" and early["result"]["refused"] == "PHASE_GATE"
    assert early["session"]["phase"] == "frame"            # the run itself is in the session
    REGISTRY.call("advance", {}, ctx)
    REGISTRY.call("update_plan", {"fields": {"map": "m"}}, ctx)
    REGISTRY.call("advance", {}, ctx)
    ok = REGISTRY.call("run_workflow", {"name": "open-a-brief", "inputs": {"need": "x"}}, ctx)
    assert ok["status"] == "finished", ok
    assert REGISTRY.call("session_status", {}, ctx)["briefs"]["B1"]["disqualifiers"] == \
        ["needs a GPU"]


# -- MF-017: a run is pinned to the definitions it started with -------------------

CHILD_A = """
workflow: child-a
purpose: list the staged sources
steps:
  - id: listed
    action: staging_list
    args: {kind: source}
"""
CHILD_B = """
workflow: child-b
purpose: the version the run started with
steps:
  - id: original
    action: staging_list
    args: {kind: source}
"""
CHILD_B_EDITED = CHILD_B.replace("id: original", "id: edited")
PAUSING = """
pipeline: pinned-run
purpose: run one child, then ask whether to run another
steps:
  - id: first
    workflow: child-a
  - id: next
    route:
      decide: reason
      question: carry on?
      options:
        go: {workflow: child-b, when_to_choose: always}
        stop: {end: true, when_to_choose: never}
"""
STRAIGHT = """
pipeline: pinned-now
purpose: run one child, then the other, by declaration
steps:
  - id: first
    workflow: child-a
  - id: next
    route:
      decide: declared
      options:
        go: {workflow: child-b}
        stop: {end: true, when: {from: steps.first.status, is: never}}
      otherwise: go
"""


def child_b(vault):
    return vault.librarian / "workflows" / "child-b.yaml"


def saved(vault, *texts, by=None):
    for text in texts:
        out = REGISTRY.call("save_workflow", {"yaml_text": text}, by or person(vault))
        assert "error" not in out, out


def ran_keys(vault, run_id):
    return [e["key"] for e in workflows.RunStore(vault).events(run_id) if e["type"] == "done"]


def test_a_child_edited_during_the_run_still_runs_as_it_started(vault):
    saved(vault, CHILD_A, CHILD_B, STRAIGHT)

    def edit_child_b(event):
        if event["step"] == "first/listed":
            child_b(vault).write_text(CHILD_B_EDITED, encoding="utf-8")

    out = REGISTRY.call("run_pipeline", {"name": "pinned-now"},
                        person(vault, router=workflows.Router(None), progress=edit_child_b))

    assert out["status"] == "finished", out
    assert "next->go/original" in ran_keys(vault, out["run"])
    assert not any(k.endswith("/edited") for k in ran_keys(vault, out["run"]))
    started = workflows.RunStore(vault).events(out["run"])[0]
    assert set(started["closure"]) == {"pinned-now", "child-a", "child-b"}


def test_a_resume_runs_the_pinned_children_or_refuses_drift(vault):
    saved(vault, CHILD_A, CHILD_B, PAUSING)
    ctx = person(vault, router=workflows.Router(None))
    paused = REGISTRY.call("run_pipeline", {"name": "pinned-run"}, ctx)
    assert paused["status"] == "paused" and paused["at"] == "next", paused

    child_b(vault).write_text(CHILD_B_EDITED, encoding="utf-8")
    refused = REGISTRY.call("run_resume", {"run_id": paused["run"], "choices": {"next": "go"}},
                            ctx)
    assert "'child-b' changed or went after this run started" in refused["detail"]

    child_b(vault).write_text(CHILD_B, encoding="utf-8")         # back as it was
    done = REGISTRY.call("run_resume", {"run_id": paused["run"], "choices": {"next": "go"}},
                         ctx)
    assert done["status"] == "finished", done
    assert "next->go/original" in ran_keys(vault, paused["run"])


def test_a_child_no_person_accepted_stops_the_run_before_it_starts(vault):
    saved(vault, CHILD_A)
    saved(vault, CHILD_B, by=agent(vault))                       # saved, not accepted
    saved(vault, PAUSING)
    # An agent's run (a person's own run is its own acceptance).
    out = REGISTRY.call("run_pipeline", {"name": "pinned-run"},
                        agent(vault, router=workflows.Router(None)))
    assert out["refused"] == "PERSON_CONFIRMS" and "'child-b'" in out["detail"]
    assert not list((vault.librarian / "runs").glob("*.jsonl"))


def test_an_unpinned_or_tampered_run_log_is_not_resumed(vault):
    saved(vault, CHILD_A, CHILD_B, PAUSING)
    store = workflows.RunStore(vault)
    library = workflows.Library(vault)
    store.append("legacy-run", {"type": "started", "name": "pinned-run", "kind": "pipeline",
                                "digest": library.get("pinned-run").digest, "inputs": {}})
    store.append("legacy-run", {"type": "paused", "step": "next"})
    ctx = person(vault, router=workflows.Router(None))
    legacy = REGISTRY.call("run_resume", {"run_id": "legacy-run"}, ctx)
    assert "started before the workflows it runs were pinned" in legacy["detail"]

    paused = REGISTRY.call("run_pipeline", {"name": "pinned-run"}, ctx)
    log = store.path(paused["run"])
    lines = log.read_text(encoding="utf-8").splitlines()
    lines[0] = lines[0].replace("id: original", "id: swapped")   # the text, not its digest
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    tampered = REGISTRY.call("run_resume", {"run_id": paused["run"], "choices": {"next": "go"}},
                             ctx)
    assert "does not match its digest" in tampered["detail"]


def test_a_resume_refuses_an_action_that_is_no_longer_registered(vault, monkeypatch):
    saved(vault, CHILD_A, CHILD_B, PAUSING)
    ctx = person(vault, router=workflows.Router(None))
    paused = REGISTRY.call("run_pipeline", {"name": "pinned-run"}, ctx)
    monkeypatch.delitem(REGISTRY._tools, "staging_list")         # noqa: SLF001
    out = REGISTRY.call("run_resume", {"run_id": paused["run"], "choices": {"next": "go"}}, ctx)
    assert "no longer valid" in out["detail"] and "staging_list" in out["detail"]


def test_a_closure_refuses_a_cycle_and_an_unknown_name(vault):
    def wf(name, child):
        return workflows.parse(f"workflow: {name}\npurpose: p\nsteps:\n"
                               f"  - id: s\n    workflow: {child}\n")

    class Fixed(workflows.Library):
        def __init__(self, *defs):
            super().__init__(None)
            self.defs = {d.name: d for d in defs}

        def all(self):
            return dict(self.defs)

    loop = Fixed(wf("aa", "bb"), wf("bb", "aa"))
    with pytest.raises(workflows.DefinitionError, match="aa -> bb -> aa"):
        workflows.closure(loop.get("aa"), loop)
    gap = Fixed(wf("aa", "zz"))
    with pytest.raises(workflows.DefinitionError, match="no workflow or pipeline named 'zz'"):
        workflows.closure(gap.get("aa"), gap)


# -- MF-018: a step that stopped part way is never repeated blindly ---------------

WRITES = """
workflow: write-then-list
purpose: write one note, then list staging
steps:
  - id: note
    action: write_note
    args: {folder: Notes, name: Run note, body: written once}
  - id: after
    action: staging_list
    args: {kind: source}
"""


class Crash(Exception):
    """The app stopping after an action took effect, before its result was logged."""


def crash_after(monkeypatch, tool):
    """Run `tool` for real once, then stop the run; count every call to it."""
    calls = []
    original = REGISTRY.call

    def call(name, arguments, ctx):
        result = original(name, arguments, ctx)
        if name == tool:
            calls.append(dict(arguments or {}))
            if len(calls) == 1:
                raise Crash("stopped part way")
        return result

    monkeypatch.setattr(REGISTRY, "call", call)
    return calls


def a_run(vault, name, ctx, **arguments):
    out = REGISTRY.call("run_workflow", {"name": name, **arguments}, ctx)
    assert out["error"] == "failed" and "stopped part way" in out["detail"], out
    return [p.stem for p in (vault.librarian / "runs").glob("*.jsonl")][0]


def test_a_write_that_stopped_part_way_waits_for_a_person(vault, monkeypatch):
    saved(vault, WRITES)
    calls = crash_after(monkeypatch, "write_note")
    run_id = a_run(vault, "write-then-list", agent(vault))
    assert (vault.root / "Notes" / "Run note.md").is_file()      # it took effect
    assert [e["type"] for e in workflows.RunStore(vault).events(run_id)][-1] == "dispatch"

    held = REGISTRY.call("run_resume", {"run_id": run_id}, agent(vault))
    assert held["status"] == "paused" and held["reason"] == "outcome_unknown", held
    assert held["at"] == "note" and held["options"] == ["retry", "applied"]
    assert len(calls) == 1                                       # not sent again

    done = REGISTRY.call("run_resume", {"run_id": run_id, "choices": {"note": "applied"}},
                         person(vault))
    assert done["status"] == "finished", done
    assert len(calls) == 1 and done["steps"]["note"]["recorded_as"] == "applied"


def test_a_person_may_send_an_interrupted_write_again(vault, monkeypatch):
    saved(vault, WRITES)
    calls = crash_after(monkeypatch, "write_note")
    run_id = a_run(vault, "write-then-list", agent(vault))
    (vault.root / "Notes" / "Run note.md").unlink()               # the person checked: no note
    bad = REGISTRY.call("run_resume", {"run_id": run_id, "choices": {"note": "maybe"}},
                        person(vault))
    assert "choose one of ['retry', 'applied']" in bad["detail"]

    done = REGISTRY.call("run_resume", {"run_id": run_id, "choices": {"note": "retry"}},
                         person(vault))
    assert done["status"] == "finished", done
    assert len(calls) == 2 and (vault.root / "Notes" / "Run note.md").is_file()


def test_an_interrupted_read_is_simply_run_again(vault, monkeypatch):
    saved(vault, GOOD)
    calls = crash_after(monkeypatch, "search")
    run_id = a_run(vault, "find-and-review", agent(vault), inputs={"query": "x"})

    done = REGISTRY.call("run_resume", {"run_id": run_id}, agent(vault))

    assert done["status"] == "finished", done
    assert len(calls) == 2                                       # a read: safe to repeat

def test_mounted_repertoire_applies_to_children_discovery_and_resume(vault):
    library = workflows.Library(vault)
    child = "workflow: mounted-child\npurpose: list rules\nsteps:\n  - id: look\n    action: rules\n"
    parent = "pipeline: mounted-parent\npurpose: reuse review\nsteps:\n  - id: go\n    workflow: mounted-child\n"
    library.save(child, accepted_by_person=True)
    library.save(parent, accepted_by_person=True)
    agent_ctx = Context(tier="contribute", vault=vault, extras={"caller_kind": "mcp"})
    config = vault.librarian / "config.toml"
    baseline = config.read_text(encoding="utf8")
    config.write_text(baseline + '\n[process_mounts]\ntier0 = ["mounted-parent"]\n', encoding="utf8")
    assert REGISTRY.call("list_workflows", {}, agent_ctx)["definitions"] == []
    result = REGISTRY.call("process_manifest", {"name": "mounted-parent"}, agent_ctx)
    assert result.get("refused") == "PERSON_CONFIRMS"
    assert REGISTRY.call("run_pipeline", {"name": "mounted-parent"}, agent_ctx).get("refused") == "PERSON_CONFIRMS"
    config.write_text(baseline + '\n[process_mounts]\ntier0 = ["mounted-parent", "mounted-child"]\n', encoding="utf8")
    clone = library.save(child.replace("mounted-child", "duplicate-child"), accepted_by_person=True)
    assert clone["reused"] == "mounted-child"
    assert [row["name"] for row in REGISTRY.call("list_workflows", {}, agent_ctx)["definitions"]] == [
        "mounted-child", "mounted-parent"]
    assert REGISTRY.call("run_pipeline", {"name": "mounted-parent"}, agent_ctx)["status"] == "finished"


def test_nonrepository_trace_proposal_requires_acceptance_then_reuses_repertoire(vault):
    from resource_librarian.session import SessionStore
    from resource_librarian.work_context import Artifacts
    from test_sessions import Model

    model = Model(vault)
    model.ok("open_session", purpose="apply", question="read the scheduler dossier")
    (vault.root / "dossier.txt").write_text("A local scheduler retains pending messages.", encoding="utf-8")
    model.ok("read_file", path="dossier.txt")
    calls = [row for row in SessionStore(vault).events(model.ctx.session) if row["type"] == "call"]
    selection = [next(index for index, call in enumerate(calls, 1) if call["tool"] == "read_file")]
    proposal = model.ok("draft_workflow_from_trace", name="dossier-read",
                        purpose="Read the picked dossier", call_numbers=selection)
    assert not proposal["accepted"]
    receipt = Artifacts(vault).get(proposal["source_trace"])
    assert receipt["source_session"] == model.ctx.session
    assert len(receipt["selected_calls"][0]["event_hash"]) == 24
    assert "dossier.txt" not in (vault.root / proposal["saved"]).read_text(encoding="utf-8")
    person = Context(tier="curate", vault=vault, extras={"caller_kind": "person"})
    refused = REGISTRY.call("run_workflow", {"name": "dossier-read",
                            "inputs": {"step1_path": "dossier.txt"}}, model.ctx)
    assert refused.get("refused") == "PERSON_CONFIRMS", refused
    assert REGISTRY.call("accept_workflow", {"name": "dossier-read"}, person)["accepted"]
    done = REGISTRY.call("run_workflow", {"name": "dossier-read",
                         "inputs": {"step1_path": "dossier.txt"}}, model.ctx)
    assert done["status"] == "finished"
    assert "pending messages" in done["outputs"]["result"]["text"]
    handoff = Artifacts(vault).get(done["handoff"])
    assert handoff["process"] == "dossier-read"
    assert handoff["definition_digest"] == receipt["proposal_digest"]
    reused = model.ok("draft_workflow_from_trace", name="dossier-review",
                      purpose="Read the same input", call_numbers=selection)
    assert reused["reused"] == "dossier-read"


def test_process_recovers_large_source_bytes_without_hiding_staleness(vault, monkeypatch):
    from resource_librarian import workflows
    import yaml

    root = vault.root / "large-dossier.txt"
    original = "Document passage. " * 1600
    root.write_text(original, encoding="utf-8")
    definition = {"workflow": "large-dossier", "purpose": "Read a long dossier", "handoff": True,
                  "steps": [{"id": "dossier", "action": "read_file",
                             "args": {"path": root.name, "max_chars": 40000}},
                            {"id": "next", "action": "list_files", "args": {}}],
                  "outputs": {"dossier": {"from": "steps.dossier.text"}}}
    library = workflows.Library(vault)
    library.save(yaml.safe_dump(definition), accepted_by_person=True)
    caller = Context(vault=vault, tier="contribute")

    def interrupted():
        runner = workflows.Runner(library, caller)
        actual = runner._one

        def pause(step, scope, key):
            if key == "next":
                raise workflows.RunPaused(key, {"reason": "fixture interruption"})
            return actual(step, scope, key)

        monkeypatch.setattr(runner, "_one", pause)
        return runner.start("large-dossier"), runner.memo["dossier"]["text"]

    result, delivered = interrupted()
    assert result["status"] == "paused" and len(delivered) > 20000
    assert workflows.Runner(library, caller).resume(result["run"])["outputs"]["dossier"] == delivered

    result, _ = interrupted()
    root.write_text("changed " + original, encoding="utf-8")
    with pytest.raises(workflows.DefinitionError, match="has changed or cannot be re-entered"):
        workflows.Runner(library, caller).resume(result["run"])
