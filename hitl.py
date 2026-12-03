import json
import sqlite3
import uuid

from datetime import datetime, timedelta, timezone
from config import STATE_DIR
from data_loader import (
    load_data,
    get_workspace_folder
)


ALLOWED_ACTIONS = {
    "create_event",
    "create_task",
    "add_expense",

    "cancel_event",
    "restore_event",
    "reschedule_event",
    "complete_task",
    "update_expense",
    "mark_item_packed",
    "send_message_simulated"
}

APPROVAL_EXPIRY_MINUTES = 30


def connect_db(mode="demo"):

    if mode not in {"demo", "personal", "professor"}:
        raise ValueError("Invalid operating mode.")

    folder = STATE_DIR / mode
    folder.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        folder / "approvals.db"
    )

    connection.row_factory = sqlite3.Row

    connection.execute("""
        CREATE TABLE IF NOT EXISTS approvals (
            id TEXT PRIMARY KEY,
            action TEXT NOT NULL,
            parameters TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            result TEXT
        )
    """)

    connection.commit()

    return connection


# Create a pending approval request

def request_action(action, parameters, mode="demo"):

    if action not in ALLOWED_ACTIONS:
        raise ValueError("Action is not permitted.")

    if not isinstance(parameters, dict):
        raise ValueError("Invalid action parameters.")

    request_id = "REQ-" + uuid.uuid4().hex[:12]

    now = datetime.now(timezone.utc)

    expiry = now + timedelta(
        minutes=APPROVAL_EXPIRY_MINUTES
    )

    connection = connect_db(mode)

    try:
        with connection:
            connection.execute("""
                INSERT INTO approvals
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                request_id,
                action,
                json.dumps(parameters),
                "pending",
                now.isoformat(),
                expiry.isoformat(),
                None
            ))
    finally:
        connection.close()

    return {
        "request_id": request_id,
        "action": action,
        "parameters": parameters,
        "status": "pending",
        "approval_required": True,
        "records_changed": False,
        "message": "Waiting for human approval."
    }


# Retrieve pending requests

def list_pending(mode="demo"):

    connection = connect_db(mode)

    now = datetime.now(timezone.utc).isoformat()

    try:
        with connection:
            connection.execute("""
                UPDATE approvals
                SET status = 'expired'
                WHERE status = 'pending'
                AND expires_at <= ?
            """, (now,))

            rows = connection.execute("""
                SELECT * FROM approvals
                WHERE status = 'pending'
                ORDER BY created_at
            """).fetchall()

        return [
            {
                **dict(row),
                "parameters": json.loads(row["parameters"])
            }
            for row in rows
        ]

    finally:
        connection.close()


# Deny a pending request

def deny_request(request_id, mode="demo"):

    connection = connect_db(mode)

    now = datetime.now(timezone.utc).isoformat()

    try:
        with connection:
            result = connection.execute("""
                UPDATE approvals
                SET status = 'denied'
                WHERE id = ?
                AND status = 'pending'
                AND expires_at > ?
            """, (request_id, now))

        return {
            "request_id": request_id,
            "status": (
                "denied" if result.rowcount == 1
                else "not available"
            ),
            "records_changed": False
        }

    finally:
        connection.close()


# Retrieve approval history

def get_history(mode="demo"):

    connection = connect_db(mode)

    try:
        rows = connection.execute("""
            SELECT * FROM approvals
            ORDER BY created_at DESC
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()
        # Execute an approved action

from threading import RLock

_action_lock = RLock()


def execute_action(action, parameters, mode):

    with _action_lock:
        return _execute_action_locked(
            action, parameters, mode
        )


def _execute_action_locked(action, parameters, mode):

    import math
    import os
    import tempfile

    from datetime import time
    from config import DATA_DIR

    if mode not in {"demo", "personal", "professor"}:
        raise ValueError("Invalid operating mode.")

    if action not in ALLOWED_ACTIONS:
        raise ValueError("Action is not permitted.")



    if action == "create_event":

        from datetime import date
        from tools import get_schedule

        if set(parameters) != {
            "title", "date", "start", "end"
        }:
            raise ValueError("Invalid event details.")

        title = parameters["title"].strip()

        if not title or len(title) > 120:
            raise ValueError("Invalid event title.")

        target = date.fromisoformat(parameters["date"])

        start = time.fromisoformat(parameters["start"])
        end = time.fromisoformat(parameters["end"])

        if start >= end:
            raise ValueError("End time must be after start time.")

        current = get_schedule(target.isoformat(), mode)

        for other in current["events"]:

            other_start = time.fromisoformat(other["start"])
            other_end = time.fromisoformat(other["end"])

            if max(start, other_start) < min(end, other_end):
                raise ValueError(
                    "This event overlaps with " + other["title"]
                )

        dataset = "schedule"
        data = load_data(dataset, mode)

        from calendar_input import classify_event
        data["events"].append({
            "id": "EV-" + uuid.uuid4().hex[:12],
            "title": title,
            "category": classify_event(title),
            "date": target.isoformat(),
            "start": start.strftime("%H:%M"),
            "end": end.strftime("%H:%M"),
            "priority": "medium",
            "flexible": True
        })

        message = title + " added to your planner."

    elif action == "create_task":

        from datetime import date

        if set(parameters) != {"title", "deadline"}:
            raise ValueError("Invalid task details.")

        title = parameters["title"].strip()

        if not title or len(title) > 120:
            raise ValueError("Invalid task title.")

        deadline = date.fromisoformat(
            parameters["deadline"]
        ).isoformat()

        dataset = "tasks"
        data = load_data(dataset, mode)

        if any(
            task["title"].casefold() == title.casefold()
            and task["deadline"] == deadline
            and task["status"] == "pending"
            for task in data["tasks"]
        ):
            raise ValueError("This task already exists.")

        data["tasks"].append({
            "id": "TASK-" + uuid.uuid4().hex[:12],
            "title": title,
            "category": "personal",
            "deadline": deadline,
            "estimated_minutes": 30,
            "priority": "medium",
            "status": "pending"
        })

        message = title + " added to your tasks."

    elif action == "add_expense":

        if set(parameters) != {"category", "amount"}:
            raise ValueError("Invalid expense details.")

        amount = parameters["amount"]

        if (
            isinstance(amount, bool)
            or not isinstance(amount, (int, float))
            or not math.isfinite(amount)
            or amount <= 0
        ):
            raise ValueError("Invalid expense amount.")

        dataset = "finances"
        data = load_data(dataset, mode)

        matches = [
            expense for expense in data["expenses"]
            if expense["category"].casefold()
            == parameters["category"].casefold()
        ]

        if len(matches) != 1:
            raise ValueError("Expense category not found.")

        matches[0]["amount"] = round(
            matches[0]["amount"] + amount,
            2
        )

        message = (
            f"${amount:.2f} added to "
            + matches[0]["category"]
            + "."
        )

    elif action in {"cancel_event", "restore_event"}:


        from datetime import date

        if set(parameters) != {"event_id", "target_date"}:
            raise ValueError("Invalid event parameters.")

        target = date.fromisoformat(
            parameters["target_date"]
        )

        dataset = "schedule"
        data = load_data(dataset, mode)

        matches = [
            event for event in data["events"]
            if event["id"] == parameters["event_id"]
        ]

        if len(matches) != 1:
            raise ValueError("Event not uniquely identified.")

        event = matches[0]

        if not event.get("flexible", False):
            raise ValueError("Fixed events are protected.")

        original_date = date.fromisoformat(event["date"])

        recurring = event.get("recurrence") == "daily"

        if recurring:

            if target < original_date:
                raise ValueError("Occurrence does not exist.")

        elif target != original_date:
            raise ValueError("Event date does not match.")

        excluded = event.setdefault("excluded_dates", [])

        cancelled = (
            target.isoformat() in excluded
            if recurring
            else event.get("cancelled", False)
        )

        if action == "cancel_event":

            if cancelled:
                raise ValueError("Already cancelled.")

            if recurring:

                excluded.append(target.isoformat())
                excluded.sort()

            else:

                event["cancelled"] = True

            message = "Event occurrence cancelled."

        else:

            if not cancelled:
                raise ValueError("Event is not cancelled.")

            from tools import get_schedule

            current = get_schedule(
                target.isoformat(),
                mode
            )

            start = time.fromisoformat(event["start"])
            end = time.fromisoformat(event["end"])

            if start >= end:
                raise ValueError("Invalid event timing.")

            for other in current["events"]:

                if other["id"] == event["id"]:
                    continue

                other_start = time.fromisoformat(
                    other["start"]
                )

                other_end = time.fromisoformat(
                    other["end"]
                )

                if max(start, other_start) < min(
                    end, other_end
                ):
                    raise ValueError(
                        "Cannot restore this event because it overlaps with "
                        + other["title"] + "."
                    )

            if recurring:

                excluded.remove(target.isoformat())

            else:

                event["cancelled"] = False

            message = "Event occurrence restored."

    elif action == "reschedule_event":


        dataset = "schedule"
        data = load_data(dataset, mode)

        event = next(
            (e for e in data["events"]
             if e["id"] == parameters["event_id"]),
            None
        )

        if event is None:
            raise ValueError("Event not found.")

        if not event["flexible"]:
            raise ValueError("Fixed events cannot be rescheduled.")

        if event.get("cancelled", False):
            raise ValueError("Restore the event before rescheduling.")


        if event.get("recurrence"):
            raise ValueError(
                "Recurring events require separate handling."
            )

        start = time.fromisoformat(parameters["new_start"])
        end = time.fromisoformat(parameters["new_end"])

        if start >= end:
            raise ValueError("Invalid event timing.")

        # Recheck conflicts immediately before execution.

        from tools import get_schedule

        current_schedule = get_schedule(
            event["date"],
            mode
        )

        for other in current_schedule["events"]:

            if other["id"] == event["id"]:
                continue

            other_start = time.fromisoformat(
                other["start"]
            )

            other_end = time.fromisoformat(
                other["end"]
            )

            if other_start >= other_end:

                raise ValueError(
                    "Existing event has invalid timing."
                )

            if max(start, other_start) < min(
                end, other_end
            ):

                raise ValueError(
                    "Scheduling conflict detected. "
                    "The approved change cannot be executed."
                )

        event["start"] = start.strftime("%H:%M")
        event["end"] = end.strftime("%H:%M")

        message = "Event rescheduled successfully."

    elif action == "complete_task":

        dataset = "tasks"
        data = load_data(dataset, mode)

        task = next(
            (t for t in data["tasks"]
             if t["id"] == parameters["task_id"]),
            None
        )

        if task is None:
            raise ValueError("Task not found.")

        task["status"] = "completed"

        message = "Task marked as completed."

    elif action == "update_expense":

        dataset = "finances"
        data = load_data(dataset, mode)

        amount = parameters["amount"]

        if (
            isinstance(amount, bool)
            or not isinstance(amount, (int, float))
            or not math.isfinite(amount)
            or amount < 0
        ):
            raise ValueError("Invalid expense amount.")

        expense = next(
            (e for e in data["expenses"]
             if e["category"].lower()
             == parameters["category"].lower()),
            None
        )

        if expense is None:
            raise ValueError("Expense category not found.")

        expense["amount"] = round(amount, 2)

        message = "Expense record updated successfully."

    elif action == "mark_item_packed":

        dataset = "travel"
        data = load_data(dataset, mode)

        item = next(
            (i for i in data["packing_checklist"]
             if i["item"].lower()
             == parameters["item"].lower()),
            None
        )

        if item is None:
            raise ValueError("Packing item not found.")

        item["packed"] = True

        message = "Item marked as packed."

    elif action == "send_message_simulated":

        message = parameters.get("message", "")

        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")

        return {
            "status": "executed",
            "message": "Message sending simulated successfully.",
            "real_message_sent": False,
            "records_changed": False
        }

    folder = get_workspace_folder(mode)

    path = folder / f"{dataset}.json"

    # Save safely using a temporary file

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=folder,
        delete=False
    ) as file:

        temporary_path = file.name
        json.dump(data, file, indent=4)

    try:
        os.replace(temporary_path, path)
    finally:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)


    # Verify the saved record before reporting success.

    if load_data(dataset, mode) != data:
        raise RuntimeError("Saved record verification failed.")

    if action in {"cancel_event", "restore_event"}:

        from tools import get_schedule

        visible = any(
            item["id"] == parameters["event_id"]
            for item in get_schedule(
                parameters["target_date"],
                mode
            )["events"]
        )

        if visible != (action == "restore_event"):
            raise RuntimeError("Occurrence verification failed.")

    return {
        "status": "executed",
        "message": message,
        "records_changed": True
    }


