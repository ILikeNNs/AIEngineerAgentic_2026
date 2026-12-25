import os
from unittest.mock import MagicMock

import pytest

PROJECT = "GoogleCalendar_scheduler"


def _identity_tool(func):
    """Stand-in for langchain's @tool: keeps the plain function callable."""
    return func


@pytest.fixture
def tools(load_module):
    return load_module(PROJECT, "tools", {
        "langchain_core.tools": {"tool": _identity_tool},
        "googleapiclient.discovery": {"build": MagicMock()},
        "google_auth_oauthlib.flow": {"InstalledAppFlow": MagicMock()},
        "google.auth.transport.requests": {"Request": MagicMock()},
    })


class FakeCommand:
    def __init__(self, resume=None):
        self.resume = resume


@pytest.fixture
def scheduler_main(load_module):
    return load_module(PROJECT, "main", {
        "langgraph.types": {"Command": FakeCommand},
        "agent": {"build_scheduler_agent": MagicMock()},
        "dotenv": {"load_dotenv": lambda **kwargs: None},
    })


TOOL_CALL = {
    "id": "call_1",
    "name": "create_calendar_event",
    "args": {
        "summary": "Sync Meeting",
        "start_time": "2026-08-10T14:00:00Z",
        "end_time": "2026-08-10T15:00:00Z",
        "description": "weekly sync",
    },
}


# ---------------- tools.py ----------------

def test_credential_paths_are_next_to_the_script(tools):
    project_dir = os.path.dirname(os.path.abspath(tools.__file__))
    assert os.path.dirname(tools.TOKEN_FILE) == project_dir
    assert os.path.dirname(tools.CREDENTIALS_FILE) == project_dir
    assert os.path.basename(tools.TOKEN_FILE) == "token.pickle"
    assert os.path.basename(tools.CREDENTIALS_FILE) == "credentials.json"


def test_format_conflict_timed_event(tools):
    event = {"summary": "Standup", "start": {"dateTime": "2026-08-10T14:00:00Z"}}
    assert tools.format_conflict(event) == "Standup (2026-08-10T14:00:00Z)"


def test_format_conflict_all_day_event_uses_date(tools):
    event = {"summary": "Holiday", "start": {"date": "2026-08-10"}}
    assert tools.format_conflict(event) == "Holiday (2026-08-10)"


def test_format_conflict_missing_fields(tools):
    assert tools.format_conflict({}) == "(no title) (unknown time)"


def _service_with_events(events):
    service = MagicMock()
    service.events.return_value.list.return_value.execute.return_value = {"items": events}
    return service


def test_check_availability_free_slot(tools, monkeypatch):
    service = _service_with_events([])
    monkeypatch.setattr(tools, "get_calendar_service", lambda: service)

    result = tools.check_availability("2026-08-10T14:00:00Z", "2026-08-10T15:00:00Z")

    assert result.startswith("STATUS: AVAILABLE")
    service.events.return_value.list.assert_called_once_with(
        calendarId="primary",
        timeMin="2026-08-10T14:00:00Z",
        timeMax="2026-08-10T15:00:00Z",
        singleEvents=True,
    )


def test_check_availability_reports_all_day_conflicts(tools, monkeypatch):
    service = _service_with_events([
        {"summary": "Holiday", "start": {"date": "2026-08-10"}},
        {"summary": "Standup", "start": {"dateTime": "2026-08-10T14:15:00Z"}},
    ])
    monkeypatch.setattr(tools, "get_calendar_service", lambda: service)

    result = tools.check_availability("2026-08-10T14:00:00Z", "2026-08-10T15:00:00Z")

    assert "CONFLICT DETECTED" in result
    assert "Holiday (2026-08-10)" in result
    assert "Standup (2026-08-10T14:15:00Z)" in result
    assert "None" not in result


def test_check_availability_returns_error_text_instead_of_raising(tools, monkeypatch):
    def broken():
        raise RuntimeError("auth failed")
    monkeypatch.setattr(tools, "get_calendar_service", broken)

    assert tools.check_availability("a", "b") == "Error checking calendar: auth failed"


