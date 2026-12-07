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


def test_concurrent_ocr_and_cleanup_respect_ceiling(vault) -> None:
    (vault.root / "Inbox").mkdir(exist_ok=True)
    (vault.root / "Inbox" / "scan.pdf").write_bytes(pdf_bytes([[], [], [], [], [], []]))
    vault.set_setting("budget", "ceiling_usd", 0.0025)

    class ConcurrentReader:
        name = "fake:ocr"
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