# Approve a pending request

def approve_request(request_id, mode="demo"):

    connection = connect_db(mode)

    now = datetime.now(timezone.utc).isoformat()

    try:

        # Claim the request before executing it

        with connection:

            result = connection.execute("""
                UPDATE approvals
                SET status = 'executing'
                WHERE id = ?
                AND status = 'pending'
                AND expires_at > ?
            """, (request_id, now))

        if result.rowcount != 1:

            return {
                "request_id": request_id,
                "status": "not available",
                "message": "Request is no longer pending.",
                "records_changed": False
            }

        row = connection.execute("""
            SELECT * FROM approvals
            WHERE id = ?
        """, (request_id,)).fetchone()

        try:

            result = execute_action(
                row["action"],
                json.loads(row["parameters"]),
                mode
            )

            final_status = "executed"

        except ValueError as error:

            from guardrails import redact_sensitive

            final_status = "failed"

            result = {
                "status": "failed",
                "message": redact_sensitive(str(error)),
                "records_changed": False
            }

        except Exception:

            final_status = "failed"

            result = {
                "status": "failed",
                "message": (
                    "I couldn't verify the approved change. "
                    "Please check the planner before retrying."
                ),
                "records_changed": None
            }

        with connection:

            connection.execute("""
                UPDATE approvals
                SET status = ?, result = ?
                WHERE id = ?
            """, (
                final_status,
                json.dumps(result),
                request_id
            ))

        return {
            "request_id": request_id,
            **result
        }

    finally:
        connection.close()