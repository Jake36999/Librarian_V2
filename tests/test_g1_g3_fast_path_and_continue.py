"""Track G1 (a plain question has a read-only path) and G3 (continue shows one short line)."""
import json

from resource_librarian import providers, tools  # noqa: F401
from resource_librarian.agent_runtime import bundle_selection
from resource_librarian.loop import Loop
from resource_librarian.providers import Reply, ToolCall


def test_with_no_session_a_plain_question_has_the_read_tools_and_no_write_approval_tools():
    offered = {s.name for s in bundle_selection("contribute", "").offered}
    # Reads for a cited answer, next to the session tools that a research request still uses.
    assert {"search", "get_note", "read_source_section", "verify_source_pages"} <= offered
    assert "open_session" in offered
    # No brief, no decision and no write: those need a session and a phase.
    assert not offered & {"open_brief", "decide", "write_note", "edit_note"}
    # Bringing a folder in is the `ingest-folder` pipeline: no session, and so no brief, is needed.
    assert {"run_pipeline", "folder_survey", "folder_overview", "ingest"} <= offered


def test_a_plain_question_is_answered_in_one_turn_from_a_search(vault):
    replies = [Reply(tool_calls=[ToolCall("1", "search", {"query": "hippo"})]),
               Reply(text="HippoRAG is not in this library yet.")]
    provider = providers.Scripted(lambda system, messages, tools: replies.pop(0))
    loop = Loop(vault, provider, on_event=lambda event: None)
    turn = loop.send("what does the library say about HippoRAG?")
    assert turn.reply.startswith("HippoRAG") and turn.steps == 2
    assert not turn.calls[0].get("refused")                    # the read ran with no session open
    assert not loop.ctx.session                                # and opened none


def test_a_continue_shows_one_short_line_while_the_model_gets_the_instruction(vault):
    events = []
    provider = providers.Scripted(lambda system, messages, tools: Reply(text="Carried on."))
    loop = Loop(vault, provider, on_event=events.append)
    instruction = "Continue the current research session from its next step."
    loop.send(instruction, display="Continued the session")
    assert events[0] == {"type": "user", "text": "Continued the session"}
    sent = provider.calls[0]["messages"]
    assert any(instruction in json.dumps(m) for m in sent)      # the model still sees it
    assert not any("Continued the session" in json.dumps(m) for m in sent)


def test_a_none_answer_is_not_asked_again_for_the_next_brief(vault):
    from resource_librarian.registry import REGISTRY
    from resource_librarian.session import SessionStore  # noqa: F401
    loop = Loop(vault, providers.Scripted(lambda s, m, t: Reply(text="x")), on_event=lambda e: None)
    ctx = loop.ctx
    assert not REGISTRY.call("open_session", {"purpose": "explore"}, ctx).get("error")
    session = None
    from resource_librarian.tools.sessions import _session, _thread_said_none
    session = _session(ctx)
    assert not _thread_said_none(session)
    session.questions.append({"id": "q1", "question": "x", "kind": "disqualifier", "answer": "none"})
    assert _thread_said_none(session)


def test_the_folder_dialog_returns_a_chosen_path_a_cancel_or_why_it_cannot(monkeypatch):
    from types import SimpleNamespace
    from resource_librarian import folder_picker
    answer = {}
    monkeypatch.setattr(folder_picker, "_run", lambda command, env, timeout: SimpleNamespace(**answer))
    answer.update(stdout="D:\\Techno\n", returncode=0)
    assert folder_picker.pick_folder() == {"path": "D:/Techno"}
    answer.update(stdout="", returncode=0)
    assert folder_picker.pick_folder() == {"cancelled": True}
    answer.update(stdout="", returncode=1)                       # every dialog failed
    assert "unavailable" in folder_picker.pick_folder()


def test_the_windows_picker_is_the_explorer_folder_dialog():
    from resource_librarian import folder_picker
    assert "IFileOpenDialog" in folder_picker._WINDOWS_PICKER and "0x20" in folder_picker._WINDOWS_PICKER


def test_an_ingest_starts_as_a_conversation_not_a_gate():
    import pytest
    from resource_librarian.ingest_start import ingest_request
    text, display = ingest_request("D:\Techno\\", "my recent uni work; Design Theory is external research")
    assert "`D:/Techno`" in text and 'inputs={"path": "D:/Techno"}' in text
    assert "not a gate" in text and "nothing to add, go ahead" in text
    assert "Design Theory is external research" in text                 # the person's words reach the Lead
    assert display.startswith("Ingest D:/Techno") and "run_pipeline" not in display
    with pytest.raises(ValueError):
        ingest_request("  ")


def test_a_conversation_with_no_session_survives_a_restart(vault):
    events = []
    provider = providers.Scripted(lambda system, messages, tools: Reply(text="Anything I should know about it?"))
    loop = Loop(vault, provider, on_event=events.append)
    loop.send("ingest D:/Techno", display="Ingest D:/Techno")
    assert loop.load_conversation() == [{"role": "user", "text": "Ingest D:/Techno"},
                                        {"role": "assistant", "text": "Anything I should know about it?"}]
    again = Loop(vault, provider, on_event=events.append)        # a restarted Core reads the same file
    assert [r["role"] for r in again.load_conversation()] == ["user", "assistant"]
    again.clear_conversation()
    assert again.load_conversation() == []
