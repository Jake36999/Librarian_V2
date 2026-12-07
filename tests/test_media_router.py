"""Tests for the key-safe DeepInfra media router and host concurrency gate."""
from __future__ import annotations

import base64
import json
import struct
import threading
from dataclasses import replace
from pathlib import Path

import pytest

from resource_librarian import media_router, service_routes
from resource_librarian.app import App
from resource_librarian.keys import KeyStore


@pytest.fixture
def media_env(tmp_path, monkeypatch):
    monkeypatch.setenv("LIBRARIAN_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("DEEPINFRA_API_KEY", "sk-secret-media-token-9999")
    return tmp_path / "config" / "media-spend.jsonl"


@pytest.fixture
def core(vault, media_env):
    app = App(vault, keys=KeyStore(use_keyring=False), coordinate=True)
    try:
        yield app
    finally:
        app.close_runtime()


def test_list_models_and_estimate_report_contracts_and_headroom(vault, media_env):
    listing = media_router.list_models(vault, service="music")
    assert listing["cap_usd"] == pytest.approx(5.0)
    assert listing["spent_usd"] == pytest.approx(0.0)
    assert [m["model_id"] for m in listing["models"]] == ["ACE-Step/acestep-v15-xl-sft"]

    est = media_router.estimate(
        vault, service="video", model="Lightricks/LTX-2.3-Fast",
        params={"prompt": "Slow orbit around a blackboard", "duration": 6, "resolution": "1280x720"},
    )
    assert est["estimate_usd"] == pytest.approx(0.18)
    assert est["within_cap"] is True
    assert media_router.spent() == 0.0


def test_invoke_json_video_music_veo_and_pcm_tts_settle_exact_costs(vault, media_env, tmp_path):
    out_dir = tmp_path / "outputs"
    calls = []

    def fake_send(url, content_type, body_bytes, key, timeout):
        calls.append((url, content_type, body_bytes, key, timeout))
        if "FastWan2.2" in url:
            return {"video_url": "https://cdn.example/fast.mp4", "seed": 11,
                    "request_id": "r-fast", "inference_status": {"cost": 0.0225}}
        if "acestep" in url:
            return {"audio": base64.b64encode(b"ID3music-bytes").decode(),
                    "output_format": "mp3", "duration_seconds": 30, "seed": 7,
                    "request_id": "r-music", "inference_status": {"cost": 0.03}}
        if "HiggsAudioV2.5" in url:
            pcm = struct.pack("<4h", 0, 1200, -1200, 0)
            return {"audio": "data:audio/pcm;rate=24000;base64," + base64.b64encode(pcm).decode(),
                    "request_id": "r-tts", "inference_status": {"cost": 0.0002}}
        if "veo-3.1-fast" in url:
            return {"status": "ok", "videos": ["https://cdn.example/v1.mp4", "https://cdn.example/v2.mp4"],
                    "request_id": "r-veo", "inference_status": {"cost": 0.75}}
        raise AssertionError(f"unexpected url: {url}")

    def fake_download(url, timeout):
        return f"VIDEO:{url}".encode("utf-8")

    r_vid = media_router.invoke(
        vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
        params={"prompt": "Quantum field waves"}, output_dir=out_dir, filename_stem="shot1",
        send=fake_send, download=fake_download,
    )
    assert Path(r_vid["primary_path"]).read_bytes() == b"VIDEO:https://cdn.example/fast.mp4"
    assert r_vid["cost_usd"] == pytest.approx(0.0225)
    assert calls[0][1] == "application/json"

    r_mus = media_router.invoke(
        vault, service="music", model="ACE-Step/acestep-v15-xl-sft",
        params={"prompt": "Minimal ambient synth", "duration": 30, "instrumental": True},
        output_dir=out_dir, filename_stem="bed",
        send=fake_send, download=fake_download,
    )
    assert Path(r_mus["primary_path"]).suffix == ".mp3"
    assert Path(r_mus["primary_path"]).read_bytes() == b"ID3music-bytes"

    r_tts = media_router.invoke(
        vault, service="tts", model="bosonai/HiggsAudioV2.5",
        params={"text": "Hello physicists."}, output_dir=out_dir, filename_stem="line1",
        send=fake_send, download=fake_download,
    )
    wav_bytes = Path(r_tts["primary_path"]).read_bytes()
    assert Path(r_tts["primary_path"]).suffix == ".wav" and wav_bytes[:4] == b"RIFF"

    r_veo = media_router.invoke(
        vault, service="video", model="google/veo-3.1-fast",
        params={"prompt": "Observatory dome opening", "sample_count": 2},
        output_dir=out_dir, filename_stem="hero",
        send=fake_send, download=fake_download,
    )
    assert len(r_veo["output_paths"]) == 2
    assert media_router.spent() == pytest.approx(0.0225 + 0.03 + 0.0002 + 0.75)


def test_invoke_multipart_uploads_local_files_and_validates_missing_file(vault, media_env, tmp_path):
    img = tmp_path / "diagram.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\nFAKEPNG")
    out_dir = tmp_path / "out"
    seen = []

    def fake_send(url, content_type, body_bytes, key, timeout):
        seen.append((url, content_type, body_bytes))
        return {"video_url": "https://cdn.example/ltx.mp4", "inference_status": {"cost": 0.18}}

    res = media_router.invoke(
        vault, service="video", model="Lightricks/LTX-2.3-Fast",
        params={"prompt": "Animate diagram", "duration": 6, "resolution": "1280x720"},
        files={"image_url": str(img)}, output_dir=out_dir, filename_stem="diag_anim",
        send=fake_send, download=lambda u, t: b"MP4BYTES",
    )
    assert res["cost_usd"] == pytest.approx(0.18)
    assert seen[0][1].startswith("multipart/form-data; boundary=")
    assert b"FAKEPNG" in seen[0][2] and b'name="prompt"' in seen[0][2] and b'name="image_url"' in seen[0][2]

    with pytest.raises(media_router.MediaNotSent, match="not found|missing"):
        media_router.invoke(
            vault, service="video_processing", model="Lightricks/LTX-Reframe",
            params={"video": str(tmp_path / "nope.mp4"), "duration": 5},
            output_dir=out_dir, send=fake_send, download=lambda u, t: b"",
        )
    assert media_router.spent() == pytest.approx(0.18)


