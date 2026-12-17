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
from resource_librarian.app import App
from resource_librarian.keys import KeyStore
from resource_librarian.model_invocation import InvocationRuntime
from resource_librarian.providers import OpenAICompatible, Reply
from resource_librarian.registry import Context, REGISTRY
from resource_librarian.work_context import Artifacts, assemble, check_extracts, discover
from resource_librarian.work_execution import land
from resource_librarian.work_ledger import WorkError, WorkLedger, digest
from resource_librarian.work_service import WorkService
from resource_librarian.init import init
from resource_librarian.vault import Vault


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


def test_work_state_is_isolated_between_two_libraries(vault, tmp_path):
    second_root = tmp_path / "second-library"
    init(second_root, name="Second Test Vault")
    second_vault = Vault(second_root)
    first_core = App(vault, coordinate=True, keys=KeyStore(use_keyring=False), broker_timeout=5)
    second_core = App(second_vault, coordinate=True, keys=KeyStore(use_keyring=False),
                      broker_timeout=5)
    try:
        first_service, second_service = first_core._work_service(), second_core._work_service()

        first = first_service.create(person(vault), spec(), "same-request")
        second = second_service.create(person(second_vault), spec(), "same-request")

        assert first_service.ledger.path != second_service.ledger.path
        assert first_service.list()["tickets"] == [first_service.summary(first)]
        assert second_service.list()["tickets"] == [second_service.summary(second)]
        with pytest.raises(WorkError, match="unknown work ticket"):
            first_service.get(second["id"])
        with pytest.raises(WorkError, match="unknown work ticket"):
            second_service.get(first["id"])

        first_service.update(person(vault), first["id"], first["version"],
                             {"objective": "First library only"}, "first-library-edit")
        assert first_service.get(first["id"])["spec"]["objective"] == "First library only"
        assert second_service.get(second["id"])["spec"]["objective"] == spec()["objective"]
    finally:
        assert second_core.close_runtime() is True
        assert first_core.close_runtime() is True


