from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import json
import hashlib

import pytest

from resource_librarian.commissions import CommissionStore
from resource_librarian.rules import Refusal
from resource_librarian import tools as _registered_tools  # noqa: F401
from resource_librarian.registry import REGISTRY


def _ctx(vault, *, kind="person", session="s1", actor=None, tier="curate", commission_id=""):
    extras = {"caller_kind": kind}
    if actor is not None:
        extras["actor"] = actor
    if commission_id:
        extras["commission_id"] = commission_id
    return SimpleNamespace(vault=vault, tier=tier, session=session, extras=extras)


def _grant(store, vault, **overrides):
    args = {
        "process": "ingest-folder", "inputs": {"path": "DataManagement", "limit": 2},
        "permitted_decisions": ["approve_staged_sources", "start_batch", "accept_sources"],
        "allowed_tools": ["ingestion_begin", "process_approved", "run_pipeline",
                          "commission_question", "commission_answer", "staging_decide"],
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        "step_budget": 8, "spend_ceiling_usd": 2.0, "caller_kind": "mcp",
        "caller_label": "Tier 0 overseer", "folder_root": str(vault.root / "DataManagement"),
        "manifest_digest": "",
    }
    session = overrides.pop("session_id", "s1")
    args.update(overrides)
    return store.create(_ctx(vault, session=session), **args)


def test_create_issues_unstored_capability_and_authorize_binds_exact_scope(vault):
    store = CommissionStore(vault)
    grant = _grant(store, vault)
    token = grant["commission_id"]
    assert token.startswith("cmt_") and len(token) == 68
    raw = store.path.read_text(encoding="utf-8")
    assert token not in raw and "capability_hash" in raw
    assert len(store.list()) == 1
    ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute", commission_id=token)
    approved = store.authorize(ctx, decision="start_batch", tool="process_approved",
                               process="ingest-folder", inputs_digest=grant["inputs_digest"],
                               folder_root=str(vault.root / "DataManagement"))
    assert approved["status"] == "active"
    assert approved["session_id"] == "s1"


def test_create_refuses_non_person_and_reserved_or_unknown_decisions(vault):
    store = CommissionStore(vault)
    args = dict(process="ingest-folder", inputs={}, permitted_decisions=[], allowed_tools=[],
                expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
                step_budget=1)
    with pytest.raises(Refusal, match="COMMISSION_PERSON_REQUIRED"):
        store.create(_ctx(vault, kind="mcp", tier="contribute"), **args)
    with pytest.raises(Refusal, match="COMMISSION_RESERVED_DECISION"):
        store.create(_ctx(vault), **{**args, "permitted_decisions": ["sensitivity_review"]})
    with pytest.raises(ValueError, match="unsupported commissioned decision"):
        store.create(_ctx(vault), **{**args, "permitted_decisions": ["all"]})


@pytest.mark.parametrize(("field", "value", "code"), [
    ("decision", "folder_decision", "COMMISSION_DECISION"),
    ("tool", "project_edit", "COMMISSION_TOOL"),
    ("process", "other", "COMMISSION_PROCESS"),
    ("inputs_digest", "0" * 64, "COMMISSION_INPUTS"),
    ("folder_root", "elsewhere", "COMMISSION_FOLDER"),
])
def test_authorize_refuses_scope_expansion(vault, field, value, code):
    store = CommissionStore(vault)
    grant = _grant(store, vault)
    ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute", commission_id=grant["commission_id"])
    expected = {"decision": "start_batch", "tool": "process_approved",
                "process": "ingest-folder", "inputs_digest": grant["inputs_digest"],
                "folder_root": str(vault.root / "DataManagement")}
    expected[field] = value
    with pytest.raises(Refusal, match=code):
        store.authorize(ctx, **expected)


def test_authorize_fails_closed_on_other_transport_session_and_library(vault, tmp_path):
    store = CommissionStore(vault)
    grant = _grant(store, vault)
    secret = grant["commission_id"]
    with pytest.raises(Refusal, match="COMMISSION_CALLER"):
        store.authorize(_ctx(vault, kind="agent-api", session="s1", tier="curate",
                             actor={"kind": "agent"}, commission_id=secret), tool="run_pipeline")
    with pytest.raises(Refusal, match="COMMISSION_SESSION"):
        store.authorize(_ctx(vault, kind="mcp", session="s2", tier="contribute",
                             commission_id=secret), tool="run_pipeline")
    from resource_librarian.init import init
    from resource_librarian.vault import Vault
    other_root = tmp_path / "other-vault"
    init(other_root, name="Other")
    with pytest.raises(Refusal, match="COMMISSION_SCOPE"):
        store.authorize(_ctx(Vault(other_root), kind="mcp", session="s1", tier="contribute",
                                commission_id=secret), tool="run_pipeline")