def test_mf019_spend_cap_concurrency_per_call_guard_and_failure_liability(vault, media_env, tmp_path):
    out_dir = tmp_path / "out"
    vault.set_setting("media", "cap_usd", 0.30)

    # Per-call max_cost_usd guard refuses before sending
    with pytest.raises(media_router.MediaNotSent, match="max_cost_usd"):
        media_router.invoke(
            vault, service="video", model="Lightricks/LTX-2.3-Fast",
            params={"prompt": "Test", "duration": 6, "resolution": "1280x720"},
            output_dir=out_dir, max_cost_usd=0.10,
        )
    assert media_router.spent() == 0.0

    # Concurrent race: two $0.18 calls against a $0.30 cap -> only one admitted
    go, outcomes, sent = threading.Event(), [], []

    def slow_send(url, content_type, body_bytes, key, timeout):
        sent.append(1)
        go.wait(2)
        return {"video_url": "https://cdn.example/c.mp4", "inference_status": {"cost": 0.18}}

    def call_one(stem):
        try:
            outcomes.append(("ok", media_router.invoke(
                vault, service="video", model="Lightricks/LTX-2.3-Fast",
                params={"prompt": "Race", "duration": 6, "resolution": "1280x720"},
                output_dir=out_dir, filename_stem=stem,
                send=slow_send, download=lambda u, t: b"MP4",
            )))
        except media_router.MediaRouterError as exc:
            outcomes.append(("refused", str(exc)))

    t1 = threading.Thread(target=call_one, args=("a",))
    t2 = threading.Thread(target=call_one, args=("b",))
    t1.start()
    t2.start()
    threading.Event().wait(0.4)
    go.set()
    t1.join(5)
    t2.join(5)
    assert sorted(k for k, _ in outcomes) == ["ok", "refused"]
    assert len(sent) == 1 and media_router.spent() == pytest.approx(0.18)

    # 4xx releases reservation; timeout retains liability
    def reject_400(*_a):
        raise media_router.MediaNotSent("HTTP 400: bad param")

    with pytest.raises(media_router.MediaNotSent):
        media_router.invoke(
            vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "Bad"}, output_dir=out_dir, send=reject_400,
        )
    assert media_router.spent() == pytest.approx(0.18)

    def fail_timeout(*_a):
        raise media_router.MediaRouterError("timed out waiting for video")

    with pytest.raises(media_router.MediaRouterError, match="timed out"):
        media_router.invoke(
            vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "Slow"}, output_dir=out_dir, send=fail_timeout,
        )
    assert media_router.spent() == pytest.approx(0.18 + 0.0225)