def test_delete_sqlite_rebuilds_without_execution(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    service.list()
    service.ledger.index.unlink()
    assert WorkService(vault).get(ticket["id"])["status"] == "draft"
    assert service.ledger.index.exists()
    assert not service._threads


def test_sqlite_rebuild_does_not_replay_uncertain_approved_work(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    reservation = 0.125
    attempt = {"id": "attempt-uncertain", "role": "lead", "status": "uncertain",
               "reservation_usd": reservation, "cost_usd": None}
    service._record(ticket["id"], status="queued", approval={"by": "person"},
                    attempts=[attempt], usage={"calls": 1, "spent_usd": 0.0,
                                              "reserved_usd": reservation, "active_seconds": 0})
    before = service.get(ticket["id"])
    ledger_before = service.ledger.path.read_bytes()
    service.ledger.index.unlink()

    rebuilt = WorkLedger(vault).read()["tickets"][ticket["id"]]

    assert service.ledger.index.exists()
    assert service.ledger.path.read_bytes() == ledger_before
    assert rebuilt["status"] == "queued"
    assert rebuilt["approval"] == before["approval"]
    assert rebuilt["attempts"] == [attempt]
    assert rebuilt["usage"]["reserved_usd"] == reservation
    assert not service._threads


def test_sqlite_rebuild_does_not_restore_withdrawn_approval(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    reservation = 0.125
    attempt = {"id": "attempt-uncertain", "role": "lead", "status": "uncertain",
               "reservation_usd": reservation, "cost_usd": None}
    service._record(ticket["id"], status="queued", approval={"by": "person"},
                    attempts=[attempt], usage={"calls": 1, "spent_usd": 0.0,
                                              "reserved_usd": reservation, "active_seconds": 0})
    approved_prefix = service.ledger.path.read_bytes()
    service._record(ticket["id"], status="running")
    service.ledger.path.write_bytes(approved_prefix)  # scratch-vault rewind
    reconciliation = service.ledger.reconcile("person", "test rewind before index rebuild")
    assert reconciliation["withdrawn"] == [ticket["id"]]
    before = service.get(ticket["id"])
    assert before["status"] == "blocked" and before["approval"] is None
    assert before["attempts"] == [attempt]
    assert before["usage"]["reserved_usd"] == reservation
    ledger_before = service.ledger.path.read_bytes()
    service.ledger.index.unlink()

    rebuilt = WorkLedger(vault).read()["tickets"][ticket["id"]]

    assert service.ledger.index.exists()
    assert service.ledger.path.read_bytes() == ledger_before
    assert rebuilt["status"] == "blocked" and rebuilt["approval"] is None
    assert rebuilt["attempts"] == [attempt]
    assert rebuilt["usage"]["reserved_usd"] == reservation
    assert not service._threads


def test_rewind_and_tampering_are_detected(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    first = service.ledger.path.read_bytes()
    service.update(person(vault), ticket["id"], ticket["version"], {"objective": "new"}, "edit")
    service.ledger.path.write_bytes(first)
    # Reads keep working and say what is wrong; every mutation refuses.
    assert service.ledger.read()["integrity"].startswith("WORK_LEDGER_REWOUND")
    assert service.list()["tickets"][0]["id"] == ticket["id"]
    with pytest.raises(WorkError, match="REWOUND"):
        service.create(person(vault), spec(), "after-rewind")
    service.ledger.path.write_bytes(first.replace(b'Extract evidence', b'Changed evidence'))
    assert service.ledger.read()["integrity"].startswith("WORK_LEDGER_INTEGRITY")
    with pytest.raises(WorkError, match="INTEGRITY"):
        service.create(person(vault), spec(), "after-tamper")


def test_incomplete_tail_retained_and_no_append(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    with service.ledger.path.open("ab") as f:
        f.write(b'{"partial":')
    damaged = service.ledger.path.read_bytes()
    with pytest.raises(WorkError, match="incomplete tail"):
        service.create(person(vault), spec(), "another")
    assert service.ledger.path.read_bytes() == damaged
    # The valid history stays readable while the tail waits for reconciliation.
    assert service.get(ticket["id"])["status"] == "draft"
    assert "incomplete tail" in service.ledger.events()["integrity"]


def test_reconcile_quarantines_a_damaged_tail_and_keeps_authority(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    service._record(ticket["id"], approval={"by": "person"})
    with service.ledger.path.open("ab") as f:
        f.write(b'{"partial":')
    outcome = service.ledger.reconcile("person", "power cut during a write")
    assert outcome["reconciled"] and outcome["withdrawn"] == []
    quarantined = vault.root / outcome["quarantined"]
    assert quarantined.read_bytes() == b'{"partial":'
    assert service.ledger.read()["integrity"] == ""
    # An unacknowledged tail never held authority, so the approval stands.
    assert service.get(ticket["id"])["approval"] == {"by": "person"}
    assert service.create(person(vault), spec(), "after")["id"]
    events = [e for row in service.ledger.events()["events"] for e in row["events"]]
    assert any(e["type"] == "ledger_reconciled" and e["quarantined"] for e in events)
    assert service.ledger.reconcile("person", "again") == {"reconciled": False,
                                                            "detail": "the ledger is intact"}


def test_complete_malformed_ledger_record_quarantines_suffix_and_keeps_prefix(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    prefix = service.ledger.path.read_bytes()
    damaged = b'{"sequence":2,"sha256":"not-a-valid-transaction"}\n'
    with service.ledger.path.open("ab") as handle:
        handle.write(damaged)

    assert service.get(ticket["id"])["status"] == "draft"
    assert "invalid record" in service.ledger.events()["integrity"]
    before_reconcile = service.ledger.path.read_bytes()
    with pytest.raises(WorkError, match="invalid record"):
        service.create(person(vault), spec(), "blocked-before-reconcile")
    assert service.ledger.path.read_bytes() == before_reconcile

    outcome = service.ledger.reconcile("person", "malformed complete suffix")
    assert outcome["reconciled"] and not outcome["withdrawn"]
    assert (vault.root / outcome["quarantined"]).read_bytes() == damaged
    rows = service.ledger.events()["events"]
    reconciled = [event for row in rows for event in row["events"]
                  if event["type"] == "ledger_reconciled"]
    assert reconciled[-1]["valid_sequence"] == 1
    assert service.ledger.path.read_bytes().startswith(prefix)
    assert service.get(ticket["id"])["status"] == "draft"
    assert not service._threads


def test_reconcile_after_rewind_withdraws_authority(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    service._record(ticket["id"], status="queued", approval={"by": "person"})
    first = service.ledger.path.read_bytes()
    service._record(ticket["id"], status="running")
    service.ledger.path.write_bytes(first)
    outcome = service.ledger.reconcile("person", "restored an older vault")
    assert outcome["withdrawn"] == [ticket["id"]]
    restored = service.get(ticket["id"])
    assert restored["status"] == "blocked" and restored["approval"] is None
    assert "approve again" in restored["reason"]


def test_git_rewind_of_work_ledger_keeps_runtime_watermark_and_withdraws_authority(vault):
    root = str(vault.root)
    subprocess.run(["git", "init", "--quiet", root], check=True)
    subprocess.run(["git", "-C", root, "config", "user.name", "Librarian QA"], check=True)
    subprocess.run(["git", "-C", root, "config", "user.email", "qa@example.invalid"], check=True)

    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    service._record(ticket["id"], status="queued", approval={"by": "person"})
    ledger_rel = ".librarian/work/events.jsonl"
    subprocess.run(["git", "-C", root, "add", "-f", "--", ledger_rel], check=True)
    subprocess.run(["git", "-C", root, "commit", "--quiet", "--no-gpg-sign", "-m",
                    "approved work ledger prefix"], check=True)

    # Advance the runtime watermark past the committed Git snapshot, then
    # restore only the tracked ledger file to that older revision.
    service._record(ticket["id"], status="running")
    subprocess.run(["git", "-C", root, "checkout", "HEAD", "--", ledger_rel], check=True)
    assert service.ledger.read()["integrity"].startswith("WORK_LEDGER_REWOUND")
    assert service.get(ticket["id"])["approval"] == {"by": "person"}

    outcome = service.ledger.reconcile("person", "restored the prior Git version")
    assert outcome["withdrawn"] == [ticket["id"]]
    restored = service.get(ticket["id"])
    assert restored["status"] == "blocked" and restored["approval"] is None
    assert "approve again" in restored["reason"]


def test_missing_checkpoint_on_existing_history_needs_reconcile(vault):
    service = WorkService(vault)
    ticket = service.create(person(vault), spec(), "new")
    service.ledger.watermark.unlink()
    assert service.ledger.read()["integrity"].startswith("WORK_LEDGER_UNANCHORED")
    with pytest.raises(WorkError, match="UNANCHORED"):
        service.create(person(vault), spec(), "copied-vault")
    service.ledger.reconcile("person", "vault copied to a new machine")
    assert service.get(ticket["id"])["status"] == "draft"  # a draft holds no authority
    assert service.create(person(vault), spec(), "copied-vault")["id"]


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


def test_concurrent_distinct_requests_commit_contiguous_ledger(vault):
    barrier = threading.Barrier(6)
    results = []

    def create(index):
        barrier.wait()
        results.append(WorkService(vault).create(person(vault), spec(), f"distinct-{index}"))

    threads = [threading.Thread(target=create, args=(index,)) for index in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    ledger = WorkLedger(vault)
    events = ledger.events()
    assert len(results) == 6 and len({row["id"] for row in results}) == 6
    assert not events.get("integrity")
    assert [row["sequence"] for row in events["events"]] == list(range(1, 7))
    assert len(ledger.read()["tickets"]) == 6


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
    def __init__(self, model, answers, served=None):
        super().__init__(model=model, name="test", base_url="https://example.invalid/v1")
        self.answers, self.calls, self.seen, self.served = iter(answers), 0, [], served

    def chat_cancellable(self, system, messages, tools, max_tokens=4096, temperature=None, cancel=None):
        self.calls += 1
        self.seen.append(copy.deepcopy(messages))
        answer = next(self.answers)
        if isinstance(answer, Exception):
            raise answer
        reply = Reply(text=answer, model=self.served or self.model,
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
        thread.join(30)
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


def test_landing_refuses_a_moved_target_and_a_non_descendant(tmp_path):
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
    git(repo, "checkout", "--orphan", "unrelated")
    git(repo, "commit", "-m", "unrelated root")
    unrelated = git(repo, "rev-parse", "HEAD")
    git(repo, "checkout", "main")
    (repo / "b.txt").write_text("someone else\n")
    git(repo, "add", "b.txt")
    git(repo, "commit", "-m", "moved")
    with pytest.raises(WorkError, match="target moved"):
        land(repo, candidate, "main", base)
    moved = git(repo, "rev-parse", "main")
    with pytest.raises(WorkError, match="does not descend"):
        land(repo, unrelated, "main", moved)
    assert git(repo, "rev-parse", "main") == moved
    assert git(repo, "rev-parse", "candidate") == candidate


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


def test_six_source_research_retains_counterevidence_and_marks_unsupported_claim(vault):
    service, ctx, workers = configured(vault)
    request = spec()
    request["acceptance"] = ["retain exact source coverage, disagreement, and unsupported claims"]
    request["sources"] = []
    quotes = [
        "Trial A reported a 12% µg-adjusted improvement.",
        "Trial B reported a smaller improvement after six weeks.",
        "The cohort's outcome improved on the primary measure.",
        "Participants reported fewer symptoms — with wide uncertainty.",
        "Trial E found no measurable benefit for the primary outcome.",
        "No participants under 18 were enrolled.",
    ]
    for i, quote in enumerate(quotes):
        name = f"counter-source-{i}.txt"
        (vault.root / name).write_text(quote + "\n", encoding="utf-8")
        request["sources"].append({"id": f"s{i}", "reason": "required research source",
                                   "arguments": {"path": name}})
    valid = {
        "extracts": [{"source_id": f"s{i}", "quote": quote, "locator": "line 1",
                      "use": "reported outcome"} for i, quote in enumerate(quotes)],
        "findings": ["Trials A-D report some improvement; Trial E is direct counterevidence."],
        "counterevidence": [{"source_id": "s4", "quote": quotes[4], "locator": "line 1",
                             "against": "a universal benefit claim"}],
        "gaps": ["Effectiveness in children is unsupported; source s5 enrolled no participants under 18."],
    }
    unsafe = {**valid, "findings": [*valid["findings"], "The treatment is proven effective in children."],
              "counterevidence": [], "gaps": []}
    workers["lead"].answers = iter(["Plan: inspect all six sources and compare results."] * 2)
    workers["research_helper"].answers = iter([json.dumps(valid, ensure_ascii=False),
                                                json.dumps(unsafe, ensure_ascii=False)])
    workers["oracle"].answers = iter([
        '{"accepted":true,"coverage_complete":true,"findings":[]}',
        '{"accepted":false,"coverage_complete":false,"findings":["Counterevidence omitted; child efficacy is unsupported."]}',
    ])

    def run(request_key):
        ticket = service.create(ctx, request, request_key)
        service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
        planned = wait(service, ticket["id"])
        service.approve(ctx, ticket["id"], planned["version"],
                        planned["proposal"]["sha256"], "approve")
        return wait(service, ticket["id"])

    accepted = run("counterevidence-complete")
    assert accepted["status"] == "completed", accepted
    result = service.artifacts.get(accepted["result"])
    assert len(result["source_coverage"]) == 6
    by_source = {row["source_id"]: row for row in result["source_coverage"]}
    assert by_source["s4"]["counterevidence"][0]["quote"] == quotes[4]
    assert "children is unsupported" in result["gaps"][0]
    assert all(item["locator_verified"] for item in result["extracts"])
    reviewed_prompt = json.dumps(workers["oracle"].seen[0], ensure_ascii=False)
    for quote in quotes:
        assert quote in reviewed_prompt
    assert "counterevidence" in reviewed_prompt and "children is unsupported" in reviewed_prompt

    rejected = run("counterevidence-omitted")
    assert rejected["status"] == "failed"
    assert "WORK_REVIEW_FAILED" in rejected["reason"]
    assert workers["research_helper"].calls == 2
    assert workers["oracle"].calls == 2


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


# --- takeover 1B: invocation safety -------------------------------------------------

def transient(status):
    from resource_librarian.providers import ProviderError
    error = ProviderError(f"HTTP {status}", category="provider_transient")
    error.status_code, error.retry_after = status, 0
    return error


def test_uncertain_5xx_keeps_its_reservation_and_retry_needs_fresh_headroom(vault):
    service, ctx, workers = configured(vault, [transient(503), "done"])
    ticket = service.create(ctx, spec(), "new")
    assert service.call(ticket["id"], ctx, "research_helper", "system", "prompt", planning=True) == "done"
    t = service.get(ticket["id"])
    first, second = t["attempts"]
    assert first["status"] == "uncertain" and first["cost_usd"] is None
    assert t["usage"]["reserved_usd"] == pytest.approx(first["reservation_usd"])
    assert second["status"] == "settled"
    recovery = [e for row in service.ledger.events(ticket["id"])["events"] for e in row["events"]
                if e["type"] == "recovery"]
    assert recovery and recovery[0]["delivery"] == "uncertain" and recovery[0]["status_code"] == 503

    # With room for one reservation only, the uncertain attempt blocks the retry.
    service, ctx, workers = configured(vault, [transient(503), "never sent"])
    tight = spec()
    tight["budget"]["usd"] = 0.0035
    ticket = service.create(ctx, tight, "tight")
    with pytest.raises(WorkError, match="BUDGET_EXHAUSTED"):
        service.call(ticket["id"], ctx, "research_helper", "system", "prompt", planning=True)
    assert workers["research_helper"].calls == 1


def test_retry_deadline_counts_remaining_time_not_the_whole_budget(vault):
    error = transient(429)
    error.retry_after = 2
    service, ctx, workers = configured(vault, [error, "late"])
    ticket = service.create(ctx, spec(), "new")
    service._record(ticket["id"], usage={"spent_usd": 0.0, "reserved_usd": 0.0, "calls": 0,
                                         "active_seconds": 59})
    with pytest.raises(WorkError, match="TIME_BUDGET"):
        service.call(ticket["id"], ctx, "research_helper", "system", "prompt", planning=True)
    assert workers["research_helper"].calls == 1


def test_empty_final_recovery_reaches_the_message_path(vault):
    service, ctx, workers = configured(vault, ["", "final"])
    ticket = service.create(ctx, spec(), "new")
    asked = [{"role": "user", "content": "question"}]
    reply = service.call(ticket["id"], ctx, "research_helper", "system", "question", planning=True,
                         messages=asked, return_reply=True)
    assert reply.text == "final"
    first, second = workers["research_helper"].seen
    assert first == asked and second[:-1] == asked
    assert "previous response was empty" in second[-1]["content"]


def test_model_mismatch_is_marked_and_never_reused(vault):
    service, ctx, workers = configured(vault)
    workers["research_helper"] = Worker("worker-test", ['{"extracts": []}'], served="someone-else")
    ticket = service.create(ctx, spec(), "new")
    with pytest.raises(Exception, match="MODEL_IDENTITY|model"):
        service.call(ticket["id"], ctx, "research_helper", "system", "prompt", planning=True)
    attempt = service.get(ticket["id"])["attempts"][0]
    assert attempt["model_mismatch"] is True
    events = [e for row in service.ledger.events(ticket["id"])["events"] for e in row["events"]]
    assert any(e["type"] == "model_mismatch" and e["requested"] == "worker-test" for e in events)
    from resource_librarian.work_service import usable
    assert not usable(attempt)
    # A restart that recovers responses asks the right model again instead.
    workers["research_helper"] = Worker("worker-test", ["fresh"])
    service._record(ticket["id"], recover_response=True)
    assert service.call(ticket["id"], ctx, "research_helper", "system", "prompt", planning=True) == "fresh"


def commission_for(vault, ticket, ceiling):
    from datetime import datetime, timedelta, timezone
    from resource_librarian.commissions import CommissionStore
    store = CommissionStore(vault)
    grant = store.create(person(vault), process="work-ticket", inputs={
        "ticket_id": ticket["id"], "spec_sha256": digest(ticket["spec"])},
        permitted_decisions=[], allowed_tools=["work_prepare"],
        expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(), step_budget=10,
        spend_ceiling_usd=ceiling)
    return store, grant["commission_id"]


def test_commission_spend_is_reserved_before_the_call_and_settled_after(vault):
    service, ctx, workers = configured(vault, ["done"])
    ticket = service.create(ctx, spec(), "new")
    store, commission = commission_for(vault, ticket, 1)
    ctx.extras["commission_id"] = commission
    assert service.call(ticket["id"], ctx, "research_helper", "system", "prompt", planning=True) == "done"
    row = store._row(store._load(), commission)
    assert row["spent_usd"] == pytest.approx(0.001)           # the provider's settled estimate


def test_commission_ceiling_stops_the_call_before_it_is_sent(vault):
    from resource_librarian.rules import Refusal
    service, ctx, workers = configured(vault, ["never sent"])
    ticket = service.create(ctx, spec(), "new")
    _, commission = commission_for(vault, ticket, 0.000001)
    ctx.extras["commission_id"] = commission
    with pytest.raises(Refusal, match="spend ceiling"):
        service.call(ticket["id"], ctx, "research_helper", "system", "prompt", planning=True)
    assert workers["research_helper"].calls == 0


def fallback_setup(vault, fallback_model):
    from resource_librarian.providers import ProviderError
    service, ctx, workers = configured(vault, [ProviderError("unreachable", category="provider_transport")])
    workers["fallback"] = Worker(fallback_model, ["from the fallback"])
    def route(role, context, choice=None):
        provider = workers["fallback"] if choice else workers[role]
        return {"provider": provider, "rate_card": {"input_per_1m": 1, "output_per_1m": 1},
                "context_tokens": 100000, "output_tokens": 1024}
    ctx.extras["work_route"] = route
    request = spec()
    request["fallback_routes"] = {"research_helper": [{"host_id": "h", "model": fallback_model}]}
    ticket = service.create(ctx, request, "new")
    service._record(ticket["id"], readiness={"models": {"lead": "lead-test", "research_helper": "worker-test",
                                                         "oracle": "oracle-test", "repair": "doctor-test"}})
    return service, ctx, workers, ticket


def test_listed_fallback_route_takes_over_and_is_recorded(vault):
    service, ctx, workers, ticket = fallback_setup(vault, "fallback-test")
    assert service.call(ticket["id"], ctx, "research_helper", "system", "prompt",
                        planning=True) == "from the fallback"
    events = [e for row in service.ledger.events(ticket["id"])["events"] for e in row["events"]]
    changed = [e for e in events if e["type"] == "route_changed"]
    assert changed and changed[0]["from"] == "worker-test" and changed[0]["to"] == "fallback-test"
    assert [a["model"] for a in service.get(ticket["id"])["attempts"]] == ["worker-test", "fallback-test"]


def test_fallback_that_would_break_independence_is_skipped(vault):
    from resource_librarian.providers import ProviderError
    service, ctx, workers, ticket = fallback_setup(vault, "oracle-test")
    with pytest.raises(ProviderError, match="unreachable"):
        service.call(ticket["id"], ctx, "research_helper", "system", "prompt", planning=True)
    events = [e for row in service.ledger.events(ticket["id"])["events"] for e in row["events"]]
    assert any(e["type"] == "route_skipped" and "INDEPENDENCE" in e["reason"] for e in events)
    assert workers["fallback"].calls == 0


def test_effective_request_names_the_expectation_record():
    from types import SimpleNamespace
    from resource_librarian.model_invocation import _with_expectation
    plan = SimpleNamespace(expectation_id="deepinfra-glm-53", expectation_fingerprint="abc")
    assert _with_expectation(plan, {"model": "m"}) == {"model": "m", "expectation_id": "deepinfra-glm-53",
                                                       "expectation_fingerprint": "abc"}
    assert _with_expectation(plan, {}) == {}           # no receipt, no credit


def test_parse_status_never_claims_a_parse_that_did_not_run(vault):
    files = {"notes.md": "# Title\n\ntext\n", "app.ts": "const a: number = 1;\n",
             "view.tsx": "export const V = () => <div/>;\n", "data.json": '{"a": 1}\n',
             "ok.py": "x = 1\n", "plain.txt": "words\n"}
    for name, text in files.items():
        (vault.root / name).write_text(text, encoding="utf-8")
    result = assemble(person(vault), [{"id": n, "reason": "check", "arguments": {"path": n}} for n in files])
    status = {s["id"]: s["parse_status"] for s in result["sources"]}
    assert status["ok.py"] == "parsed_python" and status["data.json"] == "parsed_json"
    assert status["notes.md"] == status["plain.txt"] == "decoded_text; structure_not_parsed"
    assert status["app.ts"].startswith("not_parsed: no parser")
    assert status["view.tsx"].startswith("not_parsed: no parser")
    assert all(s["text"] for s in result["sources"])          # original text always delivered


def test_context_scope_override_secret_and_parse_results_are_explicit(vault):
    subprocess.run(["git", "init", "--quiet", str(vault.root)], check=True)
    (vault.root / ".gitignore").write_text("ignored.txt\n", encoding="utf-8")
    (vault.root / "ignored.txt").write_text("Explicitly selected ignored material.\n", encoding="utf-8")
    (vault.root / ".env").write_text("password=FAKE_SECRET_DO_NOT_ARCHIVE_9281\n", encoding="utf-8")
    (vault.root / "broken.py").write_text("def invalid(:\n", encoding="utf-8")
    (vault.root / "valid.py").write_text("value = 'ok'\n", encoding="utf-8")
    (vault.root / "app.ts").write_text("const label: string = '漢字 — 🙂';\n", encoding="utf-8")
    (vault.root / "view.tsx").write_text("export const V = () => <div>漢字🙂</div>;\n", encoding="utf-8")
    (vault.root / "notes.md").write_text("# Notes\n\nMultilingual: 漢字 — 🙂\n", encoding="utf-8")
    sources = [
        {"id": "ignored", "reason": "explicit selection", "arguments": {"path": "ignored.txt"}},
        {"id": "override", "reason": "verify an explicit exception", "ignored_override": "owner-selected fixture", "arguments": {"path": "ignored.txt"}},
        {"id": "secret", "reason": "should remain excluded", "arguments": {"path": ".env"}},
        *[{"id": name, "reason": "check parser and preserve original text", "arguments": {"path": name}}
          for name in ("broken.py", "valid.py", "app.ts", "view.tsx", "notes.md")],
    ]

    result = assemble(person(vault), sources)
    entries = {source["id"]: source for source in result["sources"]}

    assert not result["complete"] and set(result["required_gaps"]) == {"ignored", "secret"}
    assert entries["ignored"]["status"] == "missing"
    assert "ignored_override" in entries["ignored"]["gap"]
    assert entries["override"]["status"] == "supplied"
    assert entries["override"]["ignored_override"] == "owner-selected fixture"
    assert entries["override"]["text"] == "Explicitly selected ignored material.\n"
    assert entries["secret"]["status"] == "missing"
    assert "FAKE_SECRET_DO_NOT_ARCHIVE_9281" not in json.dumps(result)
    assert entries["broken.py"]["parse_status"] == "parse_failed; original_text_available"
    assert entries["broken.py"]["text"] == "def invalid(:\n"
    assert entries["valid.py"]["parse_status"] == "parsed_python"
    assert entries["app.ts"]["parse_status"].startswith("not_parsed: no parser")
    assert entries["view.tsx"]["parse_status"].startswith("not_parsed: no parser")
    assert entries["notes.md"]["parse_status"] == "decoded_text; structure_not_parsed"
    assert "漢字 — 🙂" in entries["app.ts"]["text"] and "漢字 — 🙂" in entries["notes.md"]["text"]


def test_oversized_source_is_split_into_parts_not_cut(vault):
    from resource_librarian.work_context import PART_CHARS
    lines = [f"line {i} " + "x" * 90 + "\n" for i in range(2 * PART_CHARS // 90)]
    text = "".join(lines)
    (vault.root / "big.txt").write_text(text, encoding="utf-8")
    result = assemble(person(vault), [{"id": "big", "reason": "all of it", "arguments": {"path": "big.txt"}}])
    assert result["complete"] and result["source_count"] == 1
    parent = result["sources"][0]
    parts = [s for s in result["sources"] if s.get("part_of") == "big"]
    assert parent["status"] == "split" and parent["parts"] == [p["id"] for p in parts]
    assert len(parts) >= 2 and "".join(p["text"] for p in parts) == text
    last = parts[-1]
    quote = last["text"].splitlines()[1]
    line_no = last["selected_lines"]["start"] + 1
    found = {"extracts": [{"source_id": last["id"], "quote": quote, "locator": f"line {line_no}"}]}
    assert check_extracts(result, found) == []                # any part covers its source
    assert check_extracts(result, {"extracts": []}) == ["missing useful extract: big"]


def test_context_reuse_needs_the_same_content_and_settings(vault):
    sources = [{"id": "a", "reason": "evidence", "arguments": {"path": "evidence.txt"}}]
    (vault.root / "evidence.txt").write_text("Evidence is useful.\n", encoding="utf-8")
    first = assemble(person(vault), sources)
    again = assemble(person(vault), sources)
    assert not first["reused"] and again["reused"]
    assert again["reference"] == first["reference"] and again["reuse_key"] == first["reuse_key"]
    (vault.root / "evidence.txt").write_text("Evidence changed.\n", encoding="utf-8")
    changed = assemble(person(vault), sources)
    assert not changed["reused"] and changed["reuse_key"] != first["reuse_key"]


def test_research_result_carries_a_source_coverage_ledger(vault):
    service, ctx, workers = configured(vault)
    ticket = service.create(ctx, spec(), "new")
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    planned = wait(service, ticket["id"])
    assert planned["context_reuse"]["key"]
    service.approve(ctx, ticket["id"], planned["version"], planned["proposal"]["sha256"], "approve")
    done = wait(service, ticket["id"])
    row, = service.artifacts.get(done["result"])["source_coverage"]
    assert row["source_id"] == "a" and row["status"] == "covered"
    assert row["extract"] == "Evidence is useful." and row["locator"]["start_char"] == 0
    assert row["finding"] == "supports finding"


def test_helper_findings_are_durable_as_each_lands(vault):
    service, ctx, workers = configured(vault, [
        "Helper finding: the evidence is useful.",
        json.dumps({"extracts": [{"source_id": "a", "quote": "Evidence is useful.", "locator": "line 1",
                                  "use": "supports finding"}],
                    "findings": ["supported"], "counterevidence": [], "gaps": []})])
    request = {**spec(), "execution_path": "helpers",
               "tasks": [{"id": "t1", "question": "What does the evidence say?", "source_ids": ["a"]}]}
    ticket = service.create(ctx, request, "new")
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    planned = wait(service, ticket["id"])
    service.approve(ctx, ticket["id"], planned["version"], planned["proposal"]["sha256"], "approve")
    done = wait(service, ticket["id"])
    assert done["status"] == "completed", done["reason"]
    events = [e for row in service.ledger.events(ticket["id"])["events"] for e in row["events"]]
    ready = [e for e in events if e["type"] == "finding_ready"]
    assert len(ready) == 1 and ready[0]["origin"] == "helper" and ready[0]["complete"]
    assert service.artifacts.get(ready[0]["reference"])
    assert workers["research_helper"].calls == 2


def test_helper_finding_after_preview_reaches_downstream_synthesis(vault, monkeypatch):
    import importlib

    marker = "LATE_REQUIRED_FINDING_AFTER_4000_CHAR_PREVIEW"
    long_answer = ("A supported observation with its locator. " * 140) + marker
    assert long_answer.index(marker) > 4000
    final = json.dumps({
        "synthesis": "Integrated evidence: " + marker,
        "extracts": [{"source_id": "a", "quote": "Evidence is useful.",
                      "locator": "line 1", "use": "supports synthesis"}],
        "findings": [marker], "counterevidence": [], "gaps": [],
    })
    service, ctx, workers = configured(vault, [final])
    worker = workers["research_helper"]

    def synthesize(system, messages, tools, max_tokens=4096, temperature=None, cancel=None):
        worker.calls += 1
        worker.seen.append(copy.deepcopy(messages))
        prompt = json.dumps(messages, ensure_ascii=False)
        synthesis = ("Integrated evidence: " + marker) if marker in prompt else "late finding absent"
        response = json.dumps({
            "synthesis": synthesis,
            "extracts": [{"source_id": "a", "quote": "Evidence is useful.",
                          "locator": "line 1", "use": "supports synthesis"}],
            "findings": ([marker] if marker in prompt else []),
            "counterevidence": [], "gaps": [],
        })
        reply = Reply(text=response, model=worker.model,
                      usage={"input_tokens": 100, "output_tokens": 100,
                             "estimated_cost_usd": .001})
        reply.effective_request = {"model": worker.model, "max_tokens": max_tokens}
        return reply
    worker.chat_cancellable = synthesize

    request = {**spec(), "type": "research_synthesis", "execution_path": "helpers",
               "tasks": [{"id": "t1", "question": "Synthesize the required evidence",
                          "source_ids": ["a"]}]}
    ticket = service.create(ctx, request, "late-evidence-synthesis")
    delegate_module = importlib.import_module("resource_librarian.tools.delegate")

    def scripted_delegate(child, questions, tier=2):
        reference = service.artifacts.put({"answer": long_answer,
                                           "question": "Synthesize the required evidence"})
        item = {"question": questions[0], "answer": long_answer[:4000],
                "answer_reference": reference, "tools": [], "steps": 1}
        # The independent reader is reconstructed as if it reconnected after the helper event.
        reopened = WorkService(vault).artifacts.get(reference)
        assert reopened["answer"] == long_answer
        paged_reader = person(vault)
        chunks, offset = [], 0
        while True:
            page = REGISTRY.call("read_result", {"handle": reference, "offset": offset,
                                                   "max_chars": 1000}, paged_reader)
            assert "error" not in page, page
            assert page["offset"] == offset
            chunks.append(page["text"])
            if page["complete"]:
                break
            assert page["next_offset"] > offset
            offset = page["next_offset"]
        assert len(chunks) > 4
        assert marker not in chunks[0] and any(marker in chunk for chunk in chunks[1:])
        assert json.loads("".join(chunks))["answer"] == long_answer
        child.extras["helper_result"](item)
        return {"agents": 1, "tier": tier, "effort": 1, "results": [item]}
    monkeypatch.setattr(delegate_module, "delegate", scripted_delegate)

    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    planned = wait(service, ticket["id"])
    service.approve(ctx, ticket["id"], planned["version"],
                    planned["proposal"]["sha256"], "approve")
    done = wait(service, ticket["id"])
    assert done["status"] == "completed", done["reason"]
    assert marker in json.dumps(worker.seen[0], ensure_ascii=False)
    assert service.artifacts.get(done["result"])["synthesis"] == "Integrated evidence: " + marker
    upstream = service.artifacts.get(done["upstream"])
    assert marker in upstream["results"][0]["answer"]
    events = [event for row in WorkService(vault).ledger.events(ticket["id"])["events"]
              for event in row["events"] if event.get("type") == "finding_ready"]
    assert len(events) == 1 and events[0]["complete"]
    assert WorkService(vault).artifacts.get(events[0]["reference"])["answer"] == long_answer


def test_core_price_spelling_is_accepted_for_a_call(vault):
    service, ctx, _ = configured(vault, ["final"])
    route = ctx.extras["work_route"]
    ctx.extras["work_route"] = lambda role, context, *a: {
        **route(role, context), "rate_card": {"price_input_per_1m": 2, "price_output_per_1m": 4}}
    ticket = service.create(ctx, spec(), "new")
    assert service.call(ticket["id"], ctx, "research_helper", "system", "question", planning=True) == "final"
    assert service.get(ticket["id"])["usage"]["calls"] == 1


def test_a_route_without_prices_is_refused_not_priced_at_zero(vault):
    service, ctx, _ = configured(vault, ["final"])
    route = ctx.extras["work_route"]
    ctx.extras["work_route"] = lambda role, context, *a: {**route(role, context), "rate_card": {"as_of": "x"}}
    ticket = service.create(ctx, spec(), "new")
    with pytest.raises(WorkError, match="no input and output price"):
        service.call(ticket["id"], ctx, "research_helper", "system", "question", planning=True)


def test_worker_reply_wholly_fenced_is_unwrapped_and_a_bad_reply_says_what_to_return():
    from resource_librarian.work_service import reply_object
    assert reply_object('```json\n{"findings": []}\n```') == {"findings": []}
    assert reply_object('{"findings": []}') == {"findings": []}
    with pytest.raises(ValueError, match="return only the bare JSON object"):
        reply_object('Here it is: {"findings": []}')


def test_headerless_patch_is_refused_with_the_header_it_needs(tmp_path):
    from resource_librarian.development.controller import patch_files
    reply = json.dumps({"bases": {"a.py": None}, "patch": "--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-x\n+y\n"})
    with pytest.raises(ValueError, match=r"diff --git a/PATH b/PATH"):
        patch_files(reply, {"admission": {}}, tmp_path)


def _patch_repo(tmp_path, text):
    (tmp_path / "a.py").write_bytes(text.encode())
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    import hashlib
    return hashlib.sha256(text.encode()).hexdigest()


def test_miscounted_hunks_are_recounted_and_still_applied_exactly(tmp_path):
    from resource_librarian.development.controller import patch_files
    base = _patch_repo(tmp_path, "x = 1\ny = 2\nz = 3\n")
    patch = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1,4 +1,9 @@\n"
             " x = 1\n-y = 2\n+y = 20\n z = 3\n")                       # counts are wrong
    package = {"admission": {"write_targets": ["a.py"], "forbidden_targets": [], "protected_targets": []}}
    files = patch_files(json.dumps({"bases": {"a.py": base}, "patch": patch}), package, tmp_path)
    assert files == {"a.py": "x = 1\ny = 20\nz = 3\n"}
    stale = patch.replace(" x = 1", " x = 9")                          # content must still match
    (tmp_path / "a.py").write_bytes(b"x = 1\ny = 2\nz = 3\n")
    with pytest.raises(ValueError, match="does not apply"):
        patch_files(json.dumps({"bases": {"a.py": base}, "patch": stale}), package, tmp_path)


def test_an_overclaimed_hunk_cannot_hide_a_second_file_from_the_scope_check(tmp_path):
    from resource_librarian.development.controller import patch_files
    base = _patch_repo(tmp_path, "x = 1\n")
    patch = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1,1 +1,40 @@\n-x = 1\n+x = 2\n"
             "diff --git a/secret.py b/secret.py\nnew file mode 100644\n--- /dev/null\n+++ b/secret.py\n"
             "@@ -0,0 +1,1 @@\n+leak = True\n")
    package = {"admission": {"write_targets": ["a.py"], "forbidden_targets": [], "protected_targets": []}}
    with pytest.raises(ValueError, match="secret.py: not in write_targets"):
        patch_files(json.dumps({"bases": {"a.py": base, "secret.py": None}, "patch": patch}), package, tmp_path)


def test_a_hunk_header_without_ranges_is_refused_not_guessed(tmp_path):
    from resource_librarian.development.controller import patch_files
    base = _patch_repo(tmp_path, "x = 1\n")
    patch = "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n-x = 1\n+x = 2\n"
    with pytest.raises(ValueError, match="hunk header needs line ranges"):
        patch_files(json.dumps({"bases": {"a.py": base}, "patch": patch}), {"admission": {}}, tmp_path)


def test_a_wholly_fenced_review_is_read_like_a_worker_reply(vault):
    service, ctx, workers = configured(vault)
    workers["oracle"].answers = iter(['```json\n{"accepted":true,"coverage_complete":true,"findings":[]}\n```'])
    ticket = service.create(ctx, spec(), "new")
    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    ticket = wait(service, ticket["id"])
    service.approve(ctx, ticket["id"], ticket["version"], ticket["proposal"]["sha256"], "approve")
    ticket = wait(service, ticket["id"])
    assert ticket["status"] == "completed" and ticket["outcome"] == "verified_extracts", ticket.get("reason")


def test_work_input_bound_counts_utf8_bytes_of_the_serialized_message(vault):
    from resource_librarian.work_ledger import canonical

    service, ctx, workers = configured(vault)
    ticket = service.create(ctx, spec(), "utf8-bound")
    system = "Ground the answer."
    messages = [{"role": "user", "content": "漢字🙂" * 500}]
    prompt = canonical(messages)

    reply = service.call(ticket["id"], ctx, "research_helper", system, prompt,
                         planning=True, messages=messages, return_reply=True)

    attempt = service.get(ticket["id"])["attempts"][-1]
    expected_bound = len((system + prompt + canonical([])).encode("utf-8")) + 1024
    assert reply.text
    assert attempt["input_bound"] == expected_bound
    assert attempt["context_limit"] == 100000
    assert attempt["input_bound"] + attempt["output_bound"] <= attempt["context_limit"]
    assert workers["research_helper"].calls == 1  # scripted local provider only


def test_work_fit_refuses_multibyte_overflow_before_reserving_or_dispatching(vault):
    service, ctx, workers = configured(vault)
    route = ctx.extras["work_route"]
    ctx.extras["work_route"] = lambda role, context: {
        **route(role, context), "context_tokens": 6000}
    ticket = service.create(ctx, spec(), "utf8-overflow")
    messages = [{"role": "user", "content": "漢字🙂" * 500}]
    from resource_librarian.work_ledger import canonical

    with pytest.raises(WorkError, match="WORK_CONTEXT_FIT"):
        service.call(ticket["id"], ctx, "research_helper", "Ground the answer.",
                     canonical(messages), planning=True, messages=messages,
                     return_reply=True)

    current = service.get(ticket["id"])
    assert current["attempts"] == []
    assert current["usage"]["calls"] == 0
    assert current["usage"]["reserved_usd"] == 0
    assert workers["research_helper"].calls == 0


def test_dag_late_finding_after_preview_reaches_synthesis(vault, monkeypatch):
    marker = "LATE_KEYED_DAG_FINDING_AFTER_4000_CHAR_PREVIEW"
    late_claim = ("A verified graph observation with its citation. " * 120) + marker
    assert late_claim.index(marker) > 4000
    final = json.dumps({
        "synthesis": "Integrated DAG evidence: " + marker,
        "extracts": [{"source_id": "a", "quote": "Evidence is useful.",
                      "locator": "line 1", "use": "supports synthesis"}],
        "findings": [marker], "counterevidence": [], "gaps": [],
    })
    service, ctx, workers = configured(vault, [final])
    workers["clerk"] = Worker("clerk-test", [])  # DAG readiness requires the independent Clerk role.
    worker = workers["research_helper"]

    def synthesize(system, messages, tools, max_tokens=4096, temperature=None, cancel=None):
        worker.calls += 1
        worker.seen.append(copy.deepcopy(messages))
        prompt = json.dumps(messages, ensure_ascii=False)
        text = "Integrated DAG evidence: " + marker if marker in prompt else "late DAG evidence absent"
        response = json.dumps({
            "synthesis": text,
            "extracts": [{"source_id": "a", "quote": "Evidence is useful.",
                          "locator": "line 1", "use": "supports synthesis"}],
            "findings": ([marker] if marker in prompt else []),
            "counterevidence": [], "gaps": [],
        })
        reply = Reply(text=response, model=worker.model,
                      usage={"input_tokens": 100, "output_tokens": 100,
                             "estimated_cost_usd": .001})
        reply.effective_request = {"model": worker.model, "max_tokens": max_tokens}
        return reply
    worker.chat_cancellable = synthesize

    class GeoFixture:
        def status(self):
            return {"geo": {"enabled": True, "accepted": True, "connected": True}}
        def tool_names(self, server):
            assert server == "geo"
            return ["mcp__geo__compile_task_packet", "mcp__geo__list_graphs"]
    ctx.extras["mcp"] = GeoFixture()

    plan = {"plan_id": "late-result", "server": "geo", "tasks": [{
        "task_id": "late-source", "tier": 3, "graph_id": "g1",
        "anchors": ["entity:f"], "instruction": "Return the bounded evidence.",
        "depends_on": [],
    }]}
    request = {**spec(), "type": "research_synthesis", "execution_path": "dag",
               "tasks": {"plan": plan}}
    ticket = service.create(ctx, request, "late-dag-evidence-synthesis")

    from resource_librarian.tools import plan_dispatch as pd
    def external(_ctx, server, tool_name, arguments):
        assert server == "geo"
        if tool_name == "list_graphs":
            return {"graphs": [{"graph_id": "g1", "snapshot_id": "snapshot-1"}]}
        assert tool_name == "compile_task_packet"
        return {"packet_version": "task-packet-v1", "graph_id": "g1",
                "snapshot_id": "snapshot-1", "instruction": arguments["instruction"],
                "anchors": [{"ref": "entity:f", "cite_as": "g/entity:f",
                             "text": "def f(x): return x"}],
                "boundary": [], "upstream": arguments["upstream"],
                "handles": ["g/entity:f"]}
    def run_task(_ctx, _tier, _packet):
        answer = {"inputs": [], "outputs": [], "calls": [],
                  "claims": [{"text": late_claim, "cite": "g/entity:f"}],
                  "not_determinable": []}
        return answer, {"model": "scripted-geo-worker", "attempts": 1}
    monkeypatch.setattr(pd, "_call_external", external)
    monkeypatch.setattr(pd, "_run_task", run_task)

    service.prepare(ctx, ticket["id"], ticket["version"], "prepare")
    planned = wait(service, ticket["id"])
    assert planned["status"] == "awaiting_approval", planned["reason"]
    service.approve(ctx, ticket["id"], planned["version"],
                    planned["proposal"]["sha256"], "approve")
    done = wait(service, ticket["id"])
    assert done["status"] == "completed", done["reason"]
    assert marker in json.dumps(worker.seen[0], ensure_ascii=False)
    result = service.artifacts.get(done["result"])
    assert result["synthesis"] == "Integrated DAG evidence: " + marker

    upstream = service.artifacts.get(done["upstream"])
    assert marker in upstream["results"]["late-source"]["answer"]["claims"][0]["text"]
    events = [event for row in service.ledger.events(ticket["id"])["events"]
              for event in row["events"] if event.get("type") == "finding_ready"]
    assert len(events) == 1 and events[0]["origin"] == "dag" and events[0]["complete"]
    finding = service.artifacts.get(events[0]["reference"])
    assert marker in finding["answer"]["claims"][0]["text"]

    reader = person(vault)
    chunks, offset = [], 0
    while True:
        page = REGISTRY.call("read_result", {"handle": events[0]["reference"],
                              "offset": offset, "max_chars": 1000}, reader)
        assert "error" not in page, page
        chunks.append(page["text"])
        if page["complete"]:
            break
        assert page["next_offset"] > offset
        offset = page["next_offset"]
    assert marker not in chunks[0] and any(marker in chunk for chunk in chunks[1:])




def test_idempotent_finding_note_is_committed_once(vault):
    published = []
    service = WorkService(vault, publish=published.append)
    ticket = service.create(person(vault), spec(), "idempotent-finding-note")
    event = {"type": "finding_ready", "origin": "helper",
             "question_sha256": digest("same question"), "reference": "work:fixture",
             "complete": True}
    service.note(ticket["id"], event, idempotency_key="finding:stable")
    first = service.ledger.events(ticket["id"], after=0)
    first_version = service.get(ticket["id"])["version"]
    service.note(ticket["id"], event, idempotency_key="finding:stable")
    second = service.ledger.events(ticket["id"], after=0)
    assert [e for row in first["events"] for e in row["events"] if e["type"] == "finding_ready"] == [{**event, "ticket_id": ticket["id"]}]
    assert [e for row in second["events"] for e in row["events"] if e["type"] == "finding_ready"] == [{**event, "ticket_id": ticket["id"]}]
    assert service.get(ticket["id"])["version"] == first_version
    assert [row for row in published if row.get("type") == "finding_ready"] == [
        {**event, "ticket_id": ticket["id"]}]
    assert [row for row in published if row.get("type") == "work_changed"] == [{
        "type": "work_changed", "ticket_id": ticket["id"],
        "version": first_version, "status": "draft"}]
    with pytest.raises(WorkError, match="WORK_REQUEST_CONFLICT"):
        service.note(ticket["id"], {**event, "complete": False}, idempotency_key="finding:stable")


def test_a_source_naming_a_project_reads_the_project_not_the_library(vault):
    """LH-3 2026-12-10: tool-less project sources defaulted to read_file and all went missing."""
    ctx = person(vault)
    result = assemble(ctx, [{"id": "p", "reason": "target",
                             "arguments": {"project": "Nowhere", "path": "src/a.py"}},
                            {"id": "f", "reason": "library file", "arguments": {"path": "absent.md"}}])
    by_id = {s["id"]: s for s in result["sources"]}
    assert by_id["p"]["tool"] == "read_project" and by_id["f"]["tool"] == "read_file"
    assert set(result["required_gaps"]) == {"p", "f"} and by_id["p"]["gap"]

def test_workflow_recovers_the_same_ticket_after_losing_creation_reply(vault, monkeypatch):
    import yaml
    from resource_librarian import workflows

    source = {"workflow": "draft-work-ticket", "purpose": "Create a reviewable draft",
              "steps": [{"id": "draft", "action": "work_create", "args": {"spec": spec()}}],
              "outputs": {"ticket_id": {"from": "steps.draft.id"}}}
    library = workflows.Library(vault)
    library.save(yaml.safe_dump(source), accepted_by_person=True)
    runner = workflows.Runner(library, person(vault), require_accepted=True)

    def interrupted(*args, **kwargs):
        raise RuntimeError("reply interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(runner, "_record", interrupted)
        with pytest.raises(RuntimeError, match="reply interrupted"):
            runner.start("draft-work-ticket")
    service = WorkService(vault)
    first, = service.list()["tickets"]
    resumed = workflows.Runner(library, person(vault), require_accepted=True).resume(runner.run_id)
    assert resumed["outputs"]["ticket_id"] == first["id"]
    assert len(service.list()["tickets"]) == 1
    assert service.get(first["id"])["process_origin"] == {"run": runner.run_id, "step": "draft"}
    assert service.get(first["id"])["status"] == "draft"

def test_person_reconciliation_evidence_binds_attempt_and_version(vault, monkeypatch):
    service = WorkService(vault)
    ctx = person(vault)
    ticket = service.create(ctx, spec(), "create-for-reconcile")
    attempt = {"id": "attempt-a", "role": "lead", "status": "uncertain",
               "reservation_usd": 0.125, "cost_usd": None}
    service._record(ticket["id"], status="blocked", approval={"by": "person"},
                    attempts=[attempt, {**attempt, "id": "attempt-b"}],
                    usage={"calls": 2, "spent_usd": 0.0,
                           "reserved_usd": 0.25, "active_seconds": 0})
    current = service.get(ticket["id"])
    ident, version = current["id"], current["version"]
    first = service.record_reconciliation_evidence(ctx, ident, version, "attempt-a", "Call was never sent.")
    second = service.record_reconciliation_evidence(ctx, ident, version, "attempt-b", "Provider receipt PR-8.")
    assert service.artifacts.get(first["evidence"])["attempt_id"] == "attempt-a"
    with pytest.raises(WorkError, match="refresh"):
        service.record_reconciliation_evidence(ctx, ident, version - 1, "attempt-a", "stale")
    agent = Context(tier="curate", vault=vault, extras={"caller_kind": "mcp"})
    with pytest.raises(WorkError, match="WORK_RECONCILIATION_PERSON"):
        service.record_reconciliation_evidence(agent, ident, version, "attempt-a", "not a person")

    row = {"attempt_id": "attempt-a", "disposition": "not_sent", "cost_usd": 0, **first}
    other = {"attempt_id": "attempt-b", "disposition": "settled", "cost_usd": 0.08, **second}
    with pytest.raises(WorkError, match="different ticket, attempt or version"):
        service.resume(ctx, ident, version, "wrong artifact", "wrong", [{**row, **second}, other])
    with pytest.raises(WorkError, match="uncertain spending"):
        service.resume(ctx, ident, version, "incomplete", "partial", [row])
    assert service.get(ident)["usage"]["reserved_usd"] == 0.25

    monkeypatch.setattr(service, "_launch", lambda *args, **kwargs: None)
    result = service.resume(ctx, ident, version, "reconciled", "settlement", [row, other])
    assert result["usage"]["reserved_usd"] == 0
    assert result["usage"]["spent_usd"] == pytest.approx(0.08)


def test_reconciling_an_interrupted_attempt_closes_its_core_budget_reservation(vault, monkeypatch):
    """Gate 2 r3 LH-3 (F-R3-18): after a mid-flight kill the person reconciled the attempt, but
    its Core-wide budget reservation stayed open and counted against the ceiling for good.
    Reconciliation now releases a never-sent call and keeps a confirmed cost as liability."""
    from resource_librarian import usage_log
    service = WorkService(vault)
    ctx = person(vault)
    ticket = service.create(ctx, spec(), "create-for-budget-reconcile")
    attempt = {"id": "attempt-a", "role": "clerk", "status": "reserved",
               "reservation_usd": 0.02, "cost_usd": None}
    service._record(ticket["id"], status="blocked", approval={"by": "person"},
                    attempts=[attempt, {**attempt, "id": "attempt-b"}],
                    usage={"calls": 2, "spent_usd": 0.0, "reserved_usd": 0.04, "active_seconds": 0})
    for a in ("attempt-a", "attempt-b"):
        usage_log.reserve_budget(vault, estimate_usd=0.02, role="clerk", task="work",
                                 ref=f"work:{ticket['id']}:{a}")
    assert usage_log.committed_usd(vault) == pytest.approx(0.04)
    current = service.get(ticket["id"])
    ident, version = current["id"], current["version"]
    first = service.record_reconciliation_evidence(ctx, ident, version, "attempt-a", "Never sent.")
    second = service.record_reconciliation_evidence(ctx, ident, version, "attempt-b", "Receipt R-1.")
    monkeypatch.setattr(service, "_launch", lambda *args, **kwargs: None)
    service.resume(ctx, ident, version, "reconciled", "budget-settlement", [
        {"attempt_id": "attempt-a", "disposition": "not_sent", "cost_usd": 0, **first},
        {"attempt_id": "attempt-b", "disposition": "settled", "cost_usd": 0.03, **second}])
    assert usage_log.open_reservation_for(vault, f"work:{ident}:attempt-a") == ""
    assert usage_log.open_reservation_for(vault, f"work:{ident}:attempt-b") == ""
    details = usage_log.budget_details(vault)
    assert details["unknown_liability_usd"] == pytest.approx(0.03)
    assert usage_log.committed_usd(vault) == pytest.approx(0.03)


def test_commission_can_choose_only_pinned_work_route_and_dispatches_it(vault):
    from datetime import datetime, timedelta, timezone

    service, ctx, workers = configured(vault)
    workers["alternate_lead"] = Worker("lead-alternate", ["Review each source and check the excerpts."])
    configured_route = ctx.extras["work_route"]

    def route(role, context, choice=None):
        out = configured_route(role, context)
        if choice is not None:
            out["provider"] = workers["alternate_lead"]
        return out

    ctx.extras["work_route"] = route
    choice = {"host_id": "qualified-host", "model": "lead-alternate"}
    request = {**spec(), "fallback_routes": {"lead": [choice]}}
    ticket = service.create(ctx, request, "route-choice-ticket")
    args = {"ticket_id": ticket["id"], "version": ticket["version"],
            "request_key": "pick-route", "primary_routes": {"lead": choice}}

    def tier_zero(decisions):
        grant = REGISTRY.call("grant_commission", {
            "process": "work-ticket", "inputs": {"ticket_id": ticket["id"],
                                                  "spec_sha256": digest(ticket["spec"])},
            "permitted_decisions": decisions,
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "step_budget": 10, "spend_ceiling_usd": 1,
        }, ctx)
        assert "error" not in grant, grant
        return Context(tier="consult", vault=vault,
                       extras={**ctx.extras, "caller_kind": "mcp", "commission_id": grant["commission_id"]})

    denied = REGISTRY.call("work_prepare", args, tier_zero([]))
    assert denied["refused"] == "COMMISSION_DECISION"
    allowed = tier_zero(["select_work_route"])
    invalid = REGISTRY.call("work_prepare", {**args,
        "primary_routes": {"lead": {**choice, "model": "never-approved"}}}, allowed)
    assert "WORK_ROUTE_OUT_OF_SCOPE" in invalid["detail"]
    assert workers["lead"].calls == workers["alternate_lead"].calls == 0
    prepared = REGISTRY.call("work_prepare", args, allowed)
    assert "error" not in prepared, prepared
    updated = wait(service, ticket["id"])
    assert updated["status"] == "awaiting_approval", updated
    assert updated["selected_routes"] == {"lead": choice}
    assert updated["readiness"]["models"]["lead"] == "lead-alternate"
    assert workers["lead"].calls == 0
    assert workers["alternate_lead"].calls == 1


@pytest.mark.parametrize("drift", [False, True])
def test_project_context_pins_the_revision_across_later_pages(vault, monkeypatch, drift):
    seen = []

    def call(tool, args, ctx):
        assert tool == "read_project"
        offset = args.get("offset", 0)
        seen.append(offset)
        return {"text": "first " if offset == 0 else "later evidence",
                "path": "component.py", "offset": offset,
                "truncated": offset == 0, "next_offset": 6 if offset == 0 else None,
                "total_chars": 20, "dirty": False,
                "revision": "bbb" if drift and offset else "aaa", "sha256": "a" * 64}

    monkeypatch.setattr(REGISTRY, "call", call)
    out = assemble(person(vault), [{"id": "component", "reason": "Read the implementation",
        "arguments": {"path": "component.py", "project": "Fixture"}}])
    assert seen == [0, 6]
    row = out["sources"][0]
    if drift:
        assert out["required_gaps"] == ["component"]
        assert "source revision" in row["gap"]
        assert "text" not in row
    else:
        assert out["complete"]
        assert row["text"] == "first later evidence"
        assert row["source_view"] == {"kind": "full", "start_char": 0, "end_char": 20}
        extracts = {"extracts": [{"source_id": row["id"], "quote": "later evidence", "locator": "line 1"}]}
        assert check_extracts(out, extracts) == []
        assert extracts["extracts"][0]["locator"]["start_char"] == 6
