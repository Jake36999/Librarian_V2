"""The central work tracker stays valid and its rendered page stays current."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tracker_render", ROOT / "docs" / "tracker" / "render.py")
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)


def test_tracker_page_is_current():
    assert render.main(["--check"]) == 0


def test_every_item_names_its_source_and_known_status(tmp_path):
    doc = render.load_items()
    assert doc["items"]
    bad = dict(doc["items"][0], status="maybe")
    path = tmp_path / "items.json"
    path.write_text(json.dumps(dict(doc, items=[bad])), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown status"):
        render.load_items(path)
    unsourced = dict(doc["items"][0], source=" ")
    path.write_text(json.dumps(dict(doc, items=[unsourced])), encoding="utf-8")
    with pytest.raises(ValueError, match="missing"):
        render.load_items(path)


def test_milestone_rows_pull_open_ledger_requirements():
    text = render.render(render.load_items(), {"2.9.9": [("GA:GA-08", "open"), ("REX:REX-18", "built, not yet qualified")]})
    assert "Ledger requirements still to close at 2.9.9: 2 (1 open, 1 built, not yet qualified)." in text
    assert "GA:GA-08, REX:REX-18." in text