def test_create_calendar_event_sends_expected_body(tools, monkeypatch):
    service = MagicMock()
    service.events.return_value.insert.return_value.execute.return_value = {"htmlLink": "https://cal/evt"}
    monkeypatch.setattr(tools, "get_calendar_service", lambda: service)

    result = tools.create_calendar_event("Sync", "2026-08-10T14:00:00Z", "2026-08-10T15:00:00Z", "notes")

    assert result == "Successfully created event: https://cal/evt"
    service.events.return_value.insert.assert_called_once_with(
        calendarId="primary",
        body={
            "summary": "Sync",
            "description": "notes",
            "start": {"dateTime": "2026-08-10T14:00:00Z", "timeZone": "UTC"},
            "end": {"dateTime": "2026-08-10T15:00:00Z", "timeZone": "UTC"},
        },
    )


def test_create_calendar_event_returns_error_text_instead_of_raising(tools, monkeypatch):
    def broken():
        raise RuntimeError("quota exceeded")
    monkeypatch.setattr(tools, "get_calendar_service", broken)

    assert tools.create_calendar_event("s", "a", "b") == "Failed to book event: quota exceeded"


def test_all_tools_exported(tools):
    assert tools.ALL_TOOLS == [tools.check_availability, tools.create_calendar_event]


# ---------------- main.py ----------------

def test_resume_payload_approve(scheduler_main):
    assert scheduler_main.build_resume_payload("approve", TOOL_CALL) == {"decisions": [{"type": "approve"}]}


def test_resume_payload_edit_keeps_times_and_description(scheduler_main):
    payload = scheduler_main.build_resume_payload("edit", TOOL_CALL, "Renamed")
    assert payload == {
        "decisions": [{
            "type": "edit",
            "edited_action": {
                "name": "create_calendar_event",
                "args": {
                    "summary": "Renamed",
                    "start_time": "2026-08-10T14:00:00Z",
                    "end_time": "2026-08-10T15:00:00Z",
                    "description": "weekly sync",
                },
            },
        }]
    }


def test_resume_payload_edit_defaults_missing_description(scheduler_main):
    call = {**TOOL_CALL, "args": {k: v for k, v in TOOL_CALL["args"].items() if k != "description"}}
    payload = scheduler_main.build_resume_payload("edit", call, "Renamed")
    assert payload["decisions"][0]["edited_action"]["args"]["description"] == ""


def test_resume_payload_reject_goes_through_middleware(scheduler_main):
    assert scheduler_main.build_resume_payload("reject", TOOL_CALL) == {
        "decisions": [{"type": "reject", "message": scheduler_main.REJECTION_MESSAGE}]
    }


def test_resume_payload_unknown_decision_raises(scheduler_main):
    with pytest.raises(ValueError):
        scheduler_main.build_resume_payload("maybe", TOOL_CALL)


def test_ask_for_decision_reprompts_on_typo(scheduler_main, monkeypatch):
    answers = iter(["aprove", "  APPROVE "])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(answers))

    assert scheduler_main.ask_for_decision() == "approve"


def _interrupted_agent():
    agent = MagicMock()
    pending = MagicMock(tool_calls=[TOOL_CALL])
    agent.get_state.return_value = MagicMock(next=("tools",), values={"messages": [pending]})
    agent.invoke.return_value = {"messages": [MagicMock(content="done")]}
    return agent


@pytest.mark.parametrize("answers, expected_type", [
    (["approve"], "approve"),
    (["edit", "New title"], "edit"),
    (["reject"], "reject"),
])
def test_interaction_resumes_with_command_for_every_decision(scheduler_main, monkeypatch, answers, expected_type):
    agent = _interrupted_agent()
    monkeypatch.setattr(scheduler_main, "build_scheduler_agent", lambda: agent)
    inputs = iter(answers)
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(inputs))

    scheduler_main.run_scheduler_interaction()

    resume_call = agent.invoke.call_args_list[-1]
    command = resume_call.args[0]
    assert isinstance(command, FakeCommand)
    assert command.resume["decisions"][0]["type"] == expected_type
    assert resume_call.kwargs["config"] == {"configurable": {"thread_id": "unified_session_100"}}


def test_interaction_without_interrupt_does_not_prompt(scheduler_main, monkeypatch):
    agent = MagicMock()
    agent.get_state.return_value = MagicMock(next=())
    agent.invoke.return_value = {"messages": [MagicMock(content="conflict found")]}
    monkeypatch.setattr(scheduler_main, "build_scheduler_agent", lambda: agent)
    monkeypatch.setattr("builtins.input", lambda *_: pytest.fail("should not prompt"))

    scheduler_main.run_scheduler_interaction()

    assert agent.invoke.call_count == 1
