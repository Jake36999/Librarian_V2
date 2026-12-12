"""An out-of-prediction step is still inside the pinned parent mandate."""
from datetime import datetime, timedelta, timezone
import threading

import pytest
import yaml

from resource_librarian import tools, workflows, process_scope
from resource_librarian.commissions import CommissionStore
from resource_librarian.model_invocation import InvocationRuntime
from resource_librarian.providers import Reply, Scripted
from resource_librarian.registry import Context
from resource_librarian.rules import Refusal
from resource_librarian.usage_log import committed_usd


def definition(max_calls):
    return {"workflow": "bounded-review", "purpose": "Locate the two approved notes",
            "mandate": {"effects": ["read"], "max_tier": "consult", "open_world": False},
            "scope_adjudication": {"predicted": [], "max_calls": max_calls},
            "steps": [{"id": "first", "action": "list_files", "args": {"folder": "Inbox"}},
                      {"id": "second", "action": "list_files", "args": {"folder": "Sources"}}]}


def test_exact_scope_checkpoint_rejects_agent_and_accepts_person_once(vault, monkeypatch):
    library = workflows.Library(vault)
    library.save(yaml.safe_dump(definition(0)), accepted_by_person=True)
    agent = Context(tier="contribute", vault=vault)
    person = Context(tier="curate", vault=vault, extras={"caller_kind": "person"})
    monkeypatch.setattr(process_scope, "judge", lambda *args: pytest.fail("scope cap was bypassed"))
    first = workflows.Runner(library, agent).start("bounded-review")
    assert first["reason"] == "scope_person" and first["at"] == "first"
    with pytest.raises(Refusal, match="only a person"):
        workflows.Runner(library, agent).resume(first["run"], {"first": "approve_once"})
    second = workflows.Runner(library, person).resume(first["run"], {"first": "approve_once"})
    assert second["reason"] == "scope_person" and second["at"] == "second"
    done = workflows.Runner(library, person).resume(first["run"], {"second": "approve_once"})
    assert done["status"] == "finished"
    assert [row["model"] for row in done["scope_decisions"]] == ["person", "person"]


def test_oracle_requires_independence_and_reserves_both_budgets(vault, monkeypatch):
    library = workflows.Library(vault)
    library.save(yaml.safe_dump(definition(1)), accepted_by_person=True)
    vault.set_setting("budget", "ceiling_usd", 0.50)
    owner = Context(tier="curate", vault=vault, extras={"caller_kind": "person"})
    store = CommissionStore(vault)
    grant = store.create(owner, process="bounded-review", inputs={}, permitted_decisions=[],
                         allowed_tools=["list_files"], expires_at=(datetime.now(timezone.utc) +
                         timedelta(hours=1)).isoformat(), step_budget=5, spend_ceiling_usd=0.20)
    token = grant["commission_id"]
    called = []

    def reply(*args):
        row = store._row(store._load(), token)
        assert row["spent_usd"] == pytest.approx(0.01)
        assert committed_usd(vault) == pytest.approx(0.01)
        called.append(True)
        return Reply(text='{"decision":"allow","reason":"The exact read is in scope."}',
                     model="scope-oracle", usage={"estimated_cost_usd": 0.0})

    provider = Scripted(reply)
    provider.model = "scope-oracle"
    runtime = InvocationRuntime(budget_vault=vault, cost_estimator=lambda *args: 0.01)
    agent = Context(tier="contribute", vault=vault, session="",
                    extras={"caller_kind": "mcp", "commission_id": token, "invocation_runtime": runtime,
                            "work_route": lambda role, context: {"provider": provider},
                            "cancel": threading.Event(), "model": "scope-oracle"})
    from resource_librarian.session import SessionStore
    agent.session = SessionStore(vault).new("explore").id
    proposal = {"purpose": "warehouse study"}
    unqualified = process_scope.judge(agent, "bounded-review", "scope1", "r1", proposal,
                                      expected_commission=grant["commission_ref"])
    assert unqualified["decision"] == "person" and not called
    agent.extras["model"] = "scope-lead"
    result = workflows.Runner(library, agent).start("bounded-review")
    events = workflows.RunStore(vault).events(result["run"])
    assert result.get("reason") == "scope_person" and result.get("at") == "second", result
    assert len(called) == 1 and len([e for e in events if e["type"] == "scope_dispatched"]) == 1
    assert any(row["decision"] == "allow" and row["model"] == "scope-oracle" for row in events
               if row["type"] == "scope_decision")
