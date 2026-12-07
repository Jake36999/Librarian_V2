"""Offline unit and API route tests for DeepInfra endpoints and billing reconciliation (REX-05 / FND-15)."""
from __future__ import annotations

import threading
import urllib.error

import pytest

from resource_librarian import agent_runtime, deepinfra_api, providers, usage_log
from resource_librarian.app import App, build
from resource_librarian.keys import KeyStore
from resource_librarian.loop import Loop
from resource_librarian.providers import Reply, Scripted
from test_app import Client


def test_account_balance_sign_and_list_models() -> None:
    def transport(method: str, url: str, headers: dict, body, timeout: float):
        assert headers["Authorization"] == "Bearer test-di-key"
        if "payment/checklist" in url:
            return {"status": 200, "body": {"stripe_balance": -14.75, "suspended": False, "billing_type": "prepaid"}}
        if url == deepinfra_api.MODELS_URL:
            return {"status": 200, "body": {"data": [{"id": "b-model"}, {"id": "a-model"}]}}
        return {"status": 404, "body": {}}

    bal = deepinfra_api.account_balance("test-di-key", transport=transport)
    assert bal["ok"] is True
    assert bal["raw_stripe_balance"] == -14.75
    assert bal["credit_remaining_usd"] == 14.75
    assert bal["amount_owed_usd"] == 0.0
    assert bal["balance_usd"] == 14.75
    assert bal["balance_sign_convention"] == "positive_credit"
    assert bal["billing_type"] == "prepaid"
    assert bal["suspended"] is False

    # Positive stripe_balance represents amount owed, never prepaid credit.
    owed = deepinfra_api.account_balance(
        "test-di-key",
        transport=lambda m, u, h, t: {"status": 200, "body": {"stripe_balance": 3.25, "suspended": False}},
    )
    assert owed["credit_remaining_usd"] == 0.0
    assert owed["amount_owed_usd"] == 3.25
    assert owed["balance_usd"] == -3.25

    models = deepinfra_api.list_models("test-di-key", transport=transport)
    assert models == {"ok": True, "status": 200, "models": ["a-model", "b-model"], "missing_scope": "", "error": ""}


def test_request_costs_nano_usd_and_scope_errors() -> None:
    seen_bodies = []

    def ok_transport(method: str, url: str, headers: dict, body, timeout: float):
        assert method == "POST"
        assert url == deepinfra_api.REQUEST_COSTS_URL
        seen_bodies.append(body)
        return {
            "status": 200,
            "body": {
                "costs": [
                    {"requestId": "R1", "costNanoUsd": 25_000_000},  # $0.025
                    {"requestId": "R2", "costNanoUsd": 1_500_000},   # $0.0015
                ]
            },
        }

    res = deepinfra_api.request_costs("k", ["R1", "R2", "R1"], transport=ok_transport)
    assert res["ok"] is True
    assert res["matched"] == ["R1", "R2"]
    assert res["missing"] == []
    assert res["total_cost_usd"] == pytest.approx(0.0265)
    assert seen_bodies == [{"requestIds": ["R1", "R2"]}]

    def err_403(method: str, url: str, headers: dict, body, timeout: float):
        raise urllib.error.HTTPError(url, 403, "Forbidden", hdrs=None, fp=None)

    forbidden = deepinfra_api.request_costs("k", ["R1"], transport=err_403)
    assert forbidden["ok"] is False
    assert forbidden["status"] == 403
    assert forbidden["missing_scope"] == "billing:read"