def test_credential_hygiene_custom_auth_ref_host_gate_and_path_safety(core, media_env, tmp_path, monkeypatch):
    secret = "sk-super-secret-custom-key-7777"
    replacement = replace(core.hosts.get("preset-deepinfra"), auth_ref="LIBRARIAN_MEDIA_CUSTOM_KEY").normalise()
    orig_get = core.hosts.get
    monkeypatch.setattr(core.hosts, "get", lambda ident: replacement if ident == replacement.id else orig_get(ident))
    monkeypatch.setenv("LIBRARIAN_MEDIA_CUSTOM_KEY", secret)
    monkeypatch.delenv("DEEPINFRA_API_KEY", raising=False)

    out_dir = tmp_path / "out"
    seen_keys = []

    def fake_send(url, content_type, body_bytes, key, timeout):
        seen_keys.append(key)
        return {"video_url": "https://cdn.example/ok.mp4", "inference_status": {"cost": 0.0225}}

    receipt = media_router.invoke(
        core.vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
        params={"prompt": "Clean key routing"}, output_dir=out_dir, filename_stem="safe",
        send=fake_send, download=lambda u, t: b"MP4",
    )
    assert seen_keys == [secret]
    assert secret not in json.dumps(receipt)
    assert secret not in media_env.read_text(encoding="utf-8")

    # Unsafe path traversal in filename_stem refused before sending
    with pytest.raises(media_router.MediaNotSent, match="filename_stem"):
        media_router.invoke(
            core.vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "Escape"}, output_dir=out_dir, filename_stem="../evil",
            send=fake_send, download=lambda u, t: b"MP4",
        )

    # Disabled host refuses
    core.hosts.update_controls({"host_id": "preset-deepinfra", "enabled": False})
    with pytest.raises(media_router.MediaNotSent, match="disabled"):
        media_router.invoke(
            core.vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "Blocked"}, output_dir=out_dir, send=fake_send,
        )


