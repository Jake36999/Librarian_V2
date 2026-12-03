"""2026-12-03 adapter-role proposal (reports/2026-12-03-adapter-role-proposal): the offline fixes.

P1 effort map, P2 ``no_replacement`` on DeepInfra only, P3 clamp to the published maximum
output and narrower published context windows, P4 a reasoning-token estimate kept apart from
the reported count, P5 ``never_replay`` on the Qwen3 records, and the reviewed records.
"""
from __future__ import annotations

import json

import pytest

from resource_librarian import clerk, providers
from resource_librarian.adapters.openai_chat import (EFFORT_WIRE, OpenAIChatAdapter,
                                                     effort_on_wire, estimated_reasoning_tokens)
from resource_librarian.model_invocation import (ExpectationRegistry, apply_dialect,
                                                 effective_dialect, InvocationPayload,
                                                 REASONING_RESERVE_TOKENS)
from resource_librarian.providers import (OpenAICompatible, _safe_usage, clamp_output_tokens,
                                          is_deepinfra, published_limits)

DEEPINFRA = "https://api.deepinfra.com/v1/openai"
MSG = [{"role": "user", "content": "hi"}]
OK = {"model": "x", "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
      "usage": {"prompt_tokens": 1, "completion_tokens": 1}}


# ------------------------------------------------------------------ P1 effort map

@pytest.mark.parametrize("model, effort, wire, kwargs", [
    ("zai-org/GLM-5.3", "none", "minimal", {}),
    ("zai-org/GLM-5.3-Flash", "none", "none", {"enable_thinking": False}),
    ("openai/gpt-oss-20b", "none", "low", {}),
    ("openai/gpt-oss-120b", "none", "low", {}),
    ("zai-org/GLM-5.3", "high", "high", {}),          # only the measured level is rewritten
    ("deepseek-ai/DeepSeek-V4.1-Flash", "none", "none", {}),
    ("zai-org/GLM-5.3", "", "", {}),                  # unset sends nothing
])
def test_effort_is_expressed_the_way_the_model_honours_it(model, effort, wire, kwargs):
    assert effort_on_wire(model, effort) == (wire, kwargs)
    body = OpenAIChatAdapter.render(model, "", MSG, [], reasoning_effort=effort or None)
    assert body.get("reasoning_effort", "") == wire
    assert body.get("chat_template_kwargs", {}) == kwargs


def test_effort_map_cannot_be_mutated_through_a_rendered_body():
    body = OpenAIChatAdapter.render("zai-org/GLM-5.3-Flash", "", MSG, [], reasoning_effort="none")
    body["chat_template_kwargs"]["enable_thinking"] = True
    assert EFFORT_WIRE["zai-org/glm-5.3-flash"]["none"][1] == {"enable_thinking": False}


# ------------------------------------------------------------------ P2 no_replacement

def _provider(monkeypatch, base_url, model, effort=""):
    sent = []

    def fake(method, url, headers, body=None, timeout=120, **_):
        sent.append(body)
        return OK
    monkeypatch.setattr(providers, "_request", fake)
    monkeypatch.delenv("K_TEST", raising=False)
    return OpenAICompatible(base_url, model=model, name="t", reasoning_effort=effort), sent


def test_deepinfra_calls_refuse_silent_replacement(monkeypatch):
    provider, sent = _provider(monkeypatch, DEEPINFRA, "nvidia/Nemotron-3-Nano-30B-A3B")
    provider.chat("", MSG, [])
    assert sent[0]["no_replacement"] is True


@pytest.mark.parametrize("base_url", ["https://api.openai.com/v1", "http://localhost:1234/v1",
                                      "https://api.deepinfra.com.example.test/v1"])
def test_other_hosts_never_get_gateway_fields(monkeypatch, base_url):
    provider, sent = _provider(monkeypatch, base_url, "Qwen/Qwen3-32B")
    provider.chat("", MSG, [], max_tokens=30_000)
    assert "no_replacement" not in sent[0]
    assert sent[0]["max_tokens"] == 30_000          # published DeepInfra limits are DeepInfra's
    assert not is_deepinfra(base_url)


# ------------------------------------------------------------------ P3 limits

def test_max_tokens_is_clamped_to_the_published_maximum_output(monkeypatch):
    provider, sent = _provider(monkeypatch, DEEPINFRA, "Qwen/Qwen3-32B")
    provider.chat("", MSG, [], max_tokens=30_000)
    provider.chat("", MSG, [], max_tokens=2_000)
    assert [b["max_tokens"] for b in sent] == [16_384, 2_000]


def test_clamp_applies_after_the_reasoning_reserve():
    payload = InvocationPayload.from_legacy("", MSG, [], max_tokens=16_000)
    from types import SimpleNamespace
    plan = SimpleNamespace(dialect=(("output_headroom", "reasoning_reserve"),))
    reserved = apply_dialect(plan, payload).max_tokens
    assert reserved == 16_000 + REASONING_RESERVE_TOKENS
    assert clamp_output_tokens(reserved, "deepinfra", "Qwen/Qwen3-32B") == 16_384


def test_unknown_models_and_unpublished_limits_are_left_alone():
    assert clamp_output_tokens(50_000, "deepinfra", "google/gemma-4-26B-A4B-it") == 50_000
    assert clamp_output_tokens(50_000, "deepinfra", "no/such-model") == 50_000
    assert published_limits("../etc", "x") == {}
    assert published_limits("nobody", "x") == {}