def test_sessionless_grant_binds_on_first_use_and_refuses_missing_session(vault):
    store = CommissionStore(vault)
    grant = _grant(store, vault, session_id="")
    token = grant["commission_id"]
    with pytest.raises(Refusal, match="COMMISSION_SESSION"):
        store.authorize(_ctx(vault, kind="mcp", session="", tier="contribute",
                             commission_id=token), tool="run_pipeline")
    first = store.authorize(_ctx(vault, kind="mcp", session="bound", tier="contribute",
                                 commission_id=token), tool="run_pipeline")
    assert first["session_id"] == "bound"
    with pytest.raises(Refusal, match="COMMISSION_SESSION"):
        store.authorize(_ctx(vault, kind="mcp", session="changed", tier="contribute",
                             commission_id=token), tool="run_pipeline")


def test_expiry_revocation_step_and_spend_budgets_are_enforced(vault):
    store = CommissionStore(vault)
    grant = _grant(store, vault)
    token = grant["commission_id"]
    ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute", commission_id=token)
    assert store.consume(token, steps=2, spent_usd=0.5)["steps_used"] == 2
    with pytest.raises(Refusal, match="COMMISSION_STEP_BUDGET"):
        store.consume(token, steps=7)
    with pytest.raises(Refusal, match="COMMISSION_SPEND"):
        store.consume(token, spent_usd=2.0)
    store.revoke(_ctx(vault), token, reason="Owner withdrew approval")
    with pytest.raises(Refusal, match="COMMISSION_REVOKED"):
        store.authorize(ctx, tool="run_pipeline")

    expired = _grant(store, vault)
    contents = json.loads(store.path.read_text(encoding="utf-8"))
    for row in contents["commissions"]:
        if row["capability_hash"] == hashlib.sha256(expired["commission_id"].encode()).hexdigest():
            row["expires_at"] = "2000-01-01T00:00:00Z"
    store.path.write_text(json.dumps(contents), encoding="utf-8")
    expired_ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute",
                       commission_id=expired["commission_id"])
    with pytest.raises(Refusal, match="COMMISSION_EXPIRED"):
        store.authorize(expired_ctx, tool="run_pipeline")


def test_authorize_measures_incremental_library_spend_against_grant_baseline(vault, monkeypatch):
    from resource_librarian import usage_log

    store = CommissionStore(vault)
    grant = _grant(store, vault, baseline_spent_usd=10.0, baseline_unpriced_calls=2,
                   spend_ceiling_usd=1.0)
    ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute",
               commission_id=grant["commission_id"])
    monkeypatch.setattr(usage_log, "spent_usd", lambda _vault: 10.75)
    record = store.authorize(ctx, tool="run_pipeline")
    assert record["spent_usd"] == pytest.approx(0.75)

    monkeypatch.setattr(usage_log, "unpriced_calls", lambda _vault: 2)
    assert store.authorize(ctx, tool="run_pipeline")["spent_usd"] == pytest.approx(0.75)
    monkeypatch.setattr(usage_log, "unpriced_calls", lambda _vault: 3)
    with pytest.raises(Refusal, match="includes an unpriced call"):
        store.authorize(ctx, tool="run_pipeline")

    over = _grant(store, vault, baseline_spent_usd=10.0, baseline_unpriced_calls=2,
                  spend_ceiling_usd=1.0)
    over_ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute",
                    commission_id=over["commission_id"])
    monkeypatch.setattr(usage_log, "unpriced_calls", lambda _vault: 2)
    monkeypatch.setattr(usage_log, "spent_usd", lambda _vault: 11.01)
    with pytest.raises(Refusal, match="COMMISSION_SPEND"):
        store.authorize(over_ctx, tool="run_pipeline")
    # A later log truncation must not restore spent authority.
    monkeypatch.setattr(usage_log, "spent_usd", lambda _vault: 10.75)
    with pytest.raises(Refusal, match="COMMISSION_SPEND"):
        store.authorize(over_ctx, tool="run_pipeline")


def test_background_model_guard_rechecks_commission_before_dispatch(vault, monkeypatch):
    from types import SimpleNamespace
    from resource_librarian.app import App
    from resource_librarian.commissions import CommissionStore

    ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute", commission_id="cmt_" + "a" * 64)
    seen = []
    monkeypatch.setattr(CommissionStore, "authorize",
                        lambda self, passed_ctx, **kwargs: seen.append((self.vault, passed_ctx)))
    fake = SimpleNamespace(
        _background_endpoint_route=lambda endpoint, fallback: {"host_id": "local", "model": "test"},
        _route_rate_card=lambda route, profile: {"route": route},
        _require_profile_qualification=lambda profile, route, lead: None,
        lead_status=lambda routes: {},
        usage_log=SimpleNamespace(over_ceiling=lambda: False),
        vault=vault,
    )
    profile = SimpleNamespace(role="clerk", route_policy={})
    result = App._background_profile_guard(fake, profile, object(), context=ctx)
    assert result["route"]["model"] == "test"
    assert seen == [(vault, ctx)]


def test_core_profile_endpoint_passes_context_but_keeps_legacy_callback(vault):
    from resource_librarian.tools.staging import _profile_endpoint

    endpoint = object()
    ctx = _ctx(vault, commission_id="cmt_" + "b" * 64)
    captured = []

    def core_factory(role, value, tier, *, context=None):
        captured.append((role, value, tier, context))
        return value

    ctx.extras["background_profile_endpoint"] = core_factory
    assert _profile_endpoint(ctx, "clerk", endpoint, 3) is endpoint
    assert captured == [("clerk", endpoint, 3, ctx)]

    ctx.extras["background_profile_endpoint"] = lambda role, value, tier: value
    assert _profile_endpoint(ctx, "clerk", endpoint, 3) is endpoint


