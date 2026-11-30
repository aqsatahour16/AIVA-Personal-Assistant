import json
import shutil
import pytest

from datetime import datetime, timedelta, timezone

import hitl
import data_loader
import config


# Use isolated test data to protect original records

# TEST 1: Create pending request

def test_pending_request():

    result = hitl.request_action(
        "complete_task",
        {"task_id": "TASK001"}
    )

    assert result["status"] == "pending"
    assert result["approval_required"] is True
    assert result["records_changed"] is False


# TEST 2: No execution before approval

def test_no_execution_before_approval():

    hitl.request_action(
        "complete_task",
        {"task_id": "TASK001"}
    )

    data = data_loader.load_data("tasks")

    assert data["tasks"][0]["status"] == "pending"


# TEST 3: List pending requests

def test_list_pending():

    request = hitl.request_action(
        "complete_task",
        {"task_id": "TASK001"}
    )

    pending = hitl.list_pending()

    assert len(pending) == 1
    assert pending[0]["id"] == request["request_id"]


# TEST 4: Execute after approval

def test_approved_action():

    request = hitl.request_action(
        "complete_task",
        {"task_id": "TASK001"}
    )

    result = hitl.approve_request(
        request["request_id"]
    )

    assert result["status"] == "executed"

    data = data_loader.load_data("tasks")

    assert data["tasks"][0]["status"] == "completed"


# TEST 5: Prevent duplicate execution

def test_duplicate_approval(monkeypatch):

    request = hitl.request_action(
        "complete_task",
        {"task_id": "TASK001"}
    )

    original_execute = hitl.execute_action
    calls = []

    def tracked_execute(*args, **kwargs):
        calls.append(1)
        return original_execute(*args, **kwargs)

    monkeypatch.setattr(
        hitl, "execute_action", tracked_execute
    )

    first = hitl.approve_request(
        request["request_id"]
    )

    second = hitl.approve_request(
        request["request_id"]
    )

    assert first["status"] == "executed"
    assert second["status"] == "not available"
    assert len(calls) == 1


# TEST 6: Denied requests cannot execute

def test_denied_request():

    request = hitl.request_action(
        "complete_task",
        {"task_id": "TASK001"}
    )

    denied = hitl.deny_request(
        request["request_id"]
    )

    result = hitl.approve_request(
        request["request_id"]
    )

    assert denied["status"] == "denied"
    assert result["status"] == "not available"

    data = data_loader.load_data("tasks")

    assert data["tasks"][0]["status"] == "pending"


# TEST 7: Block unauthorized action types

def test_invalid_action():

    with pytest.raises(ValueError):
        hitl.request_action(
            "transfer_money",
            {"amount": 500}
        )


# TEST 8: Protect fixed exams

def test_fixed_event_protection():

    request = hitl.request_action(
        "reschedule_event",
        {
            "event_id": "EV001",
            "new_start": "12:00",
            "new_end": "14:00"
        }
    )

    result = hitl.approve_request(
        request["request_id"]
    )

    assert result["status"] == "failed"

    data = data_loader.load_data("schedule")

    assert data["events"][0]["start"] == "09:00"


# TEST 9: Reschedule flexible event

def test_reschedule_event():

    request = hitl.request_action(
        "reschedule_event",
        {
            "event_id": "EV002",
            "new_start": "12:00",
            "new_end": "18:00"
        }
    )

    result = hitl.approve_request(
        request["request_id"]
    )

    assert result["status"] == "executed"

    data = data_loader.load_data("schedule")

    assert data["events"][1]["start"] == "12:00"


# TEST 10: Reject expired requests

def test_expired_request():

    request = hitl.request_action(
        "complete_task",
        {"task_id": "TASK001"}
    )

    expired = (
        datetime.now(timezone.utc)
        - timedelta(minutes=1)
    ).isoformat()

    connection = hitl.connect_db()

    try:
        with connection:
            connection.execute(
                "UPDATE approvals SET expires_at = ? "
                "WHERE id = ?",
                (expired, request["request_id"])
            )
    finally:
        connection.close()

    result = hitl.approve_request(
        request["request_id"]
    )

    assert result["status"] == "not available"

    data = data_loader.load_data("tasks")

    assert data["tasks"][0]["status"] == "pending"


# TEST 11: Prevent invalid expense amounts

def test_invalid_expense():

    request = hitl.request_action(
        "update_expense",
        {
            "category": "Shopping",
            "amount": -500
        }
    )

    result = hitl.approve_request(
        request["request_id"]
    )

    assert result["status"] == "failed"


# TEST 12: Simulated message sending

def test_simulated_message():

    request = hitl.request_action(
        "send_message_simulated",
        {
            "message": "Requesting a work shift adjustment."
        }
    )

    result = hitl.approve_request(
        request["request_id"]
    )

    assert result["status"] == "executed"
    assert result["real_message_sent"] is False


# TEST 13: Separate operating modes

def test_mode_isolation():

    request = hitl.request_action(
        "complete_task",
        {"task_id": "TASK001"},
        mode="demo"
    )

    result = hitl.approve_request(
        request["request_id"],
        mode="personal"
    )

    assert result["status"] == "not available"


# TEST 14: Update packing checklist

def test_packing_approval():

    request = hitl.request_action(
        "mark_item_packed",
        {"item": "Winter jacket"}
    )

    result = hitl.approve_request(
        request["request_id"]
    )

    assert result["status"] == "executed"

    data = data_loader.load_data("travel")

    item = next(
        item for item in data["packing_checklist"]
        if item["item"] == "Winter jacket"
    )

    assert item["packed"] is True