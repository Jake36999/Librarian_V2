"""A durable, compact record of every model call's usage.

The Core's InvocationRuntime already emits a bounded trace row per call: role, task, models, outcome,
elapsed time and normalised token usage. It never carries prompts, source text or hidden reasoning.
This writes the useful part of each row to `.librarian/runtime/usage-YYYYMMDD.jsonl`, one short line
per call, so a large ingestion can be audited and capped after the fact. Tokens are always recorded;
dollars too when the provider reports them (DeepInfra's `estimated_cost`), which the ceiling counts.

Logging never breaks a model call: any failure is swallowed.
"""
from __future__ import annotations

import contextlib
import json
import math
import os
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_WRITE = threading.Lock()
_LOCK_TIMEOUT = 10.0
_EPS = 1e-12
_UNPRICED_RESERVE_USD = 0.0005


class BudgetCeilingError(ValueError):
    """Raised when a pre-flight spend reservation would reach or exceed ``[budget] ceiling_usd``."""


def reservation_ledger_path(vault: Any) -> Path:
    return vault.librarian / "runtime" / "budget-reservations.jsonl"


@contextlib.contextmanager
def _spend_lock(vault: Any):
    from .coordination import exclusive_file_lock

    lock_path = reservation_ledger_path(vault).with_suffix(".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with _WRITE:
        with exclusive_file_lock(lock_path, timeout=_LOCK_TIMEOUT):
            yield


def _finite_nonneg(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite non-negative number")
    out = float(value)
    if not math.isfinite(out) or out < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return out


def _read_reservation_entries(vault: Any) -> list[dict[str, Any]]:
    path = reservation_ledger_path(vault)
    if not path.is_file():
        return []
    entries: list[dict[str, Any]] = []
    for text in path.read_text(encoding="utf-8").splitlines():
        if not text.strip():
            continue
        try:
            row = json.loads(text)
        except ValueError:
            continue
        if isinstance(row, dict):
            entries.append(row)
    return entries


def _reservation_totals_unlocked(vault: Any) -> tuple[float, float]:
    """Return ``(open_reserved_usd, unknown_liability_usd)`` from ``budget-reservations.jsonl``."""
    reserved: dict[str, float] = {}
    settled: dict[str, float] = {}
    released: set[str] = set()
    for row in _read_reservation_entries(vault):
        kind = row.get("type")
        rid = str(row.get("id") or "")
        if not rid:
            continue
        if kind == "reserve":
            reserved[rid] = float(row.get("amount") or 0.0)
        elif kind == "settle" and rid not in settled and rid not in released:
            settled[rid] = float(row.get("liability_usd") or 0.0)
        elif kind == "release" and rid not in settled:
            released.add(rid)
    open_reserved = sum(amt for rid, amt in reserved.items() if rid not in settled and rid not in released)
    unknown_liability = sum(settled.values())
    return round(open_reserved, 8), round(unknown_liability, 8)


def _append_reservation_unlocked(vault: Any, entry: dict[str, Any]) -> None:
    path = reservation_ledger_path(vault)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, separators=(",", ":")) + "\n")
        handle.flush()
        with contextlib.suppress(OSError):
            os.fsync(handle.fileno())


def _ceiling_value(vault: Any, ceiling_usd: float | None = None) -> float | None:
    raw = ceiling_usd if ceiling_usd is not None else vault.setting("budget", "ceiling_usd")
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        val = float(raw)
        if math.isfinite(val):
            return val
    return None


def _spent_usd_unlocked(vault: Any) -> float:
    price_in = vault.setting("budget", "cleanup_usd_per_mtok_in")
    price_out = vault.setting("budget", "cleanup_usd_per_mtok_out")
    priced = isinstance(price_in, (int, float)) and isinstance(price_out, (int, float))
    total = 0.0
    folder = UsageLog(vault).folder()
    for path in sorted(folder.glob("usage-*.jsonl")):
        for text in path.read_text(encoding="utf-8").splitlines():
            try:
                line = json.loads(text)
            except ValueError:
                continue
            if isinstance(line.get("usd"), (int, float)):
                total += line["usd"]
            elif line.get("role") == "cleanup" and priced:
                total += (line.get("in") or 0) * price_in / 1e6 + (line.get("out") or 0) * price_out / 1e6
    return total