def test_commission_can_be_handed_over_once(vault):
    store = CommissionStore(vault)
    grant = _grant(store, vault)
    finished = store.handover(grant["commission_id"], summary={"accepted": 2, "reserved": 1})
    assert finished["status"] == "handed_over"
    assert finished["handover"]["summary"]["accepted"] == 2
    with pytest.raises(Refusal, match="COMMISSION_STATUS"):
        store.handover(grant["commission_id"], summary={})


def test_consolidated_question_is_limited_to_enriched_sources_in_granted_folder(vault):
    from resource_librarian.staging import StagingStore
    from resource_librarian.tools import envelope

    store = CommissionStore(vault)
    grant = _grant(store, vault)
    staging = StagingStore(vault)
    root = str(vault.root / "DataManagement")
    for item_id, status, sensitivity, source_root in (
        ("ready-full", "enriched", "normal", root),
        ("ready-partial", "partial", "normal", root),
        ("held-sensitive", "partial", "review", root),
        ("unread", "staged", "normal", root),
        ("other-folder", "enriched", "normal", str(vault.root / "Other")),
    ):
        staging.add({"id": item_id, "kind": "source", "name": item_id,
                     "status": status, "sensitivity": sensitivity,
                     "source_root": source_root, "history": [], "review": {"coverage": status}})
    ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute",
               commission_id=grant["commission_id"])
    question = envelope.commission_question(ctx, grant["commission_id"])
    assert [row["id"] for row in question["items"]] == ["ready-full", "ready-partial"]
    assert [row["id"] for row in question["reserved"]] == ["held-sensitive"]
    assert question["status"] == "open"
    # A source arriving after the question was shown invalidates the bundled answer.
    staging.add({"id": "arrived-late", "kind": "source", "name": "arrived-late",
                 "status": "enriched", "sensitivity": "normal", "source_root": root,
                 "history": [], "review": {"coverage": "full"}})
    ctx.extras["commission_id"] = grant["commission_id"]
    with pytest.raises(Refusal, match="COMMISSION_QUESTION_STALE"):
        envelope.commission_answer(ctx, grant["commission_id"], question["question_id"],
                                   ["ready-full"], ["ready-partial"])
    refreshed = envelope.commission_question(ctx, grant["commission_id"])
    changed = staging.load("ready-full")
    changed["review"]["coverage"] = "partial after correction"
    staging.save(changed)
    with pytest.raises(Refusal, match="COMMISSION_QUESTION_STALE"):
        envelope.commission_answer(ctx, grant["commission_id"], refreshed["question_id"],
                                   ["ready-full", "arrived-late"], ["ready-partial"])


def test_consolidated_answer_accepts_all_listed_items_and_hands_over(vault, monkeypatch):
    from resource_librarian.staging import StagingStore
    from resource_librarian.tools import envelope

    root = vault.root / "DataManagement"
    root.mkdir()
    staging = StagingStore(vault)
    for item_id, status in (("accept-one", "enriched"), ("defer-two", "partial")):
        staging.add({"id": item_id, "kind": "source", "name": item_id, "status": status,
                     "sensitivity": "normal", "source_root": str(root), "history": [],
                     "review": {"coverage": "full"}})
    grant = _grant(CommissionStore(vault), vault, folder_root=str(root),
                   allowed_tools=["commission_question", "commission_answer", "staging_decide"],
                   permitted_decisions=["accept_sources"])
    ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute",
               commission_id=grant["commission_id"])
    question = envelope.commission_question(ctx, grant["commission_id"])
    calls = []

    def apply_decision(name, arguments, call_ctx):
        calls.append((name, dict(arguments), call_ctx.tier))
        return {"results": [{"id": item_id, "status": "accepted"}
                            for item_id in arguments["item_ids"]]}

    vault.set_setting("promotion", "mode", "agent")
    monkeypatch.setattr(REGISTRY, "call", lambda *args: {"results": []})
    partial = envelope.commission_answer(ctx, grant["commission_id"], question["question_id"],
                                         ["accept-one"], ["defer-two"])
    assert partial["handover"] == "open"
    assert CommissionStore(vault).list()[0]["status"] == "active"
    monkeypatch.setattr(REGISTRY, "call", apply_decision)
    result = envelope.commission_answer(ctx, grant["commission_id"], question["question_id"],
                                        ["accept-one"], ["defer-two"])

    assert result["accepted"] == ["accept-one"]
    assert result["deferred"] == ["defer-two"]
    assert result["handover"]["status"] == "completed"
    assert calls[0][0] == "staging_decide"
    assert calls[0][1] == {"item_ids": ["accept-one"], "decision": "accept",
                           "reason": f"commission {grant['commission_ref']}",
                           "expected_item_digests": {
                               "accept-one": question["items"][0]["content_digest"]}}
    assert calls[0][2] == "contribute"
    assert CommissionStore(vault).list()[0]["status"] == "handed_over"


