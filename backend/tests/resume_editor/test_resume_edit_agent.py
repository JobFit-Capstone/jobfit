import asyncio
from types import SimpleNamespace
from uuid import uuid4

import anthropic
import httpx

from dtos.resume_editor_dtos import ChatTurn, TargetJob
from services.resume_edit_agent import MAX_ROUNDS, TOOLS, ResumeEditAgent, build_messages


def text(value: str):
    return [SimpleNamespace(type="content_block_start"), SimpleNamespace(type="text", text=value),
            SimpleNamespace(type="content_block_stop", content_block=SimpleNamespace(type="text"))]


def tool(tool_id: str, name: str, payload: dict):
    block = SimpleNamespace(type="tool_use", id=tool_id, name=name, input=payload)
    return block, [SimpleNamespace(type="content_block_start"),
                   SimpleNamespace(type="content_block_stop", content_block=block)]


def response(stop_reason: str, *parts):
    """A scripted streamed response: (events, final message)."""
    events, content = [], []
    for part in parts:
        if isinstance(part, tuple):
            block, block_events = part
            content.append(block)
            events += block_events
        else:
            events += part
            content.append(SimpleNamespace(type="text"))
    return events, SimpleNamespace(stop_reason=stop_reason, content=content)


class FakeStream:
    def __init__(self, events, final, error=None):
        self.events, self.final, self.error = events, final, error

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def __aiter__(self):
        for event in self.events:
            yield event
        if self.error:
            raise self.error

    async def get_final_message(self):
        return self.final


class FakeClient:
    def __init__(self, *scripted):
        self.scripted = list(scripted)
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self.stream))

    def stream(self, **kwargs):
        # Copy the messages: the agent appends to the same list later.
        self.requests.append({**kwargs, "messages": list(kwargs["messages"])})
        events, final, *error = self.scripted.pop(0)
        return FakeStream(events, final, *error)


def run(agent, document, message="Clean it up", history=(), jobs=()):
    async def collect():
        return [event async for event in agent.run(document, message, list(history), list(jobs))]
    return asyncio.run(collect())


def test_provider_error_logging_excludes_response_body(sample_document, caplog):
    pii = "PRIVATE RESUME pii@example.test 555-123-4567"
    error = anthropic.BadRequestError(pii, response=httpx.Response(
        400, request=httpx.Request("POST", "https://example.test")), body={"error": pii})
    client = FakeClient(([], None, error))
    events = run(ResumeEditAgent(client, "test"), sample_document)
    assert any(event["type"] == "error" for event in events)
    assert pii not in caplog.text
    assert "status=400" in caplog.text
    assert all(record.exc_info is None for record in caplog.records)


def test_edits_stream_as_each_tool_call_completes(sample_document):
    client = FakeClient(
        response(
            "tool_use",
            tool("t1", "update_block", {"block_id": "b8", "text": "Built REST APIs.", "reason": "Tightened"}),
            tool("t2", "delete_block", {"block_id": "b9", "reason": "Redundant"}),
        ),
        response("end_turn", text("Tightened your experience section.")),
    )

    events = run(ResumeEditAgent(client, "claude-test"), sample_document)

    # The first edit is reported as soon as the next block starts.
    assert [event["type"] for event in events] == ["edit", "edit", "text", "done"]
    first, second = events[0]["edit"], events[1]["edit"]
    assert (first["action"], first["block_id"], first["block"]["text"]) == ("update", "b8", "Built REST APIs.")
    assert first["before"]["text"].startswith("Built REST endpoints that connect")
    assert (second["action"], second["after_id"]) == ("delete", "b8")

    done = events[-1]
    assert done["reply"] == "Tightened your experience section."
    texts = {block["id"]: block["text"] for block in done["document"]["blocks"]}
    assert texts["b8"] == "Built REST APIs." and "b9" not in texts

    # The second request carries the tool results for both calls, in order.
    tool_results = client.requests[1]["messages"][-1]["content"]
    assert [(r["tool_use_id"], r["is_error"]) for r in tool_results] == [("t1", False), ("t2", False)]
    assert tool_results[0]["content"] == "Updated. Now: b8 (bullet): Built REST APIs."


def test_invalid_tool_calls_return_errors_to_claude_without_changing_the_document(sample_document):
    client = FakeClient(
        response(
            "tool_use",
            tool("t1", "update_block", {"block_id": "b99", "text": "x", "reason": "r"}),
            tool("t2", "insert_block", {"after_id": "b1", "kind": "heading", "text": "x", "reason": "r"}),
            tool("t3", "update_block", {"block_id": "b8", "reason": "r"}),
        ),
        response("end_turn", text("Done.")),
    )

    events = run(ResumeEditAgent(client, "claude-test"), sample_document)

    assert [event["type"] for event in events] == ["text", "done"]
    assert events[-1]["document"] == sample_document.model_dump()
    results = client.requests[1]["messages"][-1]["content"]
    assert all(result["is_error"] for result in results)
    assert "No block has id 'b99'" in results[0]["content"]
    assert "kind" in results[1]["content"]
    assert "at least one of text, meta, or kind" in results[2]["content"]


def test_save_resume_tool_emits_a_save_event_after_the_edits(sample_document):
    client = FakeClient(
        response(
            "tool_use",
            tool("t1", "update_block", {"block_id": "b1", "text": "Jane Q. Doe", "reason": "Full name"}),
            tool("t2", "save_resume", {"filename": "Jane Doe - Acme"}),
        ),
        response("end_turn", text("Saved.")),
    )

    events = run(ResumeEditAgent(client, "claude-test"), sample_document)

    assert [event["type"] for event in events] == ["edit", "text", "save", "done"]
    assert events[2] == {"type": "save", "filename": "Jane Doe - Acme"}


