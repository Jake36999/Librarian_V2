import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "commit_headroom.py"
spec = importlib.util.spec_from_file_location("commit_headroom", SCRIPT)
headroom = importlib.util.module_from_spec(spec)
spec.loader.exec_module(headroom)


def test_status_reports_a_sane_commit_picture():
    status = headroom.commit_status()
    assert status["limit_gb"] > 0
    assert 0 <= status["free_gb"] <= status["limit_gb"]
    assert 0 <= status["used_pct"] <= 100


def test_enough_compares_free_commit_with_the_floor():
    assert headroom.enough({"free_gb": 8.0}, 6.0)
    assert not headroom.enough({"free_gb": 5.9}, 6.0)


def test_main_refuses_below_the_floor_and_names_why(monkeypatch, capsys):
    monkeypatch.setattr(headroom, "commit_status", lambda: {"limit_gb": 50.0, "free_gb": 2.0, "used_pct": 96.0})
    assert headroom.main(["--min-gb", "6"]) == 1
    captured = capsys.readouterr()
    assert json.loads(captured.out)["ok"] is False
    assert "2.0 GB of commit is free" in captured.err
    monkeypatch.setattr(headroom, "commit_status", lambda: {"limit_gb": 50.0, "free_gb": 20.0, "used_pct": 60.0})
    assert headroom.main(["--min-gb", "6"]) == 0
