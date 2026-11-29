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
    assert not offered & {"open_brief", "decide", "write_note", "edit_note", "ingest"}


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