def test_consolidated_answer_rechecks_item_digest_at_staging_write(vault, monkeypatch):
    from resource_librarian.staging import StagingStore
    from resource_librarian.session import SessionStore
    from resource_librarian.tools import envelope

    root = vault.root / "DataManagement"
    root.mkdir()
    staging = StagingStore(vault)
    staging.add({"id": "raced-item", "kind": "source", "name": "raced-item",
                 "status": "enriched", "sensitivity": "normal", "source_root": str(root),
                 "history": [], "review": {"coverage": "full"}})
    session_id = SessionStore(vault).new("apply").id
    grant = _grant(CommissionStore(vault), vault, session_id=session_id, folder_root=str(root),
                   allowed_tools=["commission_question", "commission_answer", "staging_decide"],
                   permitted_decisions=["accept_sources"])
    ctx = _ctx(vault, kind="mcp", session=session_id, tier="contribute",
               commission_id=grant["commission_id"])
    question = envelope.commission_question(ctx, grant["commission_id"])
    original_call = REGISTRY.call

    def mutate_between_question_check_and_write(name, arguments, call_ctx):
        item = staging.load("raced-item")
        item["review"]["coverage"] = "changed after question validation"
        staging.save(item)
        return original_call(name, arguments, call_ctx)

    monkeypatch.setattr(REGISTRY, "call", mutate_between_question_check_and_write)
    vault.set_setting("promotion", "mode", "agent")
    result = envelope.commission_answer(ctx, grant["commission_id"], question["question_id"],
                                        ["raced-item"], [])

    assert result["handover"] == "open"
    assert result["staging"]["refused"] == "COMMISSION_QUESTION_STALE"
    assert staging.load("raced-item")["status"] == "enriched"
    assert CommissionStore(vault).list()[0]["status"] == "active"


def test_commission_scopes_curate_tool_access_and_uncommissioned_tier_is_unchanged(vault):
    from resource_librarian.session import SessionStore
    store = CommissionStore(vault)
    session = SessionStore(vault).new("apply").id
    grant = _grant(store, vault, session_id=session)
    commissioned = _ctx(vault, kind="mcp", session=session, tier="contribute",
                        commission_id=grant["commission_id"])
    out = REGISTRY.call("process_approved", {"background": False}, commissioned)
    assert out.get("refused") == "COMMISSION_SCOPE", out

    uncommissioned = _ctx(vault, kind="mcp", session=session, tier="contribute")
    refused = REGISTRY.call("process_approved", {"background": False}, uncommissioned)
    assert refused["refused"] == "TIER_REFUSED"


def test_commissioned_question_read_survives_spent_session_budget(vault):
    from resource_librarian.session import SessionStore, before_call

    sessions = SessionStore(vault)
    session = sessions.new("apply").id
    grant = _grant(CommissionStore(vault), vault, session_id=session,
                   allowed_tools=["commission_question"])
    for _ in range(30):
        sessions.append(session, {"type": "call", "tool": "search", "effect": "read",
                                  "tier": "contribute", "charged": True, "ok": True})
    commissioned = _ctx(vault, kind="mcp", session=session, tier="contribute",
                        commission_id=grant["commission_id"])
    before_call("commission_question", "read", commissioned)
    uncommissioned = _ctx(vault, kind="mcp", session=session, tier="contribute")
    with pytest.raises(Refusal, match="BUDGET_SPENT"):
        before_call("commission_question", "read", uncommissioned)


def test_exhausted_commission_allows_reads_but_blocks_another_write(vault):
    store = CommissionStore(vault)
    grant = _grant(store, vault, step_budget=1,
                   allowed_tools=["ingestion_ledger", "commission_question", "staging_decide"],
                   permitted_decisions=["approve_staged_sources"])
    ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute",
               commission_id=grant["commission_id"])
    store.consume(grant["commission_id"])

    assert store.authorize(ctx, tool="ingestion_ledger")["steps_used"] == 1
    assert store.authorize(ctx, tool="commission_question")["steps_used"] == 1
    with pytest.raises(Refusal, match="COMMISSION_STEP_BUDGET"):
        store.authorize(ctx, decision="approve_staged_sources", tool="staging_decide")


def test_dry_run_step_exemption_is_limited_to_declared_preview_actions(vault):
    from resource_librarian.broker import Broker
    from resource_librarian.commissions import commission_step_required
    from resource_librarian.registry import Card, REGISTRY

    assert not commission_step_required("ingestion_ledger", dry_run=True)
    assert not commission_step_required("project_edit", dry_run=True)
    assert not commission_step_required("staging_decide", dry_run=True)
    assert commission_step_required("commission_answer", dry_run=True)

    name = "commission_test_unrelated_dry_run_write"
    if name in REGISTRY:
        raise AssertionError(f"test tool already registered: {name}")

    @REGISTRY.tool(name, tier="contribute", effect="vault_write", scope="library",
                   card=Card("test only", "test only"))
    def unrelated_write(ctx, dry_run: bool = False):
        return {"dry_run": dry_run}

    try:
        store = CommissionStore(vault)
        grant = _grant(store, vault, step_budget=1, allowed_tools=[name],
                       permitted_decisions=[])
        ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute",
                   commission_id=grant["commission_id"])
        ctx.extras["broker"] = Broker(mode="auto")
        store.consume(grant["commission_id"])
        result = REGISTRY.call(name, {"dry_run": True}, ctx)
        assert result.get("refused") == "COMMISSION_STEP_BUDGET", result
    finally:
        REGISTRY._tools.pop(name, None)


