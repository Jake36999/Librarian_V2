"""M0 (2026-10-01): the lead's prompt was 42,000-74,000 tokens a call, almost all of it older
tool results. The model is sent a compacted view; the log keeps everything."""
import json
import tempfile
from pathlib import Path

from resource_librarian import loop as loop_mod
from resource_librarian.init import init
from resource_librarian.loop import KEEP_RESULTS, Loop
from resource_librarian.vault import Vault


class Provider:
    name = "test"


def make_loop():
    root = Path(tempfile.mkdtemp()) / "v"
    init(root, name="t")
    # These legacy compaction checks intentionally exercise the complete
    # registry. ADAPT-11 makes task-sized bundles the production default; an
    # explicit opt-out keeps this test about history rather than schemas.
    return Loop(Vault(root), Provider(), tier="contribute",
                extras={"use_tool_bundles": False})


def test_older_results_lose_their_envelope_and_are_clipped_the_recent_are_whole():
    lp = make_loop()
    big = {"results": ["x" * 400] * 10, "session": {"phase": "search", "open_items": ["a"] * 50}}
    for i in range(KEEP_RESULTS + 24):              # a long research turn
        lp.messages.append({"role": "assistant", "content": "",
                            "tool_calls": [{"id": f"c{i}", "name": "write_note",
                                            "arguments": {"body": "y" * 2000}}]})
        lp.messages.append({"role": "tool", "tool_call_id": f"c{i}", "name": "search",
                            "content": json.dumps(big)})
    view = lp.view()
    tools = [m for m in view if m["role"] == "tool"]
    calls = [m for m in view if m.get("tool_calls")]
    assert all(m["content"] == json.dumps(big) for m in tools[-KEEP_RESULTS:])
    old = tools[0]["content"]
    assert '"session"' not in old and "older result" in old
    assert len(old) < 900
    assert len(calls[0]["tool_calls"][0]["arguments"]["body"]) < 400
    assert calls[-1]["tool_calls"][0]["arguments"]["body"] == "y" * 2000
    assert lp.messages[1]["content"] == json.dumps(big)          # the log itself is whole
    assert sum(len(json.dumps(m)) for m in view) < \
        sum(len(json.dumps(m)) for m in lp.messages) / 2


def test_upkeep_tools_are_not_offered_while_a_session_is_working():
    lp = make_loop()
    outside = {t.name for t in lp.tools()}
    assert "vault_commit" in outside and "doctor" in outside
    lp.call("open_session", {"purpose": "explore", "question": "q"})
    working = {t.name for t in lp.tools()}
    assert "vault_commit" not in working and "doctor" not in working
    assert {"web_search", "ingest", "advance", "capabilities"} <= working
    assert not working & loop_mod.UPKEEP_TOOLS


def test_source_text_read_before_the_bookkeeping_is_still_whole_when_the_answer_is_written():
    """F-B4-8: after a session read code from an outside graph, checkpoint / advance /
    record_* / close_* pushed the reads out of the KEEP_RESULTS window, and the Lead wrote
    its synthesis from a 700-char envelope. The newest evidence reads stay whole."""
    from resource_librarian.loop import KEEP_EVIDENCE
    lp = make_loop()
    body = {"chunks": [{"text": "def run_checks(rows):\n" + "    pass\n" * 300}],
            "session": {"phase": "search"}}
    reads = ["get_note", "mcp__geo-grapher__get_entity_content", "read_source_section",
             "mcp__geo-grapher__get_entity_content", "read_project"]
    upkeep = ["checkpoint", "research_round", "advance", "decide", "record_assumptions",
              "advance", "record_synthesis", "write_note", "close_brief", "close_session"]
    for i, name in enumerate(reads + upkeep):
        lp.messages.append({"role": "assistant", "content": "",
                            "tool_calls": [{"id": f"c{i}", "name": name, "arguments": {}}]})
        lp.messages.append({"role": "tool", "tool_call_id": f"c{i}", "name": name,
                            "content": json.dumps(body)})
    tools = [m for m in lp.view() if m["role"] == "tool"]
    whole = [m["name"] for m in tools[:len(reads)] if "older result" not in m["content"]]
    assert whole == reads[-KEEP_EVIDENCE:]                       # the newest reads, whole
    kept = next(m for m in tools if m["name"] == "read_project")["content"]
    assert "def run_checks" in kept and "    pass\n" * 300 in json.loads(kept)["chunks"][0]["text"]
    assert '"session"' not in kept                                # the envelope still goes
    assert "older result" in tools[0]["content"]                  # the oldest read is clipped
    upkeep_views = tools[len(reads):]
    assert all(m["content"] == json.dumps(body) for m in upkeep_views[-6:])
    assert all("older result" in m["content"] for m in upkeep_views[:-6])
