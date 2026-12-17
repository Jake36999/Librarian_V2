"""Cross-process atomic spend reservation and ceiling enforcement tests (FND-26)."""
from __future__ import annotations

import concurrent.futures
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from resource_librarian import pdf_markdown, providers, tools, usage_log  # noqa: F401
from resource_librarian.model_invocation import InvocationPayload, InvocationRuntime, InvocationScope, TaskContract
from resource_librarian.providers import ProviderError, Reply
from resource_librarian.registry import REGISTRY, Context
from resource_librarian.vault import Vault

from conftest import pdf_bytes


def test_multithread_race_never_exceeds_ceiling(vault) -> None:
    vault.set_setting("budget", "ceiling_usd", 0.05)
    barrier = threading.Barrier(8)
    admitted: list[dict] = []
    refused: list[Exception] = []
    guard = threading.Lock()

    def worker() -> None:
        barrier.wait()
        try:
            res = usage_log.reserve_budget(vault, estimate_usd=0.02, role="lead", task="race")
            with guard:
                admitted.append(res)
        except usage_log.BudgetCeilingError as exc:
            with guard:
                refused.append(exc)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda _: worker(), range(8)))

    assert len(admitted) == 2
    assert len(refused) == 6
    details = usage_log.budget_details(vault)
    assert details["reserved_usd"] == pytest.approx(0.04)
    assert details["committed_usd"] <= 0.05


def test_multiprocess_race_never_exceeds_ceiling(vault) -> None:
    vault.set_setting("budget", "ceiling_usd", 0.05)
    src_root = Path(__file__).resolve().parents[1] / "src"
    code = (
        "import json, sys\n"
        f"sys.path.insert(0, {str(src_root)!r})\n"
        "from resource_librarian import usage_log\n"
        "from resource_librarian.vault import Vault\n"
        f"v = Vault({str(vault.root)!r})\n"
        "ok = 0\n"
        "for _ in range(4):\n"
        "    try:\n"
        "        usage_log.reserve_budget(v, estimate_usd=0.02, role='lead', task='mp-race')\n"
        "        ok += 1\n"
        "    except usage_log.BudgetCeilingError:\n"
        "        pass\n"
        "print(json.dumps({'ok': ok}))\n"
    )
    procs = [subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
             for _ in range(2)]
    admitted = 0
    for proc in procs:
        out, err = proc.communicate(timeout=20)
        assert proc.returncode == 0, err
        admitted += json.loads(out.strip())["ok"]

    assert admitted == 2
    details = usage_log.budget_details(vault)
    assert details["reserved_usd"] == pytest.approx(0.04)
    assert details["committed_usd"] <= 0.05


def test_unknown_outcome_retains_liability_while_credentials_release(vault) -> None:
    vault.set_setting("budget", "ceiling_usd", 0.03)
    first = usage_log.reserve_budget(vault, estimate_usd=0.02, role="lead", task="timeout")
    assert usage_log.settle_budget(vault, first["id"], outcome="unknown") is True
    # Retried settle/release cannot double-close.
    assert usage_log.release_budget(vault, first["id"], why="late") is False

    details = usage_log.budget_details(vault)
    assert details["reserved_usd"] == 0.0
    assert details["unknown_liability_usd"] == pytest.approx(0.02)
    assert details["committed_usd"] == pytest.approx(0.02)

    with pytest.raises(usage_log.BudgetCeilingError):
        usage_log.reserve_budget(vault, estimate_usd=0.02, role="lead", task="retry")

    second = usage_log.reserve_budget(vault, estimate_usd=0.01, role="lead", task="bad-key")
    assert usage_log.release_budget(vault, second["id"], why="credentials") is True
    assert usage_log.budget_details(vault)["committed_usd"] == pytest.approx(0.02)
    third = usage_log.reserve_budget(vault, estimate_usd=0.01, role="lead", task="after-release")
    assert third["id"] != second["id"]