def test_person_grant_pins_the_accepted_pipeline_and_batch_stage_contract(vault, monkeypatch):
    from resource_librarian.tools.envelope import grant_commission
    (vault.root / "DataManagement").mkdir()
    ctx = _ctx(vault, kind="person", session="", tier="curate")
    ctx.extras["broker_settings"] = {}
    out = grant_commission(
        ctx, process="ingest-folder",
        inputs={"path": "DataManagement", "limit": 3, "approve_folder_drafts": False,
                "start_batch": True},
        permitted_decisions=["approve_staged_sources", "start_batch", "accept_sources"],
        expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        spend_ceiling_usd=1.0)
    assert out["commission_id"].startswith("cmt_")
    assert "process_approved" in out["allowed_tools"]
    assert "commission_answer" in out["allowed_tools"]
    assert {"folder_queue_sources", "ingest", "ingestion_ledger"} <= set(out["allowed_tools"])
    assert out["manifest_digest"]
    ctx = _ctx(vault, kind="mcp", session="s1", tier="contribute",
               commission_id=out["commission_id"])
    accepted = CommissionStore(vault).authorize(
        ctx, tool="run_pipeline", process="ingest-folder",
        inputs_digest=out["inputs_digest"])
    assert accepted["manifest_digest"] == out["manifest_digest"]
    with pytest.raises(Refusal, match="COMMISSION_PROCESS"):
        CommissionStore(vault).authorize(ctx, tool="run_pipeline", process="other")
    monkeypatch.setattr("resource_librarian.commissions.process_manifest_digest",
                        lambda *args, **kwargs: "f" * 64)
    with pytest.raises(Refusal, match="COMMISSION_STALE"):
        CommissionStore(vault).authorize(ctx, tool="folder_queue_accepted")


def test_commissioned_queue_runs_its_nested_registered_actions(vault, tmp_path):
    from resource_librarian.broker import Broker
    from resource_librarian.folder_service import FolderService
    from resource_librarian.session import SessionStore
    from resource_librarian.staging import StagingStore
    from test_ingestion import surveyed_and_docs_accepted
    from test_folder_review import fake_planner
    from conftest import pdf_bytes

    source = tmp_path / "source"
    (source / "docs").mkdir(parents=True)
    (source / "docs" / "paper.pdf").write_bytes(pdf_bytes([["fixture source"]]))
    service = FolderService(vault, planner=fake_planner,
                            applier=lambda request: {"graphs": []})
    surveyed_and_docs_accepted(vault, source, service)
    from test_ingestion import person
    person_ctx = person(vault, service)
    first_person_queue = REGISTRY.call("folder_queue_accepted", {"root": str(source)}, person_ctx)
    second_person_queue = REGISTRY.call("folder_queue_accepted", {"root": str(source)}, person_ctx)
    assert first_person_queue["queued"] == 1
    assert second_person_queue["queued"] == 0
    session = SessionStore(vault).new("apply").id
    grant = _grant(CommissionStore(vault), vault, session_id=session,
                   inputs={"path": str(source), "limit": 10}, folder_root=str(source),
                   allowed_tools=["folder_queue_accepted", "folder_queue_sources", "ingest"])
    from resource_librarian.registry import Context
    ctx = Context(tier="contribute", vault=vault, session=session, extras={
        "caller_kind": "mcp", "caller": "mcp", "commission_id": grant["commission_id"],
        "folder_service": service, "broker": Broker(mode="auto")})

    queued = REGISTRY.call("folder_queue_accepted", {"root": str(source)}, ctx)

    assert queued["queued"] == 0, queued
    queued_rows = [item for item in StagingStore(vault).items("source")
                   if item.get("status") == "queued"]
    assert len(queued_rows) == 1


def test_commission_grant_satisfies_only_its_exact_broker_ask(vault):
    from resource_librarian.broker import Broker
    from resource_librarian.session import SessionStore

    session = SessionStore(vault).new("apply").id
    grant = _grant(CommissionStore(vault), vault, session_id=session,
                   allowed_tools=["commission_answer", "staging_decide"],
                   permitted_decisions=["accept_sources"])
    broker = Broker(mode="ask", tool_settings={"commission_answer": "ask",
                                                "staging_decide": "ask"})
    ctx = _ctx(vault, kind="mcp", session=session, tier="contribute",
               commission_id=grant["commission_id"])
    spec = REGISTRY.get("commission_answer")
    assert broker.check(spec, {"commission_id": grant["commission_id"]}, ctx).startswith("allowed (")
    stage_spec = REGISTRY.get("staging_decide")
    assert broker.check(stage_spec, {"decision": "accept", "item_ids": ["paper"]}, ctx).startswith("allowed (")
    assert broker._policy("commission_answer", "vault_write", False, session, granted=False) == "ask"

    uncommissioned = _ctx(vault, kind="mcp", session=session, tier="contribute")
    with pytest.raises(Refusal, match="PERMISSION_UNANSWERED"):
        Broker(mode="ask", tool_settings={"commission_answer": "ask"}, timeout=0.01).check(
            spec, {"commission_id": grant["commission_id"]}, uncommissioned)

    denied = Broker(mode="ask", tool_settings={"commission_answer": "deny"})
    with pytest.raises(Refusal, match="PERMISSION_DENIED"):
        denied.check(spec, {"commission_id": grant["commission_id"]}, ctx)