def test_a_tool_call_cut_off_by_max_tokens_is_not_applied(sample_document):
    client = FakeClient(response(
        "max_tokens",
        tool("t1", "update_block", {"block_id": "b8", "text": "Complete edit.", "reason": "r"}),
        tool("t2", "update_block", {"block_id": "b9", "text": "Truncated mid", "reason": "r"}),
    ))

    events = run(ResumeEditAgent(client, "claude-test"), sample_document)

    assert [event["type"] for event in events] == ["edit", "error", "done"]
    texts = {block["id"]: block["text"] for block in events[-1]["document"]["blocks"]}
    assert texts["b8"] == "Complete edit."
    assert texts["b9"] == sample_document.blocks[8].text
    assert len(client.requests) == 1


def test_api_errors_end_the_turn_with_a_friendly_message(sample_document):
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    error = anthropic.RateLimitError("rate limited", response=httpx.Response(429, request=request), body=None)
    client = FakeClient((*response("end_turn", text("Partial")), error))

    events = run(ResumeEditAgent(client, "claude-test"), sample_document)

    assert [event["type"] for event in events] == ["text", "error", "done"]
    assert "busy" in events[1]["message"]


def test_request_keeps_system_prompt_and_tools_fixed_and_document_in_the_last_message(sample_document):
    client = FakeClient(response("end_turn", text("Hi")))
    job = TargetJob(id=uuid4(), title="Backend Engineer", company="Acme", location=None,
                    description="Build APIs in Python.")
    history = [ChatTurn(role="assistant", content="Welcome"), ChatTurn(role="user", content="Hi"),
               ChatTurn(role="assistant", content="Hello")]

    run(ResumeEditAgent(client, "claude-test"), sample_document, "Tailor it", history, [job])

    request = client.requests[0]
    assert request["model"] == "claude-test"
    assert request["thinking"] == {"type": "adaptive"}
    assert request["fallbacks"] == "default"
    assert all(t["eager_input_streaming"] for t in request["tools"])
    messages = request["messages"]
    # A leading assistant turn is dropped: the conversation must start with the user.
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]
    last = messages[-1]["content"]
    assert "b8 (bullet): Built REST endpoints" in last
    assert '<job title="Backend Engineer" company="Acme">' in last
    assert last.endswith("<user_request>\nTailor it\n</user_request>")


def test_tool_schemas_match_input_models():
    names = {t["name"] for t in TOOLS}
    assert names == {"update_block", "insert_block", "delete_block", "move_block", "save_resume", "ask_user"}
    for t in TOOLS:
        assert t["input_schema"]["additionalProperties"] is False


def test_build_messages_without_jobs_has_no_job_block(sample_document):
    [message] = build_messages(sample_document, "Hi", [], [])
    assert "<target_jobs>" not in message["content"]


def test_loop_stops_after_the_round_limit(sample_document):
    calls = [
        response("tool_use", tool(f"t{index}", "update_block",
                                  {"block_id": "b1", "text": f"Name {index}", "reason": "r"}))
        for index in range(MAX_ROUNDS + 1)
    ]
    client = FakeClient(*calls)

    events = run(ResumeEditAgent(client, "claude-test"), sample_document)

    assert events[-2]["type"] == "error" and "too many steps" in events[-2]["message"]
    assert len(client.requests) == MAX_ROUNDS


def test_ask_user_ends_the_turn_after_applying_earlier_edits(sample_document):
    questions = [
        {"question": "Have you used Kubernetes?", "options": ["Yes, at work", "Only in projects", "No"]},
        {"question": "How many users did the API serve?"},
    ]
    client = FakeClient(response(
        "tool_use",
        text("I tightened your summary. Two questions before I tailor the rest:"),
        tool("t1", "update_block", {"block_id": "b4", "text": "Backend engineer.", "reason": "Tightened"}),
        tool("t2", "ask_user", {"questions": questions}),
    ))

    events = run(ResumeEditAgent(client, "claude-test"), sample_document, "Tailor it")

    assert [event["type"] for event in events] == ["text", "edit", "questions", "done"]
    assert events[2]["questions"] == [
        {"question": "Have you used Kubernetes?", "options": ["Yes, at work", "Only in projects", "No"]},
        {"question": "How many users did the API serve?", "options": []},
    ]
    done = events[-1]
    assert done["reply"].startswith("I tightened your summary.")
    assert {b["id"]: b["text"] for b in done["document"]["blocks"]}["b4"] == "Backend engineer."
    # The question waits for the user: the loop does not continue on its own.
    assert len(client.requests) == 1


def test_invalid_questions_are_returned_to_claude_and_the_turn_continues(sample_document):
    too_many = [{"question": f"Question {index}?"} for index in range(4)]
    client = FakeClient(
        response("tool_use", tool("t1", "ask_user", {"questions": too_many})),
        response("end_turn", text("Done.")),
    )

    events = run(ResumeEditAgent(client, "claude-test"), sample_document)

    assert [event["type"] for event in events] == ["text", "done"]
    [result] = client.requests[1]["messages"][-1]["content"]
    assert result["is_error"] and "questions" in result["content"]


def test_system_prompt_lets_user_answers_count_as_facts():
    from services.resume_edit_agent import SYSTEM_PROMPT

    assert "what the user has told you in this conversation" in SYSTEM_PROMPT
    assert "call ask_user" in SYSTEM_PROMPT