def test_concurrent_ocr_and_cleanup_respect_ceiling(vault, monkeypatch) -> None:
    (vault.root / "Inbox").mkdir(exist_ok=True)
    (vault.root / "Inbox" / "scan.pdf").write_bytes(pdf_bytes([[], [], [], [], [], []]))
    vault.set_setting("budget", "ceiling_usd", 0.0025)

    class ConcurrentReader:
        name = "fake:ocr"
        provider = "test-provider"
        rate_card = {"price_input_per_1m": 0.1, "price_output_per_1m": 0.1}
        concurrency = 4
        last_response = {}

        def page_text(self, png):
            time.sleep(0.02)
            self.last_response = {
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "estimated_cost": 0.001},
                "request_id": "req-ocr-123",
            }
            return "scanned page text"

    ctx = Context(tier="curate", vault=vault, extras={"ocr_endpoint": ConcurrentReader()})
    out = REGISTRY.call("ocr_pdf", {"file": "Inbox/scan.pdf"}, ctx)
    assert out["read"] <= 4
    assert usage_log.committed_usd(vault) <= 0.005  # at most the concurrency window initially reserved under ceiling
    rows = [json.loads(line) for p in (vault.librarian / "runtime").glob("usage-*.jsonl")
            for line in p.read_text(encoding="utf-8").splitlines()]
    assert any(r.get("request_id") == "req-ocr-123" for r in rows)

    vault.set_setting("budget", "ceiling_usd", 0.001)
    vault.set_setting("budget", "cleanup_usd_per_mtok_in", 100.0)
    vault.set_setting("budget", "cleanup_usd_per_mtok_out", 100.0)
    monkeypatch.setattr(
        "resource_librarian.deepinfra_api.model_pricing",
        lambda model: {
            "ok": True,
            "model": model,
            "usd_per_mtok_in": 0.1,
            "usd_per_mtok_out": 0.1,
        },
    )
    (vault.root / "Inbox" / "clean.pdf").write_bytes(pdf_bytes([["word " * 1600]]))

    class CleanEndpoint:
        def chat(self, system, messages, tools, max_tokens=0):
            return Reply(text="# cleaned", usage={"input_tokens": 100, "output_tokens": 50, "estimated_cost": 0.002})

    res = REGISTRY.call("pdf_to_markdown", {"file": "Inbox/clean.pdf"}, Context(
        tier="curate", vault=vault, extras={"pdf_endpoint": CleanEndpoint()}
    ))
    assert "error" in res and "budget" in str(res.get("detail", "")).lower()


def test_invocation_runtime_reserves_settles_releases_and_records_request_id(vault) -> None:
    vault.set_setting("budget", "ceiling_usd", 0.025)
    log = usage_log.UsageLog(vault)
    runtime = InvocationRuntime(
        trace_sink=log.record,
        budget_vault=vault,
        cost_estimator=lambda _plan, _payload: 0.015,
    )
    payload = InvocationPayload.from_legacy("sys", [{"role": "user", "content": "hi"}], [])
    scope = InvocationScope(role="lead", task=TaskContract(id="t1", kind="chat"))

    class GoodProvider(providers.Scripted):
        def chat(self, system, messages, tools, max_tokens=4096, temperature=None):
            reply = Reply(text="ok", model="scripted", usage={"prompt_tokens": 10, "completion_tokens": 5, "estimated_cost_usd": 0.01})
            reply.request_id = "req-good-001"
            return reply

    out = runtime.invoke(GoodProvider(lambda s, m, t: Reply(text="ok")), payload, scope=scope)
    assert out.text == "ok"
    assert usage_log.committed_usd(vault) == pytest.approx(0.01)

    class AuthFailProvider(providers.Scripted):
        def chat(self, system, messages, tools, max_tokens=4096, temperature=None):
            raise ProviderError("HTTP 401 unauthorized api key", category="credentials")

    with pytest.raises(ProviderError):
        runtime.invoke(AuthFailProvider(lambda s, m, t: Reply(text="no")), payload, scope=scope)
    # Released cleanly, so committed stays 0.01
    assert usage_log.committed_usd(vault) == pytest.approx(0.01)

    class TimeoutProvider(providers.Scripted):
        def chat(self, system, messages, tools, max_tokens=4096, temperature=None):
            raise ProviderError("timed out after request sent", category="provider_transient")

    with pytest.raises(ProviderError):
        runtime.invoke(TimeoutProvider(lambda s, m, t: Reply(text="no")), payload, scope=scope)
    # 0.01 spent + 0.015 unknown liability = 0.025 (at ceiling)
    assert usage_log.budget_details(vault)["unknown_liability_usd"] == pytest.approx(0.015)
    assert usage_log.committed_usd(vault) == pytest.approx(0.025)

    with pytest.raises(usage_log.BudgetCeilingError):
        runtime.invoke(GoodProvider(lambda s, m, t: Reply(text="ok")), payload, scope=scope)

    rows = [json.loads(line) for line in log.today_path().read_text(encoding="utf-8").splitlines()]
    assert rows[0]["request_id"] == "req-good-001"