def test_commissioned_approval_satisfies_provenance_ask_only_inside_pinned_folder(vault, tmp_path):
    from resource_librarian.broker import Broker
    from resource_librarian.session import SessionStore
    from resource_librarian.staging import StagingStore
    from resource_librarian.index import IndexService
    from resource_librarian.registry import Context

    root = tmp_path / "connected-source-folder"
    outside = tmp_path / "other-folder"
    root.mkdir()
    outside.mkdir()
    session = SessionStore(vault).new("apply").id
    SessionStore(vault).append(session, {"type": "taint", "sources": ["fixture-third-party"]})
    vault.set_setting("promotion", "mode", "agent")
    store = StagingStore(vault)
    for item_id, file_path in (("inside", root / "inside.pdf"),
                               ("uncommissioned", root / "uncommissioned.pdf"),
                               ("outside", outside / "outside.pdf")):
        store.add({"id": item_id, "kind": "source", "source_kind": "document",
                   "name": item_id, "status": "staged", "sensitivity": "normal",
                   "file": str(file_path), "fields": {"file": str(file_path)}, "history": []})
    grant = _grant(CommissionStore(vault), vault, session_id=session, folder_root=str(root),
                   allowed_tools=["staging_decide"],
                   permitted_decisions=["approve_staged_sources"])
    broker = Broker(mode="ask", tool_settings={"staging_decide": "ask"}, timeout=0.01)
    commissioned = Context(tier="contribute", vault=vault, session=session, extras={
        "caller_kind": "mcp", "commission_id": grant["commission_id"], "broker": broker})
    index = IndexService(vault)
    commissioned.extras.update(index_service=index, index_access="core")

    try:
        approved = REGISTRY.call("staging_decide", {
            "item_ids": ["inside"], "decision": "approve"}, commissioned)
        assert approved.get("accepted") == 0 and approved.get("results", [{}])[0].get("status") == "approved", approved
        assert store.load("inside")["status"] == "approved"
        assert SessionStore(vault).load(session).taint_sources == ["fixture-third-party"]

        uncommissioned = Context(tier="contribute", vault=vault, session=session, extras={
            "caller_kind": "mcp", "broker": broker, "index_service": index,
            "index_access": "core"})
        refused = REGISTRY.call("staging_decide", {
            "item_ids": ["uncommissioned"], "decision": "approve"}, uncommissioned)
        assert refused.get("refused") in {"PERMISSION_UNANSWERED", "PHASE_GATE"}, refused
        assert store.load("uncommissioned")["status"] == "staged"
        provenance_only = Context(tier="contribute", vault=vault, session=session, extras={
            "caller_kind": "mcp", "_publication_review": ["fixture-third-party"]})
        provenance_broker = Broker(mode="auto", timeout=0.01)
        with pytest.raises(Refusal, match="PERMISSION_UNANSWERED"):
            provenance_broker.check(REGISTRY.get("staging_decide"), {
                "item_ids": ["uncommissioned"], "decision": "approve"}, provenance_only)

        outside_refused = REGISTRY.call("staging_decide", {
            "item_ids": ["outside"], "decision": "approve"}, commissioned)
        assert outside_refused.get("refused") == "PERMISSION_UNANSWERED", outside_refused
        assert store.load("outside")["status"] == "staged"
    finally:
        index.close()


def test_consolidated_answer_needs_no_second_broker_ask(vault):
    from resource_librarian.broker import Broker
    from resource_librarian.coordination import VaultWriter
    from resource_librarian.index import IndexService
    from resource_librarian.session import SessionStore
    from resource_librarian.staging import StagingStore
    from resource_librarian.registry import Context

    root = vault.root / "DataManagement"
    root.mkdir()
    StagingStore(vault).add({"id": "commissioned-source", "kind": "source",
                             "name": "commissioned-source", "status": "enriched",
                             "source_kind": "repository", "sensitivity": "normal",
                             "source_root": str(root), "history": [],
                             "review": {"coverage": "full", "draft": {
                                 "status": "ok", "bottom_line": "A bounded fixture source.",
                                 "what_it_solves": "Tests commissioned acceptance."}}})
    vault.set_setting("promotion", "mode", "agent")
    session = SessionStore(vault).new("apply").id
    SessionStore(vault).append(session, {"type": "taint", "sources": ["fixture-third-party"]})
    grant = _grant(CommissionStore(vault), vault, session_id=session, folder_root=str(root),
                   allowed_tools=["commission_question", "commission_answer", "staging_decide"],
                   permitted_decisions=["accept_sources"])
    ctx = Context(tier="contribute", vault=vault, session=session, extras={
        "caller_kind": "mcp", "commission_id": grant["commission_id"]})
    broker = Broker(mode="ask", tool_settings={"commission_answer": "ask",
                                                 "staging_decide": "ask"}, timeout=0.01)
    ctx.extras["broker"] = broker
    writer, index = VaultWriter(vault), IndexService(vault)
    ctx.extras.update(vault_writer=writer, index_service=index, index_access="core")
    try:
        question = REGISTRY.call("commission_question", {"commission_id": grant["commission_id"]}, ctx)
        assert "question_id" in question, question
        result = REGISTRY.call("commission_answer", {
            "commission_id": grant["commission_id"], "question_id": question["question_id"],
            "accept_ids": ["commissioned-source"], "defer_ids": []}, ctx)
    finally:
        index.close()
        writer.close()

    assert result["accepted"] == ["commissioned-source"], result
    assert result["handover"]["status"] == "completed"
    assert StagingStore(vault).load("commissioned-source")["status"] == "accepted"
    assert SessionStore(vault).load(session).taint_sources == ["fixture-third-party"]


