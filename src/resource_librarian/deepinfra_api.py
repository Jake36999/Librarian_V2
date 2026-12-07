"""Read-only DeepInfra account, usage, and billing reconciliation client (REX-05 / FND-15)."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

BALANCE_URL = "https://api.deepinfra.com/payment/checklist?compute_owed=true"
USAGE_URL = "https://api.deepinfra.com/v1/usage"
MODELS_URL = "https://api.deepinfra.com/v1/models"

Transport = Callable[[str, str, dict[str, str], float], dict[str, Any]]


def _default_transport(method: str, url: str, headers: dict[str, str], timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(url, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", "replace")
        body = json.loads(raw) if raw.strip() else {}
        return {"status": int(getattr(resp, "status", 200)), "body": body}


def _auth_headers(api_key: str) -> dict[str, str]:
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _get_json(
    url: str,
    api_key: str,
    *,
    timeout: float = 30.0,
    transport: Transport | None = None,
) -> tuple[bool, int, Any, str]:
    if not api_key:
        return False, 0, None, "DEEPINFRA_API_KEY is not set"
    call = transport or _default_transport
    try:
        result = call("GET", url, _auth_headers(api_key), timeout)
        if isinstance(result, dict) and "status" in result and "body" in result:
            status = int(result.get("status") or 200)
            body = result.get("body")
        else:
            status = 200
            body = result
        if status >= 400:
            return False, status, body, f"DeepInfra HTTP {status}"
        return True, status, body, ""
    except urllib.error.HTTPError as exc:
        return False, int(exc.code), None, f"DeepInfra HTTP {exc.code}"
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, TypeError) as exc:
        return False, 0, None, f"{type(exc).__name__}: {exc}"


def account_balance(
    api_key: str,
    *,
    timeout: float = 30.0,
    transport: Transport | None = None,
) -> dict[str, Any]:
    ok, status, body, error = _get_json(BALANCE_URL, api_key, timeout=timeout, transport=transport)
    if not ok or not isinstance(body, dict):
        return {
            "ok": False,
            "status": status,
            "balance_usd": None,
            "currency": "USD",
            "suspended": None,
            "billing_type": "",
            "raw": body if isinstance(body, dict) else {},
            "error": error or "invalid balance payload",
        }
    bal = body.get("stripe_balance")
    balance_usd = float(bal) if isinstance(bal, (int, float)) and not isinstance(bal, bool) else None
    return {
        "ok": True,
        "status": status,
        "balance_usd": balance_usd,
        "currency": "USD",
        "suspended": bool(body.get("suspended")),
        "billing_type": str(body.get("billing_type") or ""),
        "raw": dict(body),
        "error": "",
    }


def usage_records(
    api_key: str,
    *,
    start_time: str = "",
    end_time: str = "",
    request_id: str = "",
    timeout: float = 30.0,
    transport: Transport | None = None,
) -> dict[str, Any]:
    params: dict[str, str] = {}
    if start_time:
        params["start_time"] = start_time
    if end_time:
        params["end_time"] = end_time
    if request_id:
        params["request_id"] = request_id
    url = USAGE_URL + (f"?{urllib.parse.urlencode(params)}" if params else "")
    ok, status, body, error = _get_json(url, api_key, timeout=timeout, transport=transport)
    if not ok:
        return {"ok": False, "status": status, "records": [], "total_cost_usd": None, "error": error}
    records: list[dict[str, Any]] = []
    if isinstance(body, list):
        records = [dict(r) for r in body if isinstance(r, dict)]
    elif isinstance(body, dict):
        for key in ("records", "items", "usage", "data", "requests"):
            if isinstance(body.get(key), list):
                records = [dict(r) for r in body[key] if isinstance(r, dict)]
                break
        if not records and ("request_id" in body or "cost" in body or "cost_usd" in body or "estimated_cost" in body):
            records = [dict(body)]
    total = 0.0
    priced_count = 0
    for rec in records:
        val = rec.get("cost_usd", rec.get("estimated_cost", rec.get("cost")))
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            total += float(val)
            priced_count += 1
    return {
        "ok": True,
        "status": status,
        "records": records,
        "total_cost_usd": round(total, 6) if priced_count or not records else None,
        "error": "",
    }


def list_models(
    api_key: str,
    *,
    timeout: float = 30.0,
    transport: Transport | None = None,
) -> dict[str, Any]:
    ok, status, body, error = _get_json(MODELS_URL, api_key, timeout=timeout, transport=transport)
    if not ok or not isinstance(body, dict):
        return {"ok": False, "status": status, "models": [], "error": error or "invalid model payload"}
    models = sorted(str(m.get("id")) for m in (body.get("data") or []) if isinstance(m, dict) and m.get("id"))
    return {"ok": True, "status": status, "models": models, "error": ""}


def _local_request_rows(vault: Any, *, start_time: str = "", end_time: str = "") -> list[dict[str, Any]]:
    from .usage_log import UsageLog

    rows: list[dict[str, Any]] = []
    folder = UsageLog(vault).folder()
    if not folder.is_dir():
        return rows
    for path in sorted(folder.glob("usage-*.jsonl")):
        for text in path.read_text(encoding="utf-8").splitlines():
            if not text.strip():
                continue
            try:
                line = json.loads(text)
            except ValueError:
                continue
            if not isinstance(line, dict):
                continue
            ts = str(line.get("ts") or "")
            if start_time and ts and ts < start_time:
                continue
            if end_time and ts and ts > end_time:
                continue
            rows.append(line)
    return rows


def reconcile_spend(
    vault: Any,
    *,
    api_key: str = "",
    start_time: str = "",
    end_time: str = "",
    timeout: float = 30.0,
    transport: Transport | None = None,
) -> dict[str, Any]:
    """Compare local ``usage_log`` + ``budget-reservations.jsonl`` against DeepInfra billing APIs."""
    from .usage_log import budget_details

    local = budget_details(vault)
    local_rows = _local_request_rows(vault, start_time=start_time, end_time=end_time)
    local_rids = sorted({str(r.get("request_id")) for r in local_rows if r.get("request_id")})

    if not api_key:
        return {
            "status": "remote_unavailable",
            "local_spent_usd": local["spent_usd"],
            "local_reserved_usd": local["reserved_usd"],
            "local_unknown_liability_usd": local["unknown_liability_usd"],
            "local_committed_usd": local["committed_usd"],
            "unpriced_calls": local["unpriced_calls"],
            "local_request_ids": local_rids,
            "matched_request_ids": [],
            "unmatched_local_request_ids": local_rids,
            "remote_balance_usd": None,
            "remote_usage_usd": None,
            "delta_usd": None,
            "errors": ["DEEPINFRA_API_KEY is not set"],
        }

    balance = account_balance(api_key, timeout=timeout, transport=transport)
    usage = usage_records(api_key, start_time=start_time, end_time=end_time, timeout=timeout, transport=transport)
    errors = [e for e in (balance.get("error"), usage.get("error")) if e]

    remote_rids = {
        str(rec.get("request_id") or rec.get("id") or "")
        for rec in usage.get("records", [])
        if rec.get("request_id") or rec.get("id")
    }
    matched = [rid for rid in local_rids if rid in remote_rids]
    unmatched = [rid for rid in local_rids if rid not in remote_rids]

    remote_usage_usd = usage.get("total_cost_usd") if usage.get("ok") else None
    delta_usd = (
        round(float(remote_usage_usd) - float(local["spent_usd"]), 6)
        if isinstance(remote_usage_usd, (int, float))
        else None
    )

    if not usage.get("ok") and not balance.get("ok"):
        status = "remote_unavailable"
    elif isinstance(delta_usd, float) and abs(delta_usd) > 0.01:
        status = "mismatch"
    elif local["unpriced_calls"] > 0:
        status = "unpriced_local_calls"
    elif not usage.get("ok"):
        status = "remote_unavailable"
    else:
        status = "reconciled"

    return {
        "status": status,
        "local_spent_usd": local["spent_usd"],
        "local_reserved_usd": local["reserved_usd"],
        "local_unknown_liability_usd": local["unknown_liability_usd"],
        "local_committed_usd": local["committed_usd"],
        "unpriced_calls": local["unpriced_calls"],
        "local_request_ids": local_rids,
        "matched_request_ids": matched,
        "unmatched_local_request_ids": unmatched,
        "remote_balance_usd": balance.get("balance_usd") if balance.get("ok") else None,
        "remote_usage_usd": remote_usage_usd,
        "delta_usd": delta_usd,
        "errors": errors,
    }