def estimate_call_usd(
    vault: Any,
    *,
    role: str = "",
    model: str = "",
    input_chars: int = 0,
    max_tokens: int = 0,
    rate_card: dict[str, Any] | None = None,
) -> float:
    """Conservative upper-bound USD estimate for pre-flight budget reservation."""
    in_toks = max(1.0, float(max(0, int(input_chars))) / 3.0)
    out_toks = float(max(0, int(max_tokens)))
    if isinstance(rate_card, dict):
        pin = rate_card.get("usd_per_mtok_in")
        pout = rate_card.get("usd_per_mtok_out")
        if isinstance(pin, (int, float)) and isinstance(pout, (int, float)):
            return round((in_toks * float(pin) + out_toks * float(pout)) / 1e6, 8)
    if role == "cleanup" and vault is not None:
        pin = vault.setting("budget", "cleanup_usd_per_mtok_in")
        pout = vault.setting("budget", "cleanup_usd_per_mtok_out")
        if isinstance(pin, (int, float)) and isinstance(pout, (int, float)):
            return round((in_toks * float(pin) + out_toks * float(pout)) / 1e6, 8)
    return _UNPRICED_RESERVE_USD


def reserve_budget(
    vault: Any,
    *,
    estimate_usd: float,
    role: str,
    task: str,
    model: str = "",
    host: str = "",
    ceiling_usd: float | None = None,
) -> dict[str, Any]:
    """Atomically reserve ``estimate_usd`` against ``[budget] ceiling_usd`` under cross-process lock."""
    estimate = _finite_nonneg(estimate_usd, "estimate_usd")
    with _spend_lock(vault):
        ceiling = _ceiling_value(vault, ceiling_usd)
        spent = _spent_usd_unlocked(vault)
        open_reserved, unknown_liability = _reservation_totals_unlocked(vault)
        committed = spent + open_reserved + unknown_liability
        if ceiling is not None:
            if committed >= ceiling - _EPS or committed + estimate > ceiling + _EPS:
                raise BudgetCeilingError(
                    f"the library's budget ceiling (${ceiling:.4f}) would be exceeded "
                    f"(committed=${committed:.4f}, estimate=${estimate:.4f}); raise [budget] ceiling_usd to continue"
                )
        rid = secrets.token_hex(8)
        _append_reservation_unlocked(
            vault,
            {
                "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "type": "reserve",
                "id": rid,
                "amount": round(estimate, 8),
                "role": role,
                "task": task,
                "model": model,
                "host": host,
            },
        )
        return {
            "id": rid,
            "estimate_usd": round(estimate, 8),
            "committed_before_usd": round(committed, 8),
            "ceiling_usd": ceiling,
        }


def settle_budget(
    vault: Any,
    rid: str,
    *,
    actual_usd: float | None = None,
    outcome: str = "charged",
    request_id: str = "",
) -> bool:
    """Close a spend reservation once: ``charged`` clears liability (actual cost is in usage log);
    any non-``charged`` outcome (e.g. ``unknown``) retains reserved liability against retries."""
    if not rid:
        return False
    actual = _finite_nonneg(actual_usd, "actual_usd") if actual_usd is not None else None
    with _spend_lock(vault):
        reserved_amt = 0.0
        for row in _read_reservation_entries(vault):
            if row.get("id") != rid:
                continue
            kind = row.get("type")
            if kind == "reserve":
                reserved_amt = float(row.get("amount") or 0.0)
            elif kind in ("settle", "release"):
                return False
        liability = 0.0 if outcome == "charged" else reserved_amt
        entry: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "type": "settle",
            "id": rid,
            "outcome": outcome,
            "liability_usd": round(liability, 8),
        }
        if actual is not None:
            entry["actual_usd"] = round(actual, 8)
        if request_id and request_id != "unavailable":
            entry["request_id"] = request_id
        _append_reservation_unlocked(vault, entry)
        return True


def release_budget(vault: Any, rid: str, *, why: str = "") -> bool:
    """Release a reservation when the request certainly did not reach or charge the provider."""
    if not rid:
        return False
    with _spend_lock(vault):
        for row in _read_reservation_entries(vault):
            if row.get("id") == rid and row.get("type") in ("settle", "release"):
                return False
        entry: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "type": "release",
            "id": rid,
        }
        if why:
            entry["why"] = str(why)[:200]
        _append_reservation_unlocked(vault, entry)
        return True


def committed_usd(vault: Any) -> float:
    """Spent dollars plus open reservations and retained unknown-outcome liabilities."""
    with _spend_lock(vault):
        spent = _spent_usd_unlocked(vault)
        open_reserved, unknown_liability = _reservation_totals_unlocked(vault)
        return round(spent + open_reserved + unknown_liability, 8)