def test_empty_consolidated_question_cannot_close_commission(vault):
    from resource_librarian.session import SessionStore
    from resource_librarian.tools import envelope

    session = SessionStore(vault).new("apply").id
    grant = _grant(CommissionStore(vault), vault, session_id=session,
                   allowed_tools=["commission_question", "commission_answer"],
                   permitted_decisions=["accept_sources"])
    ctx = _ctx(vault, kind="mcp", session=session, tier="contribute",
               commission_id=grant["commission_id"])
    question = envelope.commission_question(ctx, grant["commission_id"])
    assert question["status"] == "no_delegable_decisions"
    assert "do not answer an empty packet" in question["next"]
    with pytest.raises(Refusal, match="COMMISSION_NO_DELEGABLE_DECISIONS"):
        envelope.commission_answer(ctx, grant["commission_id"], question["question_id"], [], [])
    assert CommissionStore(vault).list()[0]["status"] == "active"


def test_person_grant_can_pin_an_explicit_external_folder(vault, tmp_path):
    from resource_librarian.tools.envelope import grant_commission

    external = tmp_path / "connected-source-folder"
    external.mkdir()
    ctx = _ctx(vault, kind="person", session="", tier="curate")
    ctx.extras["broker_settings"] = {}
    out = grant_commission(
        ctx, process="ingest-folder", inputs={"path": str(external), "limit": 1,
                                               "approve_folder_drafts": False, "start_batch": True},
        permitted_decisions=["approve_staged_sources", "start_batch"],
        expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        spend_ceiling_usd=1.0)
    assert out["folder_root"] == str(external.resolve())


def test_commissioned_ingestion_begin_approves_only_its_root_and_waits_for_batch(vault, monkeypatch):
    from resource_librarian.session import SessionStore
    from resource_librarian.staging import StagingStore
    from resource_librarian.tools import folders

    root = vault.root / "DataManagement"
    root.mkdir()
    session = SessionStore(vault).new("apply").id
    item_id = "paper-1"
    StagingStore(vault).add({"id": item_id, "kind": "source", "name": item_id,
                             "status": "staged", "sensitivity": "normal",
                             "source_root": str(root), "ref": str(root / "paper.pdf"),
                             "history": [], "review": {}})
    grant = _grant(CommissionStore(vault), vault, session_id=session,
                   folder_root=str(root),
                   allowed_tools=["ingestion_begin", "staging_decide", "process_approved"],
                   permitted_decisions=["approve_staged_sources", "start_batch"])
    ctx = _ctx(vault, kind="mcp", session=session, tier="contribute",
               commission_id=grant["commission_id"])
    original = REGISTRY.call
    process_calls = []
    staging = StagingStore(vault)

    def call(name, arguments, call_ctx):
        if name == "process_approved":
            process_calls.append(dict(arguments))
            return {"started": True, "run": "batch-test", "status": "finished"}
        if name == "staging_decide":
            process_calls.append({"tool": name, **dict(arguments)})
            for value in arguments["item_ids"]:
                item = staging.load(value)
                item["status"] = "approved"
                staging.save(item)
            return {"results": [{"id": item_id, "status": "approved"}]}
        return original(name, arguments, call_ctx)

    monkeypatch.setattr(REGISTRY, "call", call)
    out = folders.ingestion_begin(ctx, str(root))
    assert out["approved"] == 1 and out["started"] is True and not out.get("held"), out
    assert process_calls[0]["tool"] == "staging_decide"
    assert process_calls[0]["decision"] == "approve"
    assert process_calls[1] == {"background": False}