def test_tokenize_scoped_jwt_and_models_meta_endpoints() -> None:
    deepinfra_api.clear_tokenize_cache()
    calls = {"tokenize": 0}

    def transport(method: str, url: str, headers: dict, body, timeout: float):
        if url == deepinfra_api.TOKENIZE_URL:
            calls["tokenize"] += 1
            return {"status": 200, "body": {"token_count": 321, "max_model_len": 32768}}
        if url == deepinfra_api.SCOPED_JWT_URL and method == "POST":
            return {"status": 200, "body": {"token": "jwt_abc", "token_id": "tok_1", "spending_limit": 2.5}}
        if deepinfra_api.SCOPED_JWT_URL in url and method == "GET":
            return {"status": 200, "body": {"token_id": "tok_1", "spending_current": 0.125, "spending_limit": 2.5}}
        if url == deepinfra_api.OPENAI_MODELS_META_URL:
            return {
                "status": 200,
                "body": {
                    "data": [
                        {
                            "id": "deepseek/v3",
                            "metadata": {
                                "context_length": 65536,
                                "max_tokens": 8192,
                                "pricing": {"input_tokens": 0.0000003, "output_tokens": 0.0000009},
                            },
                        }
                    ]
                },
            }
        if url == deepinfra_api.RATE_LIMIT_URL:
            return {"status": 200, "body": {"rate_limit": 200, "tpm_rate_limit": 500000}}
        return {"status": 404, "body": {}}

    tok1 = deepinfra_api.tokenize("k", "deepseek/v3", [{"role": "user", "content": "hello"}], transport=transport)
    tok2 = deepinfra_api.tokenize("k", "deepseek/v3", [{"role": "user", "content": "hello"}], transport=transport)
    assert tok1["ok"] is True and tok1["token_count"] == 321 and tok1["max_model_len"] == 32768 and not tok1["cached"]
    assert tok2["cached"] is True and calls["tokenize"] == 1

    created = deepinfra_api.create_scoped_jwt("k", models=["deepseek/v3"], expires_delta=900, spending_limit=2.5, transport=transport)
    assert created["ok"] is True and created["token"] == "jwt_abc" and created["token_id"] == "tok_1"
    inspected = deepinfra_api.inspect_scoped_jwt("k", "tok_1", transport=transport)
    assert inspected["ok"] is True and inspected["spending_current"] == 0.125

    meta = deepinfra_api.list_models_with_meta(transport=transport, ttl_seconds=0)
    assert meta["ok"] is True
    assert meta["models"]["deepseek/v3"]["usd_per_mtok_in"] == pytest.approx(0.3)
    assert meta["models"]["deepseek/v3"]["usd_per_mtok_out"] == pytest.approx(0.9)

    limits = deepinfra_api.rate_limits("k", transport=transport)
    assert limits["ok"] is True and limits["rate_limit"] == 200


def test_reconcile_spend_windowed_states(vault) -> None:
    # Old-day call ($1.00) must not break a windowed reconciliation starting today.
    old_file = usage_log.UsageLog(vault).folder() / "usage-20261201.jsonl"
    old_file.parent.mkdir(parents=True, exist_ok=True)
    old_file.write_text('{"ts":"2026-12-01T10:00:00+00:00","role":"lead","usd":1.0,"request_id":"rid-old"}\n', encoding="utf-8")

    usage_log.record_call(vault, role="lead", task="chat", model="m1", usd=0.025, request_id="rid-1")
    rid_res = usage_log.reserve_budget(vault, estimate_usd=0.01, role="lead", task="pending")
    usage_log.settle_budget(vault, rid_res["id"], outcome="unknown")

    def ok_transport(method: str, url: str, headers: dict, body, timeout: float):
        if "payment/checklist" in url:
            return {"status": 200, "body": {"stripe_balance": -9.95, "suspended": False, "billing_type": "prepaid"}}
        if url == deepinfra_api.REQUEST_COSTS_URL:
            assert body == {"requestIds": ["rid-1"]}
            return {"status": 200, "body": [{"requestId": "rid-1", "costNanoUsd": 25_000_000}]}
        return {"status": 404, "body": {}}

    rec = deepinfra_api.reconcile_spend(vault, api_key="k", start_time="2026-12-06T00:00:00", transport=ok_transport)
    assert rec["status"] == "reconciled"
    assert rec["window_local_usd"] == pytest.approx(0.025)
    assert rec["all_time_local_usd"] == pytest.approx(1.025)
    assert rec["matched_request_ids"] == ["rid-1"]
    assert rec["unmatched_local_request_ids"] == []
    assert rec["remote_credit_remaining_usd"] == 9.95
    assert rec["delta_usd"] == 0.0

    # Mismatch (> $0.01 delta)
    def mismatch_transport(method: str, url: str, headers: dict, body, timeout: float):
        if "payment/checklist" in url:
            return {"status": 200, "body": {"stripe_balance": -9.90}}
        return {"status": 200, "body": [{"requestId": "rid-1", "costNanoUsd": 150_000_000}]}

    mis = deepinfra_api.reconcile_spend(vault, api_key="k", start_time="2026-12-06T00:00:00", transport=mismatch_transport)
    assert mis["status"] == "mismatch"
    assert mis["delta_usd"] == pytest.approx(0.125)

    no_key = deepinfra_api.reconcile_spend(vault, api_key="")
    assert no_key["status"] == "remote_unavailable"

    usage_log.record_call(vault, role="lead", task="chat", model="m1", tokens_in=500, tokens_out=100)
    unpriced = deepinfra_api.reconcile_spend(vault, api_key="k", start_time="2026-12-06T00:00:00", transport=ok_transport)
    assert unpriced["status"] == "unpriced_local_calls"
    assert unpriced["unpriced_calls"] == 1