class UsageLog:
    def __init__(self, vault: Any):
        self.vault = vault
        self._lock = threading.Lock()
        self._read: dict[str, int] = {}          # usage file -> bytes already counted
        self._spent = 0.0

    def spent(self) -> float:
        """Dollars spent, as `spent_usd` counts them, reading only what was appended since the last
        call: cheap enough to check before every model call (M5), whoever wrote the line."""
        price_in = self.vault.setting("budget", "cleanup_usd_per_mtok_in")
        price_out = self.vault.setting("budget", "cleanup_usd_per_mtok_out")
        priced = isinstance(price_in, (int, float)) and isinstance(price_out, (int, float))
        with self._lock:
            for path in sorted(self.folder().glob("usage-*.jsonl")):
                key, size = str(path), path.stat().st_size
                start = self._read.get(key, 0)
                if size <= start:
                    continue
                with open(path, "rb") as handle:
                    handle.seek(start)
                    chunk = handle.read(size - start)
                complete = chunk.rfind(b"\n") + 1          # a half-written last line waits
                for text in chunk[:complete].decode("utf-8", "replace").splitlines():
                    try:
                        line = json.loads(text)
                    except ValueError:
                        continue
                    if isinstance(line.get("usd"), (int, float)):
                        self._spent += line["usd"]
                    elif line.get("role") == "cleanup" and priced:
                        self._spent += ((line.get("in") or 0) * price_in + (line.get("out") or 0) * price_out) / 1e6
                self._read[key] = start + complete
            return self._spent

    def over_ceiling(self) -> bool:
        """Whether the library's own ceiling (`[budget] ceiling_usd`) is reached."""
        ceiling = _ceiling_value(self.vault)
        if ceiling is None:
            return False
        try:
            return committed_usd(self.vault) >= ceiling - _EPS
        except OSError:
            return False

    def folder(self) -> Path:
        return self.vault.librarian / "runtime"

    def today_path(self) -> Path:
        return self.folder() / f"usage-{datetime.now(timezone.utc):%Y%m%d}.jsonl"

    @staticmethod
    def _tokens(usage: Any) -> tuple[int | None, int | None]:
        if not isinstance(usage, dict):
            return None, None            # "unavailable": unknown, never counted as zero
        pick = lambda *names: next((usage[n] for n in names if isinstance(usage.get(n), int)), None)
        return pick("prompt_tokens", "input_tokens"), pick("completion_tokens", "output_tokens")

    def record(self, row: dict[str, Any]) -> None:
        try:
            plan = row.get("plan") or {}
            result = row.get("result") or {}
            scope = plan.get("scope") or {}
            telemetry = result.get("telemetry") or {}
            usage = telemetry.get("usage")
            tokens_in, tokens_out = self._tokens(usage)
            line = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "role": scope.get("role", ""), "task": scope.get("task_kind", ""),
                    "host": (plan.get("route") or {}).get("host_id", ""),
                    "model": result.get("observed_model") or result.get("requested_model")
                    or (plan.get("route") or {}).get("requested_model", ""),
                    "outcome": result.get("outcome", ""), "ms": result.get("elapsed_ms"),
                    "in": tokens_in, "out": tokens_out}
            req_id = str(telemetry.get("request_id") or "").strip()
            if req_id and req_id != "unavailable":
                line["request_id"] = req_id
            if scope.get("task_id") and str(scope["task_id"]).startswith("work_"):
                line["work_ticket_id"] = scope["task_id"]
            if scope.get("phase"):
                line["attempt_id"] = scope["phase"]
            if result.get("effective_request"):
                line["effective_request"] = result["effective_request"]
            if isinstance(usage, dict):
                for key in ("cached_tokens", "service_tier"):
                    if key in usage:
                        line[key] = usage[key]
            think = usage.get("reasoning_tokens") if isinstance(usage, dict) else None
            if isinstance(think, int) and not isinstance(think, bool):
                line["think"] = think          # inside "out", not on top of it
            else:
                guess = usage.get("reasoning_tokens_estimated") if isinstance(usage, dict) else None
                if isinstance(guess, int) and not isinstance(guess, bool):
                    line["think_est"] = guess  # chars / 4 of returned reasoning; not a count
            cost = usage.get("estimated_cost_usd") if isinstance(usage, dict) else None
            if isinstance(cost, (int, float)) and not isinstance(cost, bool):
                line["usd"] = round(float(cost), 6)
            text = json.dumps(line, separators=(",", ":"))
            with _spend_lock(self.vault):
                with self._lock:
                    self.folder().mkdir(parents=True, exist_ok=True)
                    with open(self.today_path(), "a", encoding="utf-8") as handle:
                        handle.write(text + "\n")
                        handle.flush()
        except Exception:                # noqa: BLE001 - diagnostics never break a model call
            pass

    def summary(self) -> dict[str, dict[str, int]]:
        """Calls and tokens per `role|model` across every day's file."""
        totals: dict[str, dict[str, int]] = {}
        for path in sorted(self.folder().glob("usage-*.jsonl")):
            for text in path.read_text(encoding="utf-8").splitlines():
                try:
                    line = json.loads(text)
                except ValueError:
                    continue
                entry = totals.setdefault(f"{line.get('role', '')}|{line.get('model', '')}",
                                          {"calls": 0, "in": 0, "out": 0, "unknown": 0})
                entry["calls"] += 1
                if line.get("in") is None:
                    entry["unknown"] += 1
                else:
                    entry["in"] += line["in"]; entry["out"] += line.get("out") or 0
        return totals


