"""Offline unit and API route tests for deepinfra_api billing reconciliation (REX-05 / FND-15)."""
from __future__ import annotations

import threading
import urllib.error

from resource_librarian import deepinfra_api, usage_log
from resource_librarian.app import App, build
from resource_librarian.keys import KeyStore
from test_app import Client


def test_account_balance_and_list_models() -> None:
    def transport(method: str, url: str, headers: dict, timeout: float):
        assert headers["Authorization"] == "Bearer test-di-key"
        if "payment/checklist" in url:
            return {"status": 200, "body": {"stripe_balance": 14.75, "suspended": False, "billing_type": "prepaid"}}
        if url == deepinfra_api.MODELS_URL:
            return {"status": 200, "body": {"data": [{"id": "b-model"}, {"id": "a-model"}]}}
        return {"status": 404, "body": {}}

    bal = deepinfra_api.account_balance("test-di-key", transport=transport)
    assert bal["ok"] is True
    assert bal["balance_usd"] == 14.75
    assert bal["billing_type"] == "prepaid"
    assert bal["suspended"] is False

    models = deepinfra_api.list_models("test-di-key", transport=transport)
    assert models == {"ok": True, "status": 200, "models": ["a-model", "b-model"], "error": ""}


def test_usage_records_handles_http_errors_gracefully() -> None:
    def err_404(method: str, url: str, headers: dict, timeout: float):
        raise urllib.error.HTTPError(url, 404, "Not Found", hdrs=None, fp=None)

    res = deepinfra_api.usage_records("test-di-key", transport=err_404)
    assert res["ok"] is False
    assert res["status"] == 404
    assert res["records"] == []
    assert "404" in res["error"]


def test_reconcile_spend_states(vault) -> None:
    usage_log.record_call(vault, role="lead", task="chat", model="m1", usd=0.025, request_id="rid-1")
    rid_res = usage_log.reserve_budget(vault, estimate_usd=0.01, role="lead", task="pending")
    usage_log.settle_budget(vault, rid_res["id"], outcome="unknown")

    # 1) Reconciled
    def ok_transport(method: str, url: str, headers: dict, timeout: float):
        if "payment/checklist" in url:
            return {"status": 200, "body": {"stripe_balance": 9.95, "suspended": False, "billing_type": "prepaid"}}
        return {"status": 200, "body": {"records": [{"request_id": "rid-1", "cost_usd": 0.025}]}}

    rec = deepinfra_api.reconcile_spend(vault, api_key="k", transport=ok_transport)
    assert rec["status"] == "reconciled"
    assert rec["matched_request_ids"] == ["rid-1"]
    assert rec["unmatched_local_request_ids"] == []
    assert rec["local_unknown_liability_usd"] == 0.01
    assert rec["remote_balance_usd"] == 9.95
    assert rec["delta_usd"] == 0.0

    # 2) Mismatch (> $0.01 delta)
    def mismatch_transport(method: str, url: str, headers: dict, timeout: float):
        if "payment/checklist" in url:
            return {"status": 200, "body": {"stripe_balance": 9.90}}
        return {"status": 200, "body": {"records": [{"request_id": "rid-1", "cost_usd": 0.15}]}}

    mis = deepinfra_api.reconcile_spend(vault, api_key="k", transport=mismatch_transport)
    assert mis["status"] == "mismatch"
    assert mis["delta_usd"] == 0.125

    # 3) Remote unavailable when no key / unreachable
    no_key = deepinfra_api.reconcile_spend(vault, api_key="")
    assert no_key["status"] == "remote_unavailable"

    # 4) Unpriced local calls flagged cleanly
    usage_log.record_call(vault, role="lead", task="chat", model="m1", tokens_in=500, tokens_out=100)
    unpriced = deepinfra_api.reconcile_spend(vault, api_key="k", transport=ok_transport)
    assert unpriced["status"] == "unpriced_local_calls"
    assert unpriced["unpriced_calls"] == 1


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

        status, rec = client.get("/api/spend/reconcile")
        assert status == 200
        assert rec["status"] == "remote_unavailable"
        assert rec["local_request_ids"] == ["rid-app-1"]
    finally:
        server.shutdown()
        app.close_runtime()