def test_mismatch_does_not_double_count_and_per_vault_media_tts_unification(vault, tmp_path, monkeypatch) -> None:
    from resource_librarian import media_router, service_routes, stt, tts
    from resource_librarian.init import init
    from resource_librarian.vault import Vault

    monkeypatch.setenv("LIBRARIAN_CONFIG_DIR", str(tmp_path / "cfg"))
    vault.set_setting("budget", "ceiling_usd", 0.50)
    init(tmp_path / "vault_b")
    vault_b = Vault(tmp_path / "vault_b")
    vault_b.set_setting("media", "cap_usd", 0.05)

    # 1) ModelIdentityMismatchError with reported cost must settle as charged (zero double-counting).
    log = usage_log.UsageLog(vault)
    runtime = InvocationRuntime(trace_sink=log.record, budget_vault=vault, cost_estimator=lambda _p, _pl: 0.02)
    payload = InvocationPayload.from_legacy("sys", [{"role": "user", "content": "hi"}], [])
    scope = InvocationScope(role="lead", task=TaskContract(id="m1", kind="chat"))

    class MismatchPriced(providers.Scripted):
        def chat(self, system, messages, tools, max_tokens=4096, temperature=None):
            return Reply(
                text="wrong",
                model="other-model",
                usage={"prompt_tokens": 10, "completion_tokens": 5, "estimated_cost_usd": 0.015},
            )

    from resource_librarian.model_invocation import ModelIdentityMismatchError
    mp = MismatchPriced(lambda s, m, t: Reply(text="ok"))
    mp.model = "expected-model"
    with pytest.raises(ModelIdentityMismatchError):
        runtime.invoke(mp, payload, scope=scope)
    det = usage_log.budget_details(vault)
    assert det["unknown_liability_usd"] == 0.0
    assert det["spent_usd"] == pytest.approx(0.015)

    # 2) Media spend on vault A isolates vault B's media cap and rolls into vault A's unified budget.
    rid_m, _ = media_router.reserve(0.04, "video", "m-vid", limit=0.05, vault=vault)
    media_router.settle(rid_m, 0.04, outcome="charged", vault=vault)
    assert media_router.spent(vault=vault) == pytest.approx(0.04)
    assert media_router.spent(vault=vault_b) == pytest.approx(0.0)
    rid_b, _ = media_router.reserve(0.04, "video", "m-vid", limit=0.05, vault=vault_b)
    media_router.settle(rid_b, 0.04, outcome="charged", vault=vault_b)

    # 3) TTS spend counts toward the vault's unified ledger without bleeding into vault_b.
    rid_t, _ = tts.reserve(0.02, 500, "hexgrad/Kokoro-82M", "message", vault=vault)
    tts.settle(rid_t, 0.02, outcome="charged", vault=vault)
    det_after = usage_log.budget_details(vault)
    assert det_after["by_ledger"]["media"] == pytest.approx(0.04)
    assert det_after["by_ledger"]["tts"] == pytest.approx(0.02)
    assert det_after["committed_usd"] == pytest.approx(0.075)

    # 4) STT pre-flight ceiling enforcement refuses calls over [budget] ceiling_usd.
    vault.set_setting("services", "stt", "deepinfra:openai/whisper-large-v3-turbo")
    vault.set_setting("budget", "ceiling_usd", 0.075)
    monkeypatch.setenv("DEEPINFRA_API_KEY", "test-stt-key")
    with pytest.raises(stt.SttError, match="budget ceiling"):
        stt.transcribe(vault, b"0" * 160_000, post=lambda *a: {"text": "never"})