# -- calls that do not go through the InvocationRuntime (OCR pages, PDF cleanup) --------------


def record_call(vault: Any, *, role: str, task: str, model: str = "", host: str = "",
                tokens_in: int | None = None, tokens_out: int | None = None,
                usd: float | None = None, outcome: str = "ok", request_id: str = "") -> None:
    """One paid call made outside the runtime: its tokens and, when the provider reported it,
    its dollar cost. Same file and line shape as `UsageLog.record`, plus `usd`."""
    try:
        line = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "role": role,
                "task": task, "host": host, "model": model, "outcome": outcome, "ms": None,
                "in": tokens_in, "out": tokens_out}
        if usd is not None:
            line["usd"] = round(float(usd), 6)
        req_id = str(request_id or "").strip()
        if req_id and req_id != "unavailable":
            line["request_id"] = req_id
        log = UsageLog(vault)
        with _spend_lock(vault):
            log.folder().mkdir(parents=True, exist_ok=True)
            with open(log.today_path(), "a", encoding="utf-8") as handle:
                handle.write(json.dumps(line, separators=(",", ":")) + chr(10))
                handle.flush()
    except Exception:                    # noqa: BLE001 - diagnostics never break a model call
        pass


def spent_usd(vault: Any) -> float:
    """Dollars known to be spent: reported costs, plus unpriced cleanup tokens at the library's
    own `[budget] cleanup_usd_per_mtok_in/out`. Tokens with no price are never guessed."""
    with _spend_lock(vault):
        return _spent_usd_unlocked(vault)


def budget_details(vault: Any) -> dict[str, Any]:
    """Full atomic spend breakdown including in-flight reservations and unknown liabilities."""
    with _spend_lock(vault):
        ceiling = _ceiling_value(vault)
        spent = _spent_usd_unlocked(vault)
        open_reserved, unknown_liability = _reservation_totals_unlocked(vault)
        committed = round(spent + open_reserved + unknown_liability, 8)
        remaining = max(0.0, round(ceiling - committed, 6)) if ceiling is not None else None
        over = ceiling is not None and committed >= ceiling - _EPS
        return {
            "ceiling_usd": ceiling,
            "spent_usd": spent,
            "reserved_usd": open_reserved,
            "unknown_liability_usd": unknown_liability,
            "committed_usd": committed,
            "remaining_usd": remaining,
            "over": over,
            "unpriced_calls": unpriced_calls(vault),
        }


def budget(vault: Any) -> dict[str, Any]:
    """The library's spend against its optional ceiling (`[budget] ceiling_usd`)."""
    details = budget_details(vault)
    return {
        "ceiling_usd": details["ceiling_usd"],
        "spent_usd": details["spent_usd"],
        "over": details["over"],
        "unpriced_calls": details["unpriced_calls"],
    }


def unpriced_calls(vault: Any) -> int:
    """Successful calls the ceiling cannot price: tokens but no reported cost (and, for cleanup,
    no configured price). Shown beside the spend, so a cap that cannot see a route is visible."""
    priced_cleanup = all(isinstance(vault.setting("budget", key), (int, float))
                         for key in ("cleanup_usd_per_mtok_in", "cleanup_usd_per_mtok_out"))
    count = 0
    for path in sorted(UsageLog(vault).folder().glob("usage-*.jsonl")):
        for text in path.read_text(encoding="utf-8").splitlines():
            try:
                line = json.loads(text)
            except ValueError:
                continue
            if isinstance(line.get("usd"), (int, float)) or (line.get("role") == "cleanup" and priced_cleanup):
                continue
            if line.get("in"):
                count += 1
    return count