def test_loop_fit_context_clamps_observed_max_model_len_and_narrows_small_window(vault) -> None:
    providers.record_observed_context_limit("deepinfra", "deepseek/v3-test", 32768)
    assert providers.observed_context_limit("deepinfra", "deepseek/v3-test") == 32768

    prov = Scripted(lambda s, m, t: Reply(text="ok"))
    prov.name = "deepinfra"
    prov.model = "deepseek/v3-test"
    loop = Loop(vault, prov, tier="contribute", extras={"use_tool_bundles": True})
    loop.context_limit = 131072
    loop.profile_output_budget = 4096

    # Small window (32768) clamps bound and narrows tools to <= 18 core tools (FND-15).
    tools = loop.tools()
    assert len(tools) <= agent_runtime.SMALL_WINDOW_CAP
    trace = loop.ctx.extras.get("bundle_offer_trace") or {}
    assert trace.get("omitted_by_reason", {}).get("small_window_narrowed", 0) > 0

    # Inject tokenize_fn returning live max_model_len = 8192 and verify clamping.
    loop.ctx.extras["tokenize_fn"] = lambda model, msgs, tdefs: {
        "ok": True,
        "token_count": 500 if len(msgs) <= 1 else 1500,
        "max_model_len": 8192,
    }
    sys_out, view_out, report = loop._fit_context("sys", [{"role": "user", "content": "hi"}], tools)
    assert report["bound"] == 8192
    assert report["bound_source"] == "observed_limit"


def test_budget_and_reconcile_http_routes(vault, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("LIBRARIAN_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.delenv("DEEPINFRA_API_KEY", raising=False)
    vault.set_setting("budget", "ceiling_usd", 1.50)
    usage_log.record_call(vault, role="ocr", task="page", model="m1", usd=0.25, request_id="rid-app-1")

    app = App(vault, token="budget-tok", keys=KeyStore(use_keyring=False), broker_timeout=5, host_managed=False)
    server = build(app)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        client = Client(server, "budget-tok")
        status, body = client.get("/api/budget")
        assert status == 200
        assert body["ceiling_usd"] == 1.50
        assert body["spent_usd"] == 0.25
        assert body["committed_usd"] == 0.25
        assert body["remaining_usd"] == 1.25
        assert body["over"] is False
        assert "by_ledger" in body

        status, rec = client.get("/api/spend/reconcile")
        assert status == 200
        assert rec["status"] == "remote_unavailable"
        assert rec["local_request_ids"] == ["rid-app-1"]
    finally:
        server.shutdown()
        app.close_runtime()