def test_app_estimate_invocation_cost_resolves_role_route_binding_model_id(vault, monkeypatch) -> None:
    import types
    from resource_librarian import deepinfra_api
    from resource_librarian.app import App
    from resource_librarian.keys import KeyStore
    from resource_librarian.role_routes import RoleRouteBinding

    binding = RoleRouteBinding(
        role="lead",
        host_id="preset-deepinfra",
        model_id="XiaomiMiMo/MiMo-V2.6-Flash",
        protocol="openai",
    )
    monkeypatch.setattr(
        deepinfra_api,
        "model_pricing",
        lambda model: ({"ok": True, "usd_per_mtok_in": 0.14, "usd_per_mtok_out": 0.28}
                       if model == "XiaomiMiMo/MiMo-V2.6-Flash"
                       else {"ok": False, "error": f"unpriced {model!r}"}),
    )
    app = App(vault, token="est-tok", keys=KeyStore(use_keyring=False), broker_timeout=5, host_managed=False)
    try:
        app.role_routes.save({"lead": binding})
        plan = types.SimpleNamespace(
            role="lead",
            host_id="preset-deepinfra",
            model_id="XiaomiMiMo/MiMo-V2.6-Flash",
        )
        payload = InvocationPayload(
            system="You are a careful research lead.",
            messages=[{"role": "user", "content": "Analyze S1..S6."}],
            tools=[],
            max_tokens=1000,
        )
        seen = {}
        real = usage_log.estimate_call_usd

        def spy(*args, **kwargs):
            seen.update(kwargs)
            return real(*args, **kwargs)

        monkeypatch.setattr(usage_log, "estimate_call_usd", spy)
        est = app._estimate_invocation_cost(plan, payload)
        # N12 (2026-12-09): exact, not "> $0.00028". The route binding's model id is priced at
        # its live rates, and the reservation is chars/3 input (rounded up) plus a 25% tool
        # allowance at $0.14/M and max_tokens output at $0.28/M, rounded up to $1e-8.
        import math
        assert seen["model"] == "XiaomiMiMo/MiMo-V2.6-Flash"
        assert seen["rate_card"] == {"price_input_per_1m": 0.14, "price_output_per_1m": 0.28}
        assert seen["max_tokens"] == 1000
        assert seen["input_chars"] >= len(payload.system) + len("Analyze S1..S6.")
        tokens_in = (math.ceil(seen["input_chars"] / 3.0)
                     + math.ceil(math.ceil(seen["tool_chars"] / 3.0) * 1.25))
        expected = math.ceil((tokens_in * 0.14 + 1000 * 0.28) * 100) / 100_000_000
        assert est == pytest.approx(expected, abs=1e-12)
    finally:
        app.close_runtime()


def test_a_work_call_tags_its_reservation_with_ticket_and_attempt(vault) -> None:
    """Gate 2 r3 LH-3 (F-R3-18): a work call's reservation names its ticket and attempt, so the
    person's reconciliation of an interrupted call can close it."""
    vault.set_setting("budget", "ceiling_usd", 1.0)
    runtime = InvocationRuntime(budget_vault=vault, cost_estimator=lambda _plan, _payload: 0.01)
    payload = InvocationPayload.from_legacy("sys", [{"role": "user", "content": "hi"}], [])
    scope = InvocationScope(role="clerk", task=TaskContract(id="work_abc", kind="work"),
                            session_id="work_abc", phase="attempt_123")

    class Hangs(providers.Scripted):
        def chat(self, system, messages, tools, max_tokens=4096, temperature=None):
            assert usage_log.open_reservation_for(vault, "work:work_abc:attempt_123")
            return Reply(text="ok", model="scripted", usage={"estimated_cost_usd": 0.002})

    runtime.invoke(Hangs(lambda s, m, t: Reply(text="ok")), payload, scope=scope)
    rows = [json.loads(x) for x in usage_log.reservation_ledger_path(vault).read_text(encoding="utf-8").splitlines()]
    assert rows[0]["ref"] == "work:work_abc:attempt_123"
    assert usage_log.open_reservation_for(vault, "work:work_abc:attempt_123") == ""
