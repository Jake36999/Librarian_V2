"""Work records survive replay; replay never grants authority or re-dispatches."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import threading
import time

import pytest

from resource_librarian import tools  # noqa: F401
from resource_librarian.model_invocation import InvocationRuntime
from resource_librarian.providers import OpenAICompatible, Reply
from resource_librarian.registry import Context, REGISTRY
from resource_librarian.work_context import Artifacts, assemble, check_extracts, discover
from resource_librarian.work_execution import land
from resource_librarian.work_ledger import WorkError, WorkLedger, digest
from resource_librarian.work_service import WorkService


def spec():
    return {"objective": "Extract evidence", "owner": "person", "type": "research_extraction",
            "acceptance": ["a useful exact extract from every source"],
            "sources": [{"id": "a", "reason": "required evidence", "tool": "read_file",
                         "arguments": {"path": "evidence.txt"}}],
            "budget": {"usd": 1, "seconds": 60, "calls": 10, "output_tokens": 1024}}


def person(vault):
    return Context(tier="curate", vault=vault, extras={"caller_kind": "person"})


def test_create_is_durable_and_reconnect_idempotent(vault):
    a = Context(tier="contribute", vault=vault, session="old", extras={"caller_kind": "mcp"})
    b = Context(tier="contribute", vault=vault, session="new", extras={"caller_kind": "mcp"})
    first = WorkService(vault).create(a, spec(), "request")
    assert WorkService(vault).create(b, spec(), "request") == first
    assert WorkService(vault).get(first["id"])["status"] == "draft"
    assert len(WorkService(vault).list()["tickets"]) == 1
    with pytest.raises(WorkError, match="CONFLICT"):
        WorkService(vault).create(b, {**spec(), "objective": "different"}, "request")


def test_delete_sqlite_rebuilds_without_execution(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    service.list()
    service.ledger.index.unlink()
    assert WorkService(vault).get(ticket["id"])["status"] == "draft"
    assert service.ledger.index.exists()
    assert not service._threads


def test_rewind_and_tampering_are_detected(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    first = service.ledger.path.read_bytes()
    service.update(person(vault), ticket["id"], ticket["version"], {"objective": "new"}, "edit")
    service.ledger.path.write_bytes(first)
    with pytest.raises(WorkError, match="REWOUND"):
        service.list()
    service.ledger.path.write_bytes(first.replace(b'Extract evidence', b'Changed evidence'))
    with pytest.raises(WorkError, match="INTEGRITY"):
        service.list()


def test_incomplete_tail_retained_and_no_append(vault):
    service = WorkService(vault)
    service.create(person(vault), spec(), "new")
    with service.ledger.path.open("ab") as f:
        f.write(b'{"partial":')
    damaged = service.ledger.path.read_bytes()
    with pytest.raises(WorkError, match="incomplete tail"):
        service.create(person(vault), spec(), "another")
    assert service.ledger.path.read_bytes() == damaged


def test_concurrent_request_is_single_transaction(vault):
    results = []
    def create():
        results.append(WorkService(vault).create(person(vault), spec(), "same"))
    threads = [threading.Thread(target=create) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(results) == 6 and len({r["id"] for r in results}) == 1
    assert len(WorkLedger(vault).path.read_text(encoding="utf-8").splitlines()) == 1


def test_stale_update_and_agent_approval_fail(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    with pytest.raises(WorkError, match="VERSION"):
        service.update(person(vault), ticket["id"], 0, {"objective": "wrong"}, "edit")
    from resource_librarian.rules import Refusal
    with pytest.raises(Refusal):
        service.approve(Context(tier="contribute", vault=vault, extras={"caller_kind": "mcp"}),
                        ticket["id"], ticket["version"], "forged", "approve")


class Worker(OpenAICompatible):
    def __init__(self, model, answers):
        super().__init__(model=model, name="test", base_url="https://example.invalid/v1")
        self.answers, self.calls = iter(answers), 0

    def chat_cancellable(self, system, messages, tools, max_tokens=4096, temperature=None, cancel=None):
        self.calls += 1
        answer = next(self.answers)
        if isinstance(answer, Exception):
            raise answer
        reply = Reply(text=answer, model=self.model,
                      usage={"input_tokens": 100, "output_tokens": 100, "estimated_cost_usd": .001})
        reply.effective_request = {"model": self.model, "max_tokens": max_tokens}
        return reply


def configured(vault, answers=None):
    ctx = person(vault)
    workers = {"lead": Worker("lead-test", ["Plan: extract each source and verify it"]),
               "research_helper": Worker("worker-test", answers or [json.dumps({
                   "extracts": [{"source_id": "a", "quote": "Evidence is useful.", "locator": "line 1", "use": "supports finding"}],
                   "findings": ["supported"], "counterevidence": [], "gaps": []})]),
               "oracle": Worker("oracle-test", ['{"accepted":true,"coverage_complete":true,"findings":[]}']),
               "repair": Worker("doctor-test", [])}
    ctx.extras.update(invocation_runtime=InvocationRuntime(), work_route=lambda role, context: {
        "provider": workers[role], "rate_card": {"input_per_1m": 1, "output_per_1m": 1},
        "context_tokens": 100000, "output_tokens": 1024})
    service = WorkService(vault, context_factory=lambda: ctx)
    ctx.extras["work_service"] = service
    (vault.root / "evidence.txt").write_text("Evidence is useful.\n", encoding="utf-8")
    return service, ctx, workers


def wait(service, ticket_id):
    thread = service._threads.get(ticket_id)
    if thread:
        thread.join(10)
        assert not thread.is_alive()
    return service.get(ticket_id)


def test_real_ticket_research_chain(vault):
    service, ctx, workers = configured(vault)
    ticket = service.create(ctx, spec(), "new")
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    ticket = wait(service, ticket["id"])
    assert ticket["status"] == "awaiting_approval", ticket
    service.approve(ctx, ticket["id"], ticket["version"], ticket["proposal"]["sha256"], "approve")
    ticket = wait(service, ticket["id"])
    assert ticket["status"] == "completed", ticket
    assert ticket["outcome"] == "verified_extracts"
    assert ticket["usage"]["calls"] == 3
    assert ticket["usage"]["reserved_usd"] == pytest.approx(0)
    assert service.artifacts.get(ticket["result"])["review"]["accepted"]
    assert workers["research_helper"].calls == 1
    assert service.ledger.events(ticket["id"])["cursor"] > 1


def test_empty_final_recovers_once(vault):
    service, ctx, workers = configured(vault, ["", "final"])
    ticket = service.create(ctx, spec(), "new")
    assert service.call(ticket["id"], ctx, "research_helper", "system", "question", planning=True) == "final"
    assert workers["research_helper"].calls == 2
    assert service.get(ticket["id"])["usage"]["calls"] == 2


def test_unknown_call_cost_keeps_reservation(vault):
    from resource_librarian.providers import ProviderError
    service, ctx, _ = configured(vault, [ProviderError("timeout", category="provider_transient")])
    ticket = service.create(ctx, spec(), "new")
    with pytest.raises(ProviderError):
        service.call(ticket["id"], ctx, "research_helper", "system", "question", planning=True)
    t = service.get(ticket["id"])
    assert t["usage"]["reserved_usd"] > 0
    assert t["attempts"][0]["status"] == "uncertain"
    assert t["attempts"][0]["cost_usd"] is None


def test_original_text_and_all_source_gaps(vault):
    ctx = person(vault)
    (vault.root / "broken.py").write_text("def invalid(:\n", encoding="utf-8")
    sources = [{"id": "py", "reason": "review syntax", "arguments": {"path": "broken.py"}},
               {"id": "missing", "reason": "required", "arguments": {"path": "missing.ts"}}]
    result = assemble(ctx, sources)
    assert not result["complete"] and result["required_gaps"] == ["missing"]
    assert result["sources"][0]["parse_status"] == "parse_failed; original_text_available"
    assert result["sources"][0]["original_sha256"]


def test_secret_file_and_path_escape_never_supplied(vault):
    ctx = person(vault)
    (vault.root / ".env").write_text("secret", encoding="utf-8")
    result = assemble(ctx, [{"id": "env", "reason": "bad", "arguments": {"path": ".env"}},
                            {"id": "escape", "reason": "bad", "arguments": {"path": "../outside"}}])
    assert set(result["required_gaps"]) == {"env", "escape"}


def test_extract_coverage_and_verbatim_check():
    context = {"sources": [{"id": "a", "status": "supplied", "required": True, "text": "true passage"},
                            {"id": "b", "status": "supplied", "required": True, "text": "other"}]}
    errors = check_extracts(context, {"extracts": [{"source_id": "a", "quote": "invented", "locator": "line 1"}]})
    assert len(errors) == 3


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), "-c", "user.name=test", "-c",
                             "user.email=test@example.invalid", *args], check=True, capture_output=True, text=True)
    return result.stdout.strip()


def test_local_landing_preserves_candidate_when_target_dirty(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    (repo / "a.txt").write_text("base\n")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "checkout", "-b", "candidate")
    (repo / "a.txt").write_text("candidate\n")
    git(repo, "commit", "-am", "candidate")
    candidate = git(repo, "rev-parse", "HEAD")
    git(repo, "checkout", "main")
    (repo / "a.txt").write_text("person's dirty change\n")
    with pytest.raises(WorkError, match="dirty"):
        land(repo, candidate, "main", base)
    assert git(repo, "rev-parse", "main") == base
    assert git(repo, "rev-parse", "candidate") == candidate
    (repo / "a.txt").write_text("base\n")
    assert land(repo, candidate, "main", base)["outcome"] == "landed"
    assert land(repo, candidate, "main", base)["commit"] == candidate


def test_artifact_integrity_and_read_result_paging(vault):
    ref = Artifacts(vault).put({"text": "x" * 3000})
    out = REGISTRY.call("read_result", {"handle": ref, "max_chars": 40}, person(vault))
    assert out["next_offset"] == 40 and not out["complete"]
    path = Artifacts(vault).folder / (ref[5:] + ".json")
    path.write_text("{}")
    with pytest.raises(WorkError, match="INTEGRITY"):
        Artifacts(vault).get(ref)


def test_approval_retry_cannot_dispatch_completed_work_again(vault):
    service, ctx, workers = configured(vault)
    ticket = service.create(ctx, spec(), "new")
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    planned = wait(service, ticket["id"])
    args = (ctx, ticket["id"], planned["version"], planned["proposal"]["sha256"], "approve")
    service.approve(*args)
    assert wait(service, ticket["id"])["status"] == "completed"
    service.approve(*args)
    time.sleep(.05)
    assert workers["research_helper"].calls == 1
    assert service.get(ticket["id"])["status"] == "completed"


def test_update_archives_old_completion_and_returns_to_planning(vault):
    service, ctx, _ = configured(vault)
    ticket = service.create(ctx, spec(), "new")
    ticket = service._record(ticket["id"], status="completed", result="work:" + "a" * 64,
                              outcome="verified_extracts", approval={"by": "person"})
    edited = service.update(ctx, ticket["id"], ticket["version"], {"objective": "A different result"}, "edit")
    assert edited["status"] == "planning" and edited["approval"] is None
    assert edited["result"] is None and edited["outcome"] == ""
    assert edited["generation"] == 2
    assert edited["prior_artifacts"][-1]["result"] == ticket["result"]


def test_missing_role_prevents_planning_spend(vault):
    service, ctx, workers = configured(vault)
    del workers["oracle"]
    ticket = service.create(ctx, spec(), "new")
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    blocked = wait(service, ticket["id"])
    assert blocked["status"] == "blocked" and "PREREQUISITES" in blocked["reason"]
    assert blocked["usage"]["calls"] == 0
    assert workers["lead"].calls == 0


def test_provider_429_retries_are_separate_settled_attempts(vault):
    from resource_librarian.providers import ProviderError
    error = ProviderError("rate limited", category="provider_rate_limited")
    error.status_code, error.retry_after = 429, 0
    service, ctx, worker = configured(vault, [error, "done"])
    ticket = service.create(ctx, spec(), "new")
    assert service.call(ticket["id"], ctx, "research_helper", "system", "prompt", planning=True) == "done"
    ticket = service.get(ticket["id"])
    assert ticket["usage"]["calls"] == 2
    assert ticket["usage"]["reserved_usd"] == 0
    assert ticket["attempts"][0]["cost_usd"] == 0
    assert len({a["round_id"] for a in ticket["attempts"]}) == 1


def test_bad_line_locator_is_not_accepted():
    context = {"sources": [{"id": "a", "status": "supplied", "required": True, "text": "first\ntrue quote"}]}
    errors = check_extracts(context, {"extracts": [{"source_id": "a", "quote": "true quote", "locator": "line 1"}]})
    assert errors and "locator" in errors[0]


def test_corrupt_derived_cache_is_rebuilt(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    service.ledger.index.parent.mkdir(exist_ok=True, parents=True)
    service.ledger.index.write_bytes(b"not a database")
    assert service.get(ticket["id"])["id"] == ticket["id"]


def test_work_commission_survives_a_new_mcp_session(vault):
    from datetime import datetime, timedelta, timezone
    from resource_librarian.commissions import CommissionStore, inputs_digest
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    store = CommissionStore(vault)
    grant = store.create(person(vault), process="work-ticket", inputs={
        "ticket_id": ticket["id"], "spec_sha256": digest(ticket["spec"])},
        permitted_decisions=[], allowed_tools=["work_approve"],
        expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(), step_budget=10,
        spend_ceiling_usd=1)
    for session in ("before", "after"):
        ctx = Context(tier="contribute", vault=vault, session=session,
            extras={"caller_kind": "mcp", "commission_id": grant["commission_id"], "work_ticket_id": ticket["id"]})
        assert store.authorize(ctx, process="work-ticket", tool="work_approve")
    once = store.consume(grant["commission_id"], request_id="attempt-1")
    twice = store.consume(grant["commission_id"], request_id="attempt-1")
    assert once["steps_used"] == twice["steps_used"] == 1


def test_work_role_gate_requires_three_intact_matching_observations(vault, tmp_path):
    from resource_librarian.hosts import QualificationStore
    from resource_librarian.work_qualification import require, CONTRACT
    store = QualificationStore(tmp_path / "qualifications.json")
    fp = {"compatibility": "fixture", "behavior": "fixture"}
    with pytest.raises(WorkError, match="three passing"):
        require(store, host_id="h", model="m", role="oracle", fingerprints=fp, effort="high")
    for repeat in range(1, 4):
        measured = {"role": "oracle", "model": "m", "configured_effort": "high", "passed": True, "repeat": repeat}
        reference = Artifacts(vault).put({"qualification": measured})
        store.record(host_id="h", model_id="m", role="oracle", level="L2", outcome="pass",
            compatibility_fingerprint="fixture", behavior_fingerprint="fixture", scenario=CONTRACT,
            artifact=str(Artifacts(vault).folder / (reference[5:] + ".json")), probe_validation=measured)
    assert len(require(store, host_id="h", model="m", role="oracle", fingerprints=fp, effort="high")) == 3


def test_packaged_and_documented_work_schemas_match():
    root = Path(__file__).resolve().parents[1]
    assert json.loads((root / "docs/schemas/delegation-work-package.schema.json").read_text()) == json.loads(
        (root / "src/resource_librarian/development/delegation-work-package.schema.json").read_text())


@pytest.mark.parametrize("repeat", range(3))
def test_six_source_research_repeated_without_coverage_loss(vault, repeat):
    service, ctx, workers = configured(vault)
    request = spec()
    request["sources"] = []
    extracts = []
    for i in range(6):
        name = f"source-{i}.txt"
        quote = f"Source {i} supplies independent evidence."
        (vault.root / name).write_text(quote + "\n", encoding="utf-8")
        request["sources"].append({"id": name, "reason": "required source", "arguments": {"path": name}})
        extracts.append({"source_id": name, "quote": quote, "locator": "line 1", "use": "relevant evidence"})
    workers["research_helper"].answers = iter([json.dumps({"extracts": extracts, "findings": [], "gaps": []})])
    ticket = service.create(ctx, request, f"repeat-{repeat}")
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    ticket = wait(service, ticket["id"])
    service.approve(ctx, ticket["id"], ticket["version"], ticket["proposal"]["sha256"], "approve")
    ticket = wait(service, ticket["id"])
    assert ticket["status"] == "completed", ticket
    result = service.artifacts.get(ticket["result"])
    assert len(result["extracts"]) == 6
    assert all(item["locator_verified"] for item in result["extracts"])


def test_restart_reuses_a_durable_result_without_another_worker(vault):
    service, ctx, workers = configured(vault)
    ticket = service.create(ctx, spec(), "new")
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    ticket = wait(service, ticket["id"])
    service.approve(ctx, ticket["id"], ticket["version"], ticket["proposal"]["sha256"], "approve")
    ticket = wait(service, ticket["id"])
    assert ticket["status"] == "completed"
    service._record(ticket["id"], status="validating")  # crash after durable result, before terminal event
    recovered = WorkService(vault, context_factory=lambda: ctx)
    ctx.extras["work_service"] = recovered
    recovered.recover()
    assert wait(recovered, ticket["id"])["status"] == "completed"
    assert workers["research_helper"].calls == 1 and workers["oracle"].calls == 1