def test_commissioned_process_approved_is_folder_scoped_and_satisfies_provenance_ask(
        vault, tmp_path, monkeypatch):
    from resource_librarian.broker import Broker
    from resource_librarian.session import SessionStore
    from resource_librarian.staging import StagingStore
    from resource_librarian.registry import Context
    from resource_librarian import batch

    root = tmp_path / "connected-source-folder"
    outside = tmp_path / "another-connected-folder"
    root.mkdir()
    outside.mkdir()
    session = SessionStore(vault).new("apply").id
    SessionStore(vault).append(session, {"type": "taint", "sources": ["third-party-paper"]})
    staging = StagingStore(vault)
    for item_id, item_root in (("inside", root), ("outside", outside)):
        staging.add({"id": item_id, "kind": "source", "source_kind": "document",
                     "name": item_id, "status": "approved", "sensitivity": "normal",
                     "source_root": str(item_root), "file": str(item_root / f"{item_id}.pdf"),
                     "fields": {"file": str(item_root / f"{item_id}.pdf")}, "history": []})

    inputs = {"path": str(root), "limit": 2, "approve_folder_drafts": False, "start_batch": True}
    grant = _grant(CommissionStore(vault), vault, session_id=session,
                   inputs=inputs, folder_root=str(root),
                   allowed_tools=["process_approved"],
                   permitted_decisions=["start_batch"])
    broker = Broker(mode="ask", tool_settings={"process_approved": "ask"}, timeout=0.01)
    ctx = Context(tier="contribute", vault=vault, session=session, extras={
        "caller_kind": "mcp", "commission_id": grant["commission_id"],
        "commission_process": "ingest-folder", "commission_inputs_digest": grant["inputs_digest"],
        "_commissioned_batch_item_ids": ["inside"], "broker": broker})

    # The actual batch reservation sees only the source IDs emitted by the Core's scoped
    # staging decision. It cannot sweep the other approved source in this library.
    worker_contexts = []
    monkeypatch.setattr(batch, "_run", lambda worker_ctx, *args, **kwargs:
                        worker_contexts.append(worker_ctx))
    result = REGISTRY.call("process_approved", {"background": False}, ctx)
    assert result.get("started") is True, result
    run_items = batch.RunStore(vault).events(result["run"])[0]["items"]
    assert run_items == ["inside"]
    assert [worker.session for worker in worker_contexts] == [session]
    assert "_publication_review" not in worker_contexts[0].extras
    assert SessionStore(vault).load(session).taint_sources == ["process_approved", "third-party-paper"]
    assert staging.load("inside")["status"] == "processing"
    assert staging.load("outside")["status"] == "approved"

    # Non-commissioned starts keep their historical sessionless worker context.
    person_ctx = Context(tier="curate", vault=vault, session=session,
                         extras={"caller_kind": "person"})
    batch.start(person_ctx, requested_by="person")
    assert [worker.session for worker in worker_contexts] == [session, None]


def test_commissioned_process_approved_fails_closed_for_missing_or_wrong_folder_scope(
        vault, tmp_path, monkeypatch):
    from resource_librarian.broker import Broker
    from resource_librarian.session import SessionStore
    from resource_librarian.staging import StagingStore
    from resource_librarian.registry import Context
    from resource_librarian import batch

    root = tmp_path / "connected-source-folder"
    outside = tmp_path / "outside-folder"
    root.mkdir()
    outside.mkdir()
    session = SessionStore(vault).new("apply").id
    SessionStore(vault).append(session, {"type": "taint", "sources": ["third-party-paper"]})
    staging = StagingStore(vault)
    for item_id, item_root in (("inside", root), ("outside", outside)):
        staging.add({"id": item_id, "kind": "source", "status": "approved",
                     "sensitivity": "normal", "source_root": str(item_root),
                     "file": str(item_root / f"{item_id}.pdf"), "history": []})
    inputs = {"path": str(root), "limit": 2, "approve_folder_drafts": False, "start_batch": True}
    grant = _grant(CommissionStore(vault), vault, session_id=session,
                   inputs=inputs, folder_root=str(root),
                   allowed_tools=["process_approved"], permitted_decisions=["start_batch"])
    starts = []
    monkeypatch.setattr(batch, "start", lambda *args, **kwargs: starts.append(kwargs) or
                        {"started": True, "run": "unexpected"})

    def context(item_ids, broker):
        return Context(tier="contribute", vault=vault, session=session, extras={
            "caller_kind": "mcp", "commission_id": grant["commission_id"],
            "commission_process": "ingest-folder", "commission_inputs_digest": grant["inputs_digest"],
            "_commissioned_batch_item_ids": item_ids, "broker": broker})

    wrong_scope = REGISTRY.call("process_approved", {"background": False},
                                context(["inside", "outside"], Broker(mode="auto", timeout=0.01)))
    assert wrong_scope.get("refused") == "PERMISSION_UNANSWERED", wrong_scope
    no_core_scope = REGISTRY.call("process_approved", {"background": False},
                                  context(None, Broker(mode="auto", timeout=0.01)))
    assert no_core_scope.get("refused") == "PERMISSION_UNANSWERED", no_core_scope
    denied = REGISTRY.call("process_approved", {"background": False},
                           context(["inside"], Broker(mode="ask", tool_settings={
                               "process_approved": "deny"}, timeout=0.01)))
    assert denied.get("refused") == "PERMISSION_DENIED", denied
    planned = REGISTRY.call("process_approved", {"background": False},
                            context(["inside"], Broker(mode="plan", timeout=0.01)))
    assert planned.get("refused") == "PERMISSION_DENIED", planned
    assert starts == []
    assert staging.load("inside")["status"] == "approved"
    assert staging.load("outside")["status"] == "approved"
