"""A durable, compact record of every model call's usage and spend reservations.

The Core's InvocationRuntime emits a bounded trace row per call: role, task, models,
outcome, elapsed time and normalised token usage. It never carries prompts, source text
or hidden reasoning. This writes the useful part of each row to
``.librarian/runtime/usage-YYYYMMDD.jsonl`` and tracks atomic cross-process pre-flight
reservations in ``.librarian/runtime/budget-reservations.jsonl``.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import math
import os
import secrets
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_WRITE = threading.Lock()
_CACHE_LOCK = threading.Lock()
_LOCK_TIMEOUT = 10.0
_EPS = 1e-12

# Per-vault incremental byte-offset cache for ``usage-*.jsonl`` so callers holding
# ``_spend_lock`` do not re-parse full historical ledgers twice per check.
# Maps resolved runtime folder str -> {"cleanup_prices": tuple|None, "files": {path_str: (offset, spent, unpriced)}}
_USAGE_SCAN_CACHE: dict[str, dict[str, Any]] = {}


class BudgetCeilingError(ValueError):
    """Raised when a pre-flight spend reservation would reach or exceed ``[budget] ceiling_usd``."""


class UnpricedModelError(ValueError):
    """Raised when a paid call has no usable input and output price card."""


def vault_spend_key(vault: Any) -> str:
    """Stable per-vault identifier used to tag entries in shared media/TTS ledgers."""
    root = getattr(vault, "root", vault)
    return hashlib.sha256(str(Path(root).resolve()).casefold().encode("utf-8")).hexdigest()[:16]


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


def _cleanup_prices(vault: Any) -> tuple[float, float] | None:
    pin = vault.setting("budget", "cleanup_usd_per_mtok_in")
    pout = vault.setting("budget", "cleanup_usd_per_mtok_out")
    if (
        isinstance(pin, (int, float))
        and not isinstance(pin, bool)
        and isinstance(pout, (int, float))
        and not isinstance(pout, bool)
        and math.isfinite(float(pin))
        and math.isfinite(float(pout))
        and float(pin) >= 0.0
        and float(pout) >= 0.0
    ):
        return float(pin), float(pout)
    return None


def _scan_usage_totals_unlocked(vault: Any) -> tuple[float, int]:
    """Incrementally scan ``usage-*.jsonl`` for ``(spent_usd, unpriced_calls)``."""
    folder = UsageLog(vault).folder()
    if not folder.is_dir():
        return 0.0, 0
    cleanup = _cleanup_prices(vault)
    cache_key = str(folder.resolve())
    paths = sorted(folder.glob("usage-*.jsonl"))

    with _CACHE_LOCK:
        entry = _USAGE_SCAN_CACHE.get(cache_key)
        if entry is None or entry.get("cleanup") != cleanup:
            entry = {"cleanup": cleanup, "files": {}}
            _USAGE_SCAN_CACHE[cache_key] = entry
        files_cache: dict[str, list[Any]] = entry["files"]

        present = {str(p.resolve()) for p in paths}
        for stale_key in [k for k in files_cache if k not in present]:
            del files_cache[stale_key]

        total_spent = 0.0
        total_unpriced = 0
        for path in paths:
            pkey = str(path.resolve())
            try:
                size = path.stat().st_size
            except OSError:
                continue
            state = files_cache.get(pkey)
            if state is None or size < int(state[0]):
                state = [0, 0.0, 0]
                files_cache[pkey] = state
            offset = int(state[0])
            if size > offset:
                try:
                    with open(path, "rb") as handle:
                        handle.seek(offset)
                        chunk = handle.read(size - offset)
                except OSError:
                    chunk = b""
                complete = chunk.rfind(b"\n") + 1
                # If file ends without trailing newline and wasn't modified concurrently, still inspect tail
                # only when caller just wrote an atomic line (complete covers newline-terminated lines).
                if complete > 0:
                    fspent = float(state[1])
                    funpriced = int(state[2])
                    for text in chunk[:complete].decode("utf-8", "replace").splitlines():
                        if not text.strip():
                            continue
                        try:
                            line = json.loads(text)
                        except ValueError:
                            continue
                        if not isinstance(line, dict):
                            continue
                        usd = line.get("usd")
                        if isinstance(usd, (int, float)) and not isinstance(usd, bool):
                            fspent += float(usd)
                        elif line.get("role") == "cleanup" and cleanup is not None:
                            fspent += (
                                (line.get("in") or 0) * cleanup[0]
                                + (line.get("out") or 0) * cleanup[1]
                            ) / 1e6
                        elif line.get("in"):
                            funpriced += 1
                    state[0] = offset + complete
                    state[1] = fspent
                    state[2] = funpriced
            total_spent += float(state[1])
            total_unpriced += int(state[2])
        return total_spent, total_unpriced


def _spent_usd_unlocked(vault: Any) -> float:
    spent, _ = _scan_usage_totals_unlocked(vault)
    return spent


def _catalog_rate_card(model: str) -> tuple[float, float] | None:
    """Resolve ``(usd_per_mtok_in, usd_per_mtok_out)`` from live model metadata."""
    clean = str(model or "").strip()
    if not clean:
        return None
    if ":" in clean and clean.split(":", 1)[0].lower() in ("deepinfra", "openai", "anthropic"):
        clean = clean.split(":", 1)[1].strip()

    from . import deepinfra_api

    live = deepinfra_api.cached_model_pricing(clean)
    if live is not None:
        return _extract_rate_pair(live)
    return None


def _extract_rate_pair(rate_card: dict[str, Any] | None) -> tuple[float, float] | None:
    if not isinstance(rate_card, dict):
        return None
    pin = rate_card.get(
        "usd_per_mtok_in",
        rate_card.get("input_per_1m", rate_card.get("price_input_per_1m")),
    )
    pout = rate_card.get(
        "usd_per_mtok_out",
        rate_card.get("output_per_1m", rate_card.get("price_output_per_1m")),
    )
    if (
        isinstance(pin, (int, float))
        and not isinstance(pin, bool)
        and isinstance(pout, (int, float))
        and not isinstance(pout, bool)
        and math.isfinite(float(pin))
        and math.isfinite(float(pout))
        and float(pin) >= 0.0
        and float(pout) >= 0.0
    ):
        return float(pin), float(pout)
    return None


def estimate_call_usd(
    vault: Any,
    *,
    role: str = "",
    model: str = "",
    input_chars: int = 0,
    tool_chars: int = 0,
    max_tokens: int = 0,
    rate_card: dict[str, Any] | None = None,
    provider: str = "",
    attempts: int = 1,
) -> float:
    """Reserve input/output volume at a known price; refuse unpriced paid calls."""
    in_chars = _finite_nonneg(input_chars, "input_chars")
    tool_size = _finite_nonneg(tool_chars, "tool_chars")
    output_tokens = _finite_nonneg(max_tokens, "max_tokens")
    attempts_value = _finite_nonneg(attempts, "attempts")
    call_attempts = int(attempts_value)
    if call_attempts < 1 or attempts_value != call_attempts:
        raise ValueError("attempts must be at least one")

    provider_name = str(provider or "").casefold().replace("_", "-")
    is_deepinfra = provider_name in {"deepinfra", "preset-deepinfra"}
    pair = _extract_rate_pair(rate_card)
    if pair is None:
        pair = _catalog_rate_card(model)
    if pair is None and role == "cleanup" and vault is not None and not is_deepinfra:
        pair = _cleanup_prices(vault)

    if pair is None:
        route = f" on {provider}" if provider else ""
        raise UnpricedModelError(
            f"cannot reserve a paid call for {model or 'unknown model'}{route}: "
            "a complete current input/output price is unavailable"
        )

    # One token per three characters errs high for text. Tool definitions receive
    # an additional 25% allowance because JSON schemas can tokenize densely.
    from .token_estimate import CHARS_PER_TOKEN, text_tokens, with_tool_headroom
    input_tokens = text_tokens(in_chars)
    tool_tokens = with_tool_headroom(math.ceil(tool_size / CHARS_PER_TOKEN))
    total_input_tokens = input_tokens + tool_tokens
    unrounded = (
        total_input_tokens * pair[0] + output_tokens * pair[1]
    ) * call_attempts / 1_000_000.0
    # Round up to a ledger precision of $0.00000001; never round a reservation down.
    return math.ceil(unrounded * 100_000_000) / 100_000_000


def _external_ledgers_unlocked(vault: Any, *, strict: bool = True) -> dict[str, Any]:
    """Read per-vault committed spend from shared ``media-spend.jsonl`` and ``tts-spend.jsonl``.

    ``strict`` (paid-call gates) raises when a ledger cannot be read. Status readers pass
    ``strict=False`` and get the readable totals plus ``unreadable``: a status page reports a
    broken ledger instead of failing with it, and still shows the ceiling as reached."""
    # N2 (2026-12-09): a ledger that does not exist yet is $0 (`_entries` returns []), but one
    # that cannot be read or parsed fails closed - it was counted as $0, so a corrupt or locked
    # ledger let paid calls through the library ceiling.
    # N3: rows with no vault tag count here as they do against every vault's media/TTS cap
    # (`committed(..., vault=)`), instead of against no library's ceiling.
    from . import media_router, tts

    totals: dict[str, Any] = {"unreadable": [], "untagged_usd": 0.0}
    for label, ledger in (("media", media_router), ("tts", tts)):
        try:
            with ledger._ledger():
                entries = ledger._entries()
                totals[label] = round(ledger.committed(entries, vault=vault), 8)
                # Shown, not subtracted: rows from before ledgers carried a library tag.
                totals["untagged_usd"] = round(totals["untagged_usd"] + ledger.committed(
                    [e for e in entries if not e.get("vault")]), 8)
        except Exception as exc:                                   # noqa: BLE001
            if strict:
                raise BudgetCeilingError(
                    f"the {label} spend ledger could not be read ({type(exc).__name__}: "
                    f"{str(exc)[:160]}); paid calls stop until it is repaired") from exc
            totals[label] = 0.0
            totals["unreadable"].append(f"{label}: {type(exc).__name__}: {str(exc)[:120]}")
    return totals


def _committed_total_unlocked(vault: Any) -> float:
    spent = _spent_usd_unlocked(vault)
    open_reserved, unknown_liability = _reservation_totals_unlocked(vault)
    external = _external_ledgers_unlocked(vault)
    return round(spent + open_reserved + unknown_liability + external["media"] + external["tts"], 8)


@contextlib.contextmanager
def external_budget_guard(vault: Any, estimate_usd: float, *, kind: str = "media"):
    """Enforce ``[budget] ceiling_usd`` around shared media/TTS ledger reservations without ABBA lock inversion."""
    if vault is None:
        yield
        return
    estimate = _finite_nonneg(estimate_usd, "estimate_usd")
    with _spend_lock(vault):
        ceiling = _ceiling_value(vault)
        if ceiling is not None:
            committed = _committed_total_unlocked(vault)
            if committed >= ceiling - _EPS or committed + estimate > ceiling + _EPS:
                raise BudgetCeilingError(
                    f"the library's budget ceiling (${ceiling:.4f}) would be exceeded "
                    f"by {kind} (committed=${committed:.4f}, estimate=${estimate:.4f}); "
                    "raise [budget] ceiling_usd to continue"
                )
        yield


def reserve_budget(
    vault: Any,
    *,
    estimate_usd: float,
    role: str,
    task: str,
    model: str = "",
    host: str = "",
    ceiling_usd: float | None = None,
    ref: str = "",
) -> dict[str, Any]:
    """Atomically reserve ``estimate_usd`` against ``[budget] ceiling_usd`` under cross-process lock.

    ``ref`` names the caller's own record of the call (``work:<ticket>:<attempt>``), so a person's
    reconciliation of an interrupted call can close this reservation (Gate 2 r3, F-R3-18)."""
    estimate = _finite_nonneg(estimate_usd, "estimate_usd")
    with _spend_lock(vault):
        ceiling = _ceiling_value(vault, ceiling_usd)
        spent = _spent_usd_unlocked(vault)
        open_reserved, unknown_liability = _reservation_totals_unlocked(vault)
        external = _external_ledgers_unlocked(vault)
        committed = spent + open_reserved + unknown_liability + external["media"] + external["tts"]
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
                **({"ref": str(ref)[:200]} if ref else {}),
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
    liability_usd: float | None = None,
) -> bool:
    """Close a spend reservation once. ``charged`` with ``actual_usd`` clears liability (that cost
    is in the usage log, recorded by the caller with the same value). ``charged`` with no actual
    cost keeps the reserved estimate as liability: the provider charged an amount the usage log
    does not hold, so releasing it as $0 would let spend slip past the ceiling (N1, 2026-12-09).
    Any other outcome (e.g. ``unknown``) also retains the reserved liability."""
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
        liability = 0.0 if outcome == "charged" and actual is not None else reserved_amt
        if liability_usd is not None:
            # A person confirmed a cost the usage log does not hold: it stays committed.
            liability = _finite_nonneg(liability_usd, "liability_usd")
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


def open_reservation_for(vault: Any, ref: str) -> str:
    """The id of the still-open reservation tagged ``ref`` (case ignored), or ``""``."""
    if not ref:
        return ""
    want = str(ref).casefold()
    with _spend_lock(vault):
        found, closed = "", set()
        for row in _read_reservation_entries(vault):
            if row.get("type") in ("settle", "release"):
                closed.add(row.get("id"))
            elif row.get("type") == "reserve" and str(row.get("ref") or "").casefold() == want:
                found = str(row.get("id") or "")
        return "" if found in closed else found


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
    """Spent dollars plus open reservations and retained unknown-outcome liabilities across all ledgers."""
    with _spend_lock(vault):
        spent = _spent_usd_unlocked(vault)
        open_reserved, unknown_liability = _reservation_totals_unlocked(vault)
        external = _external_ledgers_unlocked(vault)
        return round(spent + open_reserved + unknown_liability + external["media"] + external["tts"], 8)


# A provider failure of these kinds happens before the request is accepted: nothing was sent
# that could be charged (the runtime releases the reservation for the same set).
_NOT_SENT_FAILURES = frozenset({"credentials", "route_configuration", "local_environment",
                                "provider_rejected", "provider_rate_limited"})


def _runtime_receipt(row: dict[str, Any], line: dict[str, Any]) -> dict[str, Any]:
    """The receipt for an InvocationRuntime row (the chat loop, work tickets, agents)."""
    plan = row.get("plan") or {}
    result = row.get("result") or {}
    route = plan.get("route") or {}
    outcome = str(result.get("outcome") or "")
    category = str((result.get("failure") or {}).get("category") or "")
    if outcome in ("completed", "tool_calls"):
        delivery = "delivered"
    elif category in _NOT_SENT_FAILURES:
        delivery = "not_sent"
    else:
        delivery = "unknown"
    reservation = row.get("reservation") or {}
    tokens = sum(v for v in (line.get("in"), line.get("out")) if isinstance(v, int))
    failure = result.get("failure") if isinstance(result.get("failure"), dict) else {}
    error = ({"category": category, "retryable": failure.get("retryable"),
              "detail": failure.get("message", "")} if category else None)
    if outcome == "cancelled" and not error:
        error = {"category": "cancelled", "retryable": False}
    task = str((plan.get("scope") or {}).get("task_kind") or "")
    review = ("returned" if delivery == "delivered" else "no_verdict") if task == "review" else ""
    return invocation_receipt(
        owner="work_service" if line.get("work_ticket_id") else "invocation_runtime",
        outcome=outcome, delivery=delivery, session=line.get("session", ""),
        attempt=line.get("attempt_id", ""),
        route_fingerprint=route.get("endpoint_fingerprint", ""),
        reservation_id=reservation.get("id", ""), cost_unit="tokens",
        cost_quantity=tokens if line.get("in") is not None else None,
        estimated_usd=reservation.get("estimate_usd"), actual_usd=line.get("usd"),
        request_id=line.get("request_id", ""), parent=line.get("work_ticket_id", ""),
        cancelled=outcome == "cancelled", error=error, review_outcome=review)


MAX_OFFER_NAMES = 80


def _bounded_offer(trace: Any, result: dict[str, Any]) -> dict[str, Any]:
    """The capability-offer trace kept with a usage row (architecture-map contract 2, V3
    closeout A2.4): which tools were offered and why others were not, and which the model then
    called - so "why could the model not reach X" is answerable after the fact. Bounded: names
    and counts only, never arguments or results."""
    if not isinstance(trace, dict) or not trace:
        return {}
    offered = [str(n) for n in (trace.get("offered") or [])][:MAX_OFFER_NAMES]
    out: dict[str, Any] = {
        "bundle_id": str(trace.get("bundle_id") or ""),
        "offered": offered,
        "offered_count": int(trace.get("offered_count") or len(offered)),
        "omitted_count": int(trace.get("omitted_count") or 0),
        "omitted_by_reason": {str(k): int(v) for k, v in
                              dict(trace.get("omitted_by_reason") or {}).items()},
    }
    for key in ("fallback", "external_omitted"):
        if trace.get(key):
            out[key] = trace[key]
    if trace.get("external_offered"):
        out["external_offered"] = [str(n) for n in trace["external_offered"]][:16]
    called = [str(c.get("name") or "") for c in (result.get("tool_calls") or [])
              if isinstance(c, dict)]
    if called:
        out["called"] = called[:32]
        offered_set = set(offered)
        if len(offered) == out["offered_count"]:
            outside = [name for name in called if name not in offered_set]
            if outside:
                out["called_not_offered"] = outside
    return out


CALL_STATES = frozenset({"ok", "error", "refused"})


def record_call_results(vault: Any, session: str, calls: list[dict[str, Any]]) -> None:
    """The callable/result states of the tool calls one offered reply made (contract 2).

    Written after the loop ran the calls, to ``offer-results-*.jsonl`` beside the usage log
    (never a ``usage-*`` file, so no spend or call count reads it). ``callable`` is whether the
    Core admitted the call; ``result`` is ``ok``, ``error`` or ``refused`` with the rule code.
    Bounded: tool names and codes only, never arguments or results."""
    wanted = str(session or "").strip()
    rows = []
    for call in calls[:32]:
        state = str(call.get("result") or "")
        if state not in CALL_STATES:
            continue
        row = {"tool": str(call.get("tool") or "")[:120], "callable": state != "refused",
               "result": state}
        if call.get("refused"):
            row["refused"] = str(call["refused"])[:80]
        rows.append(row)
    if not wanted or not rows:
        return
    try:
        folder = UsageLog(vault).folder()
        folder.mkdir(parents=True, exist_ok=True)
        now = datetime.now(timezone.utc)
        line = {"ts": now.isoformat(timespec="seconds"), "session": wanted[:160], "calls": rows}
        with open(folder / f"offer-results-{now.strftime('%Y%m%d')}.jsonl", "a",
                  encoding="utf-8") as handle:
            handle.write(json.dumps(line, separators=(",", ":")) + chr(10))
    except Exception:                    # noqa: BLE001 - diagnostics never break a turn
        pass


def _call_results(folder: Path, wanted: str, oldest: str) -> list[list[dict[str, Any]]]:
    batches: list[list[dict[str, Any]]] = []
    for path in sorted(folder.glob("offer-results-*.jsonl")):
        if path.stem.removeprefix("offer-results-") < oldest:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for raw in text.splitlines():
            try:
                line = json.loads(raw)
            except ValueError:
                continue
            if isinstance(line, dict) and line.get("session") == wanted:
                batches.append([c for c in line.get("calls") or [] if isinstance(c, dict)])
    return batches


def _attach_results(rows: list[dict[str, Any]], batches: list[list[dict[str, Any]]]) -> None:
    """Pair each offered reply's called tools with the recorded call states, in order. A reply
    whose run stopped early (cancel, stall) gets the states it has; a state whose tool name
    does not match the next called name is left out rather than guessed."""
    queue = [call for batch in batches for call in batch]
    for row in rows:
        results = []
        for name in row["offer"].get("called") or []:
            if not queue or queue[0].get("tool") != name:
                break
            results.append(queue.pop(0))
        if results:
            row["offer"] = {**row["offer"], "results": results}


def offer_history(vault: Any, session: str, *, limit: int = 20, days: int = 31) -> dict[str, Any]:
    """The most recent capability offers made to one chat thread, newest last (contract 2)."""
    wanted = str(session or "").strip()
    out: dict[str, Any] = {"session": wanted, "offers": [], "window_days": days}
    folder = UsageLog(vault).folder()
    if not wanted or not folder.is_dir():
        return out
    oldest = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y%m%d")
    rows: list[dict[str, Any]] = []
    for path in sorted(folder.glob("usage-*.jsonl")):
        if path.stem.removeprefix("usage-") < oldest:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for raw in text.splitlines():
            try:
                line = json.loads(raw)
            except ValueError:
                continue
            if isinstance(line, dict) and line.get("session") == wanted and line.get("offer"):
                rows.append({"ts": line.get("ts"), "role": line.get("role"),
                             "model": line.get("model"), "outcome": line.get("outcome"),
                             "offer": line["offer"]})
    _attach_results(rows, _call_results(folder, wanted, oldest))
    out["offers"] = rows[-max(1, min(int(limit), 200)):]
    return out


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
        except BudgetCeilingError:
            return True                       # an unreadable spend ledger stops paid calls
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
            if scope.get("session_id"):
                line["session"] = str(scope["session_id"])[:160]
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
            line["receipt"] = _runtime_receipt(row, line)
            offer = _bounded_offer(row.get("capability_offer_trace"), result)
            if offer:
                line["offer"] = offer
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


RECEIPT_OWNERS = frozenset({"invocation_runtime", "work_service", "direct",
                            "media_router", "review_router", "tts"})
DELIVERY = frozenset({"delivered", "not_sent", "unknown"})
REVIEW_OUTCOMES = frozenset({"returned", "no_verdict"})


def _usd_or_none(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return round(float(value), 8)


def invocation_receipt(*, owner: str, outcome: str, delivery: str, session: str = "",
                       attempt: str = "", route_fingerprint: str = "", reservation_id: str = "",
                       cost_unit: str = "", cost_quantity: float | None = None,
                       estimated_usd: float | None = None, actual_usd: float | None = None,
                       request_id: str = "", receipt_id: str = "", parent: str = "",
                       cancelled: bool = False, error: dict[str, Any] | None = None,
                       review_outcome: str = "") -> dict[str, Any]:
    """One paid call's receipt, the same shape in every ledger (architecture-map contract 3).

    Each dispatch owner writes it into its own ledger row (usage log, media, TTS); nothing is
    written twice, so `budget_details` and `session_totals` can read all three ledgers and
    count each call once. ``delivery``: ``delivered`` (a reply came back), ``not_sent`` (the
    request certainly never left), ``unknown`` (it may have been charged).

    ``parent`` names the task the call served (a work ticket). ``error`` is the bounded error
    envelope of a failed call: ``category``, ``retryable`` and a safe ``detail``, never a
    provider body or a key. ``review_outcome`` says whether a review call returned a reply
    (``returned``) or none (``no_verdict``); claim verdicts stay with the offering receipt."""
    if owner not in RECEIPT_OWNERS:
        raise ValueError(f"unknown receipt owner {owner!r}")
    if delivery not in DELIVERY:
        raise ValueError(f"unknown delivery {delivery!r}")
    receipt: dict[str, Any] = {"receipt_id": str(receipt_id or secrets.token_hex(8))[:40],
                               "owner": owner, "outcome": str(outcome or "")[:40],
                               "delivery": delivery}
    for key, value, limit in (("session", session, 160), ("attempt", attempt, 120),
                              ("route_fingerprint", route_fingerprint, 160),
                              ("reservation_id", reservation_id, 40),
                              ("cost_unit", cost_unit, 40), ("request_id", request_id, 160)):
        text = str(value or "").strip()
        if text and text != "unavailable":
            receipt[key] = text[:limit]
    quantity = _usd_or_none(cost_quantity)
    if quantity is not None:
        receipt["cost_quantity"] = quantity
    for key, value in (("estimated_usd", estimated_usd), ("actual_usd", actual_usd)):
        amount = _usd_or_none(value)
        if amount is not None:
            receipt[key] = amount
    if str(parent or "").strip():
        receipt["parent"] = str(parent).strip()[:120]
    if cancelled:
        receipt["cancelled"] = True
    if isinstance(error, dict) and (error.get("category") or error.get("detail")):
        envelope: dict[str, Any] = {"category": str(error.get("category") or "unknown")[:60]}
        if isinstance(error.get("retryable"), bool):
            envelope["retryable"] = error["retryable"]
        detail = " ".join(str(error.get("detail") or "").split())
        if detail:
            envelope["detail"] = detail[:200]
        receipt["error"] = envelope
    if review_outcome:
        if review_outcome not in REVIEW_OUTCOMES:
            raise ValueError(f"unknown review outcome {review_outcome!r}")
        receipt["review_outcome"] = review_outcome
    return receipt


def record_call(vault: Any, *, role: str, task: str, model: str = "", host: str = "",
                tokens_in: int | None = None, tokens_out: int | None = None,
                usd: float | None = None, outcome: str = "ok", request_id: str = "",
                session: str = "", reservation: dict[str, Any] | None = None,
                cost_unit: str = "", cost_quantity: float | None = None) -> None:
    """One paid call made outside InvocationRuntime: tokens and dollar cost, with its receipt."""
    try:
        line = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "role": role,
                "task": task, "host": host, "model": model, "outcome": outcome, "ms": None,
                "in": tokens_in, "out": tokens_out}
        if usd is not None:
            line["usd"] = round(float(usd), 6)
        req_id = str(request_id or "").strip()
        if req_id and req_id != "unavailable":
            line["request_id"] = req_id
        if session:
            line["session"] = str(session)[:160]
        line["receipt"] = invocation_receipt(
            owner="direct", outcome=outcome, delivery="delivered" if outcome == "ok" else "unknown",
            session=session, reservation_id=(reservation or {}).get("id", ""),
            cost_unit=cost_unit, cost_quantity=cost_quantity,
            estimated_usd=(reservation or {}).get("estimate_usd"), actual_usd=usd,
            request_id=req_id)
        log = UsageLog(vault)
        with _spend_lock(vault):
            log.folder().mkdir(parents=True, exist_ok=True)
            with open(log.today_path(), "a", encoding="utf-8") as handle:
                handle.write(json.dumps(line, separators=(",", ":")) + chr(10))
                handle.flush()
    except Exception:                    # noqa: BLE001 - diagnostics never break a model call
        pass


def spent_usd(vault: Any) -> float:
    """Dollars known to be spent: reported costs plus priced cleanup tokens (and per-vault media/TTS)."""
    with _spend_lock(vault):
        usage_spent = _spent_usd_unlocked(vault)
        external = _external_ledgers_unlocked(vault, strict=False)
        return round(usage_spent + external["media"] + external["tts"], 8)


def session_totals(vault: Any, session: str, *, days: int = 31) -> dict[str, Any]:
    """Calls and priced spend attributed to one chat session (R7, 2026-12-09), from the usage
    rows of the last ``days`` days. Rows written before sessions were recorded are not counted;
    the library-wide totals stay in ``budget_details``."""
    wanted = str(session or "").strip()
    out: dict[str, Any] = {"session": wanted, "calls": 0, "spent_usd": 0.0, "unpriced_calls": 0,
                           "window_days": days}
    if not wanted:
        return out
    folder = UsageLog(vault).folder()
    if not folder.is_dir():
        return out
    oldest = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y%m%d")
    for path in sorted(folder.glob("usage-*.jsonl")):
        if path.stem.removeprefix("usage-") < oldest:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for raw in text.splitlines():
            try:
                line = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(line, dict) or line.get("session") != wanted:
                continue
            out["calls"] += 1
            usd = line.get("usd")
            if isinstance(usd, (int, float)) and not isinstance(usd, bool):
                out["spent_usd"] += float(usd)
            elif line.get("in"):
                out["unpriced_calls"] += 1
    usage_spent = round(out["spent_usd"], 8)
    # Contract 3 (V3 closeout A2.3): the shared media and TTS ledgers carry the session on
    # rows whose caller knew it; each settled call is counted once, from its own ledger.
    by_ledger = {"usage_log": usage_spent}
    oldest_iso = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    from . import media_router, tts
    for label, ledger in (("media", media_router), ("tts", tts)):
        total = 0.0
        try:
            with ledger._ledger():
                entries = ledger._entries()
        except Exception as exc:                               # noqa: BLE001 - a status read
            out.setdefault("ledger_unreadable", []).append(f"{label}: {type(exc).__name__}")
            entries = []
        for entry in entries:
            if entry.get("session") != wanted or entry.get("type") != "settle":
                continue
            if str(entry.get("t") or "") < oldest_iso:
                continue
            amount = _usd_or_none(entry.get("cost_usd"))
            out["calls"] += 1
            total += amount or 0.0
        by_ledger[label] = round(total, 8)
    out["spent_usd"] = round(sum(by_ledger.values()), 8)
    out["by_ledger"] = by_ledger
    return out


def budget_details(vault: Any) -> dict[str, Any]:
    """Full atomic spend breakdown including in-flight reservations, unknown liabilities, and all ledgers."""
    with _spend_lock(vault):
        ceiling = _ceiling_value(vault)
        usage_spent, unpriced = _scan_usage_totals_unlocked(vault)
        open_reserved, unknown_liability = _reservation_totals_unlocked(vault)
        external = _external_ledgers_unlocked(vault, strict=False)
        usage_committed = round(usage_spent + open_reserved + unknown_liability, 8)
        spent_total = round(usage_spent + external["media"] + external["tts"], 8)
        committed = round(usage_committed + external["media"] + external["tts"], 8)
        remaining = max(0.0, round(ceiling - committed, 6)) if ceiling is not None else None
        over = ceiling is not None and committed >= ceiling - _EPS
        if external["unreadable"] and ceiling is not None:
            over, remaining = True, 0.0        # paid calls are stopped until the ledger is repaired
        return {
            "ledger_unreadable": external["unreadable"],
            # Media/TTS spend recorded before rows carried a library tag; it counts against
            # every library's ceiling (N3). Reported so a person can see where it comes from.
            "shared_untagged_usd": external["untagged_usd"],
            "ceiling_usd": ceiling,
            "spent_usd": spent_total,
            "reserved_usd": open_reserved,
            "unknown_liability_usd": unknown_liability,
            "committed_usd": committed,
            "remaining_usd": remaining,
            "over": over,
            "unpriced_calls": unpriced,
            "by_ledger": {
                "usage_log": usage_committed,
                "media": external["media"],
                "tts": external["tts"],
            },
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
    """Successful calls the ceiling cannot price: tokens but no reported cost."""
    with _spend_lock(vault):
        _, unpriced = _scan_usage_totals_unlocked(vault)
        return unpriced