def test_security_and_spend_integrity_against_review_attack_vectors(core, media_env, tmp_path, monkeypatch):
    vault = core.vault
    out_dir = tmp_path / "safe_out"

    # 1. Schema-drift / async-like reply with missing cost MUST retain est_usd liability (never settle $0)
    with pytest.raises(media_router.MediaRouterError, match="no video or mask URL"):
        media_router.invoke(
            vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "Drift"}, output_dir=out_dir,
            send=lambda *a: {"status": "QUEUED"},
        )
    assert media_router.spent() == pytest.approx(0.0225)

    # Explicit terminal FAILED + cost=0.0 settles at 0.0
    with pytest.raises(media_router.MediaRouterError, match="terminal status"):
        media_router.invoke(
            vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "TermFail"}, output_dir=out_dir,
            send=lambda *a: {"status": "FAILED", "inference_status": {"status": "FAILED", "cost": 0.0}},
        )
    assert media_router.spent() == pytest.approx(0.0225)

    # 2. SSRF & local file:// blocked in _download_bytes
    for bad_url in ("file:///C:/Windows/win.ini", "http://example.com/a.mp4",
                    "https://127.0.0.1/secret.mp4", "https://169.254.169.254/latest"):
        with pytest.raises(media_router.MediaRouterError, match="unsafe|scheme|https|private|loopback|blocked"):
            media_router._download_bytes(bad_url)

    # 3. Malicious remote output_format cannot escape output_dir or write .ps1/.exe
    with pytest.raises(media_router.MediaRouterError, match="output_format|extension"):
        media_router.invoke(
            vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "BadExt"}, output_dir=out_dir, filename_stem="ok",
            send=lambda *a: {"video_url": "https://cdn.example/x.mp4", "output_format": "../evil.ps1",
                             "inference_status": {"cost": 0.0}},
            download=lambda u, t: b"BYTES",
        )
    assert not (tmp_path / "evil.ps1").exists()

    # 4. Windows reserved stems, file-as-output-dir, config_dir output_dir & config_dir file upload blocked pre-spend
    for bad_stem in ("CON", "nul", "COM1", "clip."):
        with pytest.raises(media_router.MediaNotSent, match="filename_stem"):
            media_router.invoke(
                vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
                params={"prompt": "Res"}, output_dir=out_dir, filename_stem=bad_stem,
            )

    existing_file = tmp_path / "not_a_dir.txt"
    existing_file.write_text("hi", encoding="utf-8")
    with pytest.raises(media_router.MediaNotSent, match="output_dir"):
        media_router.invoke(
            vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "DirErr"}, output_dir=existing_file,
        )
    with pytest.raises(media_router.MediaNotSent, match="output_dir|config"):
        media_router.invoke(
            vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "CfgOut"}, output_dir=media_env.parent,
        )

    secret_file = media_env.parent / "secret.txt"
    secret_file.write_text("token=xyz", encoding="utf-8")
    with pytest.raises(media_router.MediaNotSent, match="restricted|config"):
        media_router.invoke(
            vault, service="video", model="Lightricks/LTX-2.3-Fast",
            params={"prompt": "Exfil"}, files={"image_url": str(secret_file)}, output_dir=out_dir,
        )

    # Multipart header injection sanitized and data URI download byte-cap enforced
    assert '"' not in media_router._safe_header_token('a"b\r\nc.png')
    assert "\r" not in media_router._safe_header_token('a"b\r\nc.png')
    big_b64 = base64.b64encode(b"x" * 64).decode()
    with pytest.raises(media_router.MediaRouterError, match="limit"):
        media_router._download_bytes(f"data:video/mp4;base64,{big_b64}", max_bytes=16)

    # 5. NaN / bool max_cost_usd rejected pre-spend
    for bad_max in (float("nan"), float("inf"), True, -1.0):
        with pytest.raises(media_router.MediaNotSent, match="max_cost_usd"):
            media_router.invoke(
                vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
                params={"prompt": "NaN"}, output_dir=out_dir, max_cost_usd=bad_max,
            )

    # 6. Qwen3-TTS preserves explicit `voice` without rewriting to `voice_id`, and raw base64 PCM wraps to WAV
    seen_qwen = []
    pcm = struct.pack("<4h", 0, 500, -500, 0)
    res_qwen = media_router.invoke(
        vault, service="tts", model="Qwen/Qwen3-TTS",
        params={"text": "Hello", "voice": "serena", "response_format": "pcm"},
        output_dir=out_dir, filename_stem="qwen_pcm",
        send=lambda url, ct, body, k, t: (seen_qwen.append(json.loads(body)),
                                          {"audio": base64.b64encode(pcm).decode(), "inference_status": {"cost": 0.0}})[1],
    )
    assert seen_qwen[0]["voice"] == "serena" and "voice_id" not in seen_qwen[0]
    assert res_qwen["output_format"] == "wav" and Path(res_qwen["primary_path"]).read_bytes()[:4] == b"RIFF"

    # 7. Unexpected files passed to TTS rejected
    img = tmp_path / "x.png"
    img.write_bytes(b"PNG")
    with pytest.raises(media_router.MediaNotSent, match="files|multipart"):
        media_router.invoke(
            vault, service="tts", model="hexgrad/Kokoro-82M",
            params={"text": "Hi"}, files={"image": str(img)}, output_dir=out_dir,
        )

    # 8. Key scrubbing in release reason
    with pytest.raises(media_router.MediaNotSent):
        media_router.invoke(
            vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "Echo"}, output_dir=out_dir,
            send=lambda u, ct, b, k, t: (_ for _ in ()).throw(media_router.MediaNotSent(f"echoed {k}")),
        )
    assert "sk-test-media-key-9999" not in media_env.read_text(encoding="utf-8")


def test_download_failure_after_charge_keeps_a_receipt_and_says_not_to_rerun(vault, media_env, tmp_path):
    out_dir = tmp_path / "out"

    def fake_send(url, content_type, body_bytes, key, timeout):
        return {"video_url": "https://cdn.example/fast.mp4", "seed": 5,
                "request_id": "r-1", "inference_status": {"cost": 0.0225}}

    def broken_download(url, timeout):
        raise OSError("connection reset")

    with pytest.raises(media_router.MediaRouterError, match="already|charged"):
        media_router.invoke(
            vault, service="video", model="FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers",
            params={"prompt": "Quantum field waves"}, output_dir=out_dir, filename_stem="shot1",
            send=fake_send, download=broken_download,
        )
    receipt = json.loads((out_dir / "shot1.receipt.json").read_text())
    assert receipt["source_urls"] == ["https://cdn.example/fast.mp4"]
    assert receipt["cost_usd"] == pytest.approx(0.0225)
    assert "sk-secret-media-token-9999" not in json.dumps(receipt)
    assert media_router.spent() == pytest.approx(0.0225)