def test_published_context_windows_narrow_overstated_catalogue_values():
    assert published_limits("preset-deepinfra", "deepseek-ai/DeepSeek-V3")["context_length"] == 32_768
    assert published_limits("deepinfra", "Qwen/Qwen2.5-72B-Instruct")["context_length"] == 32_768
    assert published_limits("deepinfra", "qwen/qwen3-32b")["context_length"] == 40_960


def test_route_context_limit_takes_the_narrowest_window():
    from types import SimpleNamespace
    from resource_librarian.app import App
    app = SimpleNamespace(_route_catalogue_entry=lambda route: {"context_length": 131_072},
                          _route_catalogue_key=lambda route: ("deepinfra", "qwen/qwen3-32b"))
    assert App._route_context_limit(app, {}, SimpleNamespace(route_policy={})) == 40_960
    app.__dict__["_route_catalogue_key"] = lambda route: None      # a custom endpoint
    assert App._route_context_limit(app, {}, SimpleNamespace(route_policy={})) == 131_072


# ------------------------------------------------------------------ [clerk] path

def test_clerk_config_path_gets_the_same_wire_fixes(monkeypatch):
    bodies = []
    monkeypatch.setattr(clerk.OpenAICompatible, "_post",
                        lambda self, body: bodies.append(json.loads(json.dumps(body))) or
                        {"choices": [{"message": {"content": "{}"}}], "model": "zai-org/GLM-5.3-Flash"})
    endpoint = clerk.OpenAICompatible(DEEPINFRA, "zai-org/GLM-5.3-Flash", reasoning_effort="none",
                                      provider_id="deepinfra")
    endpoint.complete({"task": "t", "system": "s", "user": "u", "temperature": 0,
                       "max_tokens": 900_000, "schema": {"type": "object", "properties": {}}})
    body = bodies[0]
    assert body["no_replacement"] is True
    assert body["reasoning_effort"] == "none"
    assert body["chat_template_kwargs"] == {"enable_thinking": False}
    assert body["max_tokens"] == min(900_000, published_limits(
        "deepinfra", "zai-org/GLM-5.3-Flash")["max_output_tokens"])


def test_clerk_on_another_host_is_unchanged(monkeypatch):
    bodies = []
    monkeypatch.setattr(clerk.OpenAICompatible, "_post",
                        lambda self, body: bodies.append(dict(body)) or
                        {"choices": [{"message": {"content": "{}"}}]})
    endpoint = clerk.OpenAICompatible("http://localhost:1234/v1", "local-model")
    endpoint.complete({"task": "t", "system": "s", "user": "u", "temperature": 0,
                       "max_tokens": 500, "schema": {"type": "object", "properties": {}}})
    assert "no_replacement" not in bodies[0] and "reasoning_effort" not in bodies[0]
    assert bodies[0]["max_tokens"] == 500


# ------------------------------------------------------------------ P4 estimate

def test_reasoning_estimate_is_separate_from_a_reported_count():
    reply = {"model": "m", "choices": [{"finish_reason": "stop", "message": {
        "content": "391", "reasoning_content": "x" * 41}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 20}}
    usage = OpenAIChatAdapter.parse(reply).usage
    assert usage["reasoning_tokens_estimated"] == 11 and "reasoning_tokens" not in usage
    # a reported count wins and no estimate is added
    reply["usage"]["completion_tokens_details"] = {"reasoning_tokens": 9}
    usage = OpenAIChatAdapter.parse(reply).usage
    assert usage["reasoning_tokens"] == 9 and "reasoning_tokens_estimated" not in usage
    # normalising again (the runtime's evidence) keeps the estimate
    assert _safe_usage({"output_tokens": 3, "reasoning_tokens_estimated": 7})[
        "reasoning_tokens_estimated"] == 7
    assert estimated_reasoning_tokens(None) == 0 and estimated_reasoning_tokens("abcd") == 1


def test_usage_log_marks_the_estimate(tmp_path):
    from resource_librarian import usage_log
    source = open(usage_log.__file__, encoding="utf-8").read()
    assert '"think_est"' in source and 'line["think"] = think' in source


# ------------------------------------------------------------------ records

def _record(model):
    registry = ExpectationRegistry.bundled()
    for record in registry.records:
        if record.model_id == model:
            return record
    raise AssertionError(model)


@pytest.mark.parametrize("model", ["Qwen/Qwen3-32B", "Qwen/Qwen3-30B-A3B", "Qwen/Qwen3.5-27B",
                                   "Qwen/Qwen3.5-397B-A17B", "Qwen/Qwen3.8-Flash"])
def test_qwen3_records_keep_thinking_out_of_history(model):
    dialect = effective_dialect(_record(model))
    assert dialect["reasoning_replay"] == "never_replay"
    assert dialect["output_headroom"] == "reasoning_reserve"


def test_reviewed_records_now_reach_the_wire():
    for model in ("zai-org/GLM-5.3", "zai-org/GLM-5.3-Flash", "XiaomiMiMo/MiMo-V2.6-Pro",
                  "ByteDance/Seed-2.0-code"):
        assert effective_dialect(_record(model))["output_headroom"] == "reasoning_reserve", model
    gemma = _record("google/gemma-4-26B-A4B-it")
    assert gemma.status == "reviewed" and gemma.capability("structured_output") == "true"
    assert set(effective_dialect(gemma).values()) == {"provider_default"}
    assert _record("nvidia/Nemotron-3-Nano-30B-A3B").status == "deprecated"
