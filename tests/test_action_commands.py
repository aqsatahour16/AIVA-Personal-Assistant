
from datetime import date, timedelta

import pytest
import hitl

from tools import get_schedule
from data_loader import load_data
from action_commands import handle_command, fast_answer


def get_gym(mode):

    return next(
        event
        for event in load_data("schedule", mode)["events"]
        if event.get("recurrence") == "daily"
        and (
            "gym" in event["title"].lower()
            or "planet fitness" in event["title"].lower()
        )
    )


def visible(event_id, target, mode):

    return any(
        event["id"] == event_id
        for event in get_schedule(target, mode)["events"]
    )


@pytest.mark.parametrize("mode", ["personal", "professor"])
def test_cancel_single_occurrence(mode):

    gym = get_gym(mode)

    target = (
        date.fromisoformat(gym["date"])
        + timedelta(days=10)
    ).isoformat()

    tomorrow = (
        date.fromisoformat(target)
        + timedelta(days=1)
    ).isoformat()

    assert visible(gym["id"], target, mode)

    request = hitl.request_action(
        "cancel_event",
        {
            "event_id": gym["id"],
            "target_date": target
        },
        mode
    )

    # Nothing changes before approval.
    assert visible(gym["id"], target, mode)

    result = hitl.approve_request(
        request["request_id"], mode
    )

    assert result["status"] == "executed"
    assert not visible(gym["id"], target, mode)
    assert visible(gym["id"], tomorrow, mode)


def test_restore_occurrence():

    mode = "professor"
    gym = get_gym(mode)

    target = (
        date.fromisoformat(gym["date"])
        + timedelta(days=30)
    ).isoformat()

    parameters = {
        "event_id": gym["id"],
        "target_date": target
    }

    request = hitl.request_action(
        "cancel_event", parameters, mode
    )

    result = hitl.approve_request(
        request["request_id"], mode
    )

    assert result["status"] == "executed"
    assert not visible(gym["id"], target, mode)

    request = hitl.request_action(
        "restore_event", parameters, mode
    )

    result = hitl.approve_request(
        request["request_id"], mode
    )

    assert result["status"] == "executed"
    assert visible(gym["id"], target, mode)


def test_denied_cancellation():

    mode = "professor"
    gym = get_gym(mode)
    target = gym["date"]

    request = hitl.request_action(
        "cancel_event",
        {
            "event_id": gym["id"],
            "target_date": target
        },
        mode
    )

    hitl.deny_request(
        request["request_id"], mode
    )

    result = hitl.approve_request(
        request["request_id"], mode
    )

    assert result["status"] == "not available"
    assert visible(gym["id"], target, mode)


def test_fixed_exam_protection():

    mode = "professor"

    event = next(
        item
        for item in load_data("schedule", mode)["events"]
        if not item.get("flexible", False)
    )

    request = hitl.request_action(
        "cancel_event",
        {
            "event_id": event["id"],
            "target_date": event["date"]
        },
        mode
    )

    result = hitl.approve_request(
        request["request_id"], mode
    )

    assert result["status"] == "failed"
    assert visible(event["id"], event["date"], mode)


def test_professor_workspace_isolation():

    gym = get_gym("professor")
    target = gym["date"]

    personal_before = load_data("schedule", "personal")
    demo_before = load_data("schedule", "demo")

    request = hitl.request_action(
        "cancel_event",
        {
            "event_id": gym["id"],
            "target_date": target
        },
        "professor"
    )

    wrong_mode = hitl.approve_request(
        request["request_id"], "personal"
    )

    assert wrong_mode["status"] == "not available"

    result = hitl.approve_request(
        request["request_id"], "professor"
    )

    assert result["status"] == "executed"
    assert not visible(gym["id"], target, "professor")
    assert load_data("schedule", "personal") == personal_before
    assert load_data("schedule", "demo") == demo_before


def test_guest_command_restricted():

    result = handle_command(
        "Remove my gym on December 12, 2026",
        "demo"
    )

    assert result["reason"] == "access_denied"


def test_natural_cancellation_command():

    mode = "professor"
    gym = get_gym(mode)

    result = handle_command(
        "Remove my gym on " + gym["date"],
        mode
    )

    assert result["reason"] == "approval_pending"
    assert result["pending"]["action"] == "cancel_event"
    assert visible(gym["id"], gym["date"], mode)


@pytest.mark.parametrize("mode", ["personal", "professor"])
def test_fast_budget_answer(mode):

    result = fast_answer(
        "How much money do I have left?",
        mode
    )

    assert result is not None
    assert result["tool"] == "analyze_budget"
    assert "$240" in result["answer"]
