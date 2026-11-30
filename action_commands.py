
import re

from datetime import date, datetime, timedelta

from data_loader import load_data, get_source

from tools import (
    analyze_budget,
    get_schedule
)

from hitl import request_action


def readable_date(value):

    parsed = date.fromisoformat(value)

    return (
        parsed.strftime("%B")
        + " "
        + str(parsed.day)
    )


def readable_time(value):

    return datetime.strptime(
        value, "%H:%M"
    ).strftime("%I:%M %p").lstrip("0")


def parse_date(value):

    value = value.strip().lower()

    value = re.sub(
        r"(?<=\d)(st|nd|rd|th)\b",
        "",
        value
    )

    value = value.replace(" of ", " ")
    value = value.removeprefix("the ")
    value = value.replace(",", "")

    if value == "today":
        return date.today().isoformat()

    if value == "tomorrow":
        return (
            date.today() + timedelta(days=1)
        ).isoformat()

    for fmt in (
        "%Y-%m-%d",
        "%B %d %Y",
        "%d %B %Y",
        "%b %d %Y",
        "%d %b %Y"
    ):

        try:
            return datetime.strptime(
                value, fmt
            ).date().isoformat()

        except ValueError:
            pass

    for fmt in (
        "%B %d",
        "%d %B",
        "%b %d",
        "%d %b"
    ):

        try:
            parsed = datetime.strptime(
                value + " " + str(date.today().year),
                fmt + " %Y"
            )

            return parsed.date().isoformat()

        except ValueError:
            pass

    raise ValueError("Please specify a valid date.")


def handle_command(question, mode):

    text = question.strip()

    text = re.sub(
        r"^(?:hey\s+)?aiva[,\s]+",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = text.rstrip("?.!")

    match = re.fullmatch(
        r"(?:please\s+)?"
        r"(remove|cancel|skip|restore)\s+"
        r"(?:my\s+|the\s+)?"
        r"(.+?)\s+"
        r"(?:(?:on|for)\s+)?"
        r"(today|tomorrow|\d{4}-\d{2}-\d{2}|"
        r"(?:the\s+)?"
        r"\d{1,2}(?:st|nd|rd|th)?\s+"
        r"(?:of\s+)?[a-z]+(?:\s+\d{4})?|"
        r"[a-z]+\s+\d{1,2}(?:st|nd|rd|th)?"
        r"(?:,?\s+\d{4})?)",
        text,
        re.IGNORECASE
    )

    if not match:

        if re.match(
            r"^(?:please\s+)?"
            r"(remove|cancel|skip|restore)\b",
            text,
            re.IGNORECASE
        ):

            return {
                "answer": (
                    "Please tell me the event and date."
                ),
                "reason": "clarification_required"
            }

        return None

    if mode not in {"personal", "professor"}:

        return {
            "answer": "Changes are restricted in Guest Demo.",
            "reason": "access_denied"
        }

    verb, title, date_text = match.groups()

    try:

        target = parse_date(date_text)

    except ValueError:

        return {
            "answer": "Which date do you mean?",
            "reason": "clarification_required"
        }

    title = title.lower().strip()

    title = re.sub(
        r"\s+(session|routine)$",
        "",
        title
    )

    data = load_data("schedule", mode)

    candidates = []

    for event in data["events"]:

        original = event["date"]

        occurs = (
            original == target
            or (
                event.get("recurrence") == "daily"
                and original <= target
            )
        )

        if not occurs:
            continue

        event_title = event["title"].lower()

        matches_title = title == event_title

        if title == "gym":

            matches_title = (
                "gym" in event_title
                or "planet fitness" in event_title
            )

        if matches_title:
            candidates.append(event)

    source = get_source("schedule", mode)

    if len(candidates) != 1:

        return {
            "answer": (
                "I couldn't identify one matching event. "
                "Please give its exact title."
            ),
            "reason": "clarification_required",
            "source": source
        }

    event = candidates[0]

    if not event.get("flexible", False):

        return {
            "answer": "That event is protected from changes.",
            "reason": "validation_failed",
            "source": source
        }

    action = (
        "restore_event"
        if verb.lower() == "restore"
        else "cancel_event"
    )

    cancelled = (
        event.get("cancelled", False)
        or target in event.get("excluded_dates", [])
    )

    if action == "cancel_event" and cancelled:

        return {
            "answer": "That session is already cancelled.",
            "reason": "answer",
            "source": source
        }

    if action == "restore_event" and not cancelled:

        return {
            "answer": "That session is already scheduled.",
            "reason": "answer",
            "source": source
        }

    parameters = {
        "event_id": event["id"],
        "target_date": target
    }

    result = request_action(
        action,
        parameters,
        mode
    )

    if result.get("status") != "pending":

        return {
            "answer": "I couldn't prepare that change.",
            "reason": "tool_error"
        }

    operation = (
        "Restore"
        if action == "restore_event"
        else "Cancel"
    )

    return {
        "answer": (
            operation + " "
            + event["title"]
            + " on "
            + readable_date(target)
            + "? Please approve it in Approval Center."
        ),
        "reason": "approval_pending",
        "source": source,
        "pending": result
    }


# ==================================================
# FAST READ-ONLY ANSWERS
# ==================================================

def fast_answer(question, mode):

    text = question.lower().strip().rstrip("?.!")

    if re.fullmatch(
        r"(what is my remaining budget|"
        r"what's my remaining budget|"
        r"how much money do i have left|"
        r"how much is my remaining budget)",
        text
    ):

        data = analyze_budget(mode)

        balance = data["remaining_balance"]

        if balance < 0:

            answer = (
                f"You're ${abs(balance):,.2f} "
                "over your monthly budget."
            )

        else:

            answer = (
                f"You have ${balance:,.2f} "
                "left in your monthly budget."
            )

        return {
            "answer": answer,
            "tool": "analyze_budget",
            "source": data["source"]
        }

    exam_question = re.fullmatch(
        r"(what exams do i have coming up|"
        r"what exams do i have|"
        r"when is my next exam|"
        r"when are my exams|"
        r"what are my upcoming exams)",
        text
    )

    travel_question = re.fullmatch(
        r"(what's my next trip|"
        r"what is my next trip|"
        r"what's my upcoming trip|"
        r"what is my upcoming trip)",
        text
    )

    if not exam_question and not travel_question:
        return None

    data = load_data("schedule", mode)

    events = [
        event for event in data["events"]
        if event["date"] >= date.today().isoformat()
        and not event.get("cancelled", False)
        and event["date"] not in event.get(
            "excluded_dates", []
        )
        and not event.get("recurrence")
    ]

    if exam_question:

        events = [
            event for event in events
            if event.get("category") == "academic"
            and re.search(
                r"\b(exam|final|midterm|test)\b",
                event["title"],
                re.IGNORECASE
            )
        ]

    else:

        events = [
            event for event in events
            if event.get("category") == "travel"
            and not re.search(
                r"\b(return|arrival|arrive|landing)\b",
                event["title"],
                re.IGNORECASE
            )
        ]

    events.sort(
        key=lambda event: (
            event["date"],
            event["start"]
        )
    )

    if not events:
        return None

    if travel_question or "next exam" in text:

        events = events[:1]

    else:

        first_day = events[0]["date"]

        events = [
            event for event in events
            if event["date"] == first_day
        ]

    details = [
        event["title"]
        + " on "
        + readable_date(event["date"])
        + (
            " at " + readable_time(event["start"])
            if exam_question
            else ""
        )
        for event in events
    ]

    return {
        "answer": "; ".join(details) + ".",
        "tool": "get_upcoming_events",
        "source": get_source("schedule", mode)
    }



def advanced_command(question, mode):

    text = question.strip().rstrip("?.!")

    text = re.sub(
        r"^(?:hey\s+)?aiva[,\s]+",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"^please\s+",
        "",
        text,
        flags=re.IGNORECASE
    )

    def reply(answer, reason="clarification_required"):

        return {
            "answer": answer,
            "reason": reason
        }

    def propose(action, parameters, summary, dataset):

        if mode not in {"personal", "professor"}:

            return reply(
                "Changes are restricted in Guest Demo.",
                "access_denied"
            )

        result = request_action(
            action,
            parameters,
            mode
        )

        if result.get("status") != "pending":

            return reply(
                "I couldn't prepare that change.",
                "tool_error"
            )

        return {
            "answer": summary + " Confirm this change?",
            "reason": "approval_pending",
            "source": get_source(dataset, mode),
            "pending": result
        }

    def parse_clock(value):

        value = value.strip().upper()

        value = re.sub(
            r"(?<=\d)(AM|PM)$",
            r" \1",
            value
        )

        for fmt in ("%I:%M %p", "%I %p", "%H:%M"):

            try:
                return datetime.strptime(
                    value, fmt
                ).strftime("%H:%M")

            except ValueError:
                pass

        raise ValueError("Please include AM or PM.")

    # CREATE AN EVENT

    match = re.fullmatch(
        r"(?:add|create|schedule)\s+"
        r"(?:(?:a|an)\s+)?"
        r"(.+?)\s+on\s+(.+?)\s+from\s+"
        r"(.+?)\s+(?:to|-)\s+(.+)",
        text,
        re.IGNORECASE
    )

    if match:

        title, day, start, end = match.groups()

        try:

            target = parse_date(day)

            start = parse_clock(start)
            end = parse_clock(end)

            if start >= end:

                return reply(
                    "What time should the event finish?"
                )

        except ValueError:

            return reply(
                "Please give me a valid date and both times."
            )

        return propose(
            "create_event",
            {
                "title": title,
                "date": target,
                "start": start,
                "end": end
            },
            (
                "Add " + title
                + " on " + readable_date(target)
                + " from " + readable_time(start)
                + " to " + readable_time(end) + "?"
            ),
            "schedule"
        )

    # RESCHEDULE AN EXISTING NON-RECURRING EVENT

    match = re.fullmatch(
        r"(?:move|reschedule)\s+"
        r"(?:my\s+|the\s+)?"
        r"(.+?)\s+on\s+(.+?)\s+to\s+"
        r"(.+?)\s*(?:\s+to\s+|\s*-\s*)(.+)",
        text,
        re.IGNORECASE
    )

    if match:

        title, day, start, end = match.groups()

        try:

            target = parse_date(day)
            start = parse_clock(start)
            end = parse_clock(end)

            if start >= end:
                return reply("Please check the proposed times.")

        except ValueError:

            return reply(
                "Please give me a valid date and both times."
            )

        events = get_schedule(target, mode)["events"]

        matches = [
            event for event in events
            if title.casefold()
            in event["title"].casefold()
        ]

        if len(matches) != 1:

            return reply(
                "Which exact event should I move?"
            )

        event = matches[0]

        if not event.get("flexible", False):

            return reply(
                "That event is protected from changes.",
                "validation_failed"
            )

        if event.get("recurrence"):

            return reply(
                "Moving a single recurring session "
                "is not supported yet.",
                "validation_failed"
            )

        return propose(
            "reschedule_event",
            {
                "event_id": event["id"],
                "new_start": start,
                "new_end": end
            },
            (
                "Move " + event["title"]
                + " on " + readable_date(target)
                + " to " + readable_time(start)
                + " - " + readable_time(end) + "?"
            ),
            "schedule"
        )

    # CREATE A DATED TASK

    match = re.fullmatch(
        r"(?:remind me to|add task|create task)\s+"
        r"(.+?)\s+(?:(?:on|by|for)\s+)?"
        r"(today|tomorrow|\d{4}-\d{2}-\d{2}|"
        r"[a-z]+\s+\d{1,2}(?:st|nd|rd|th)?"
        r"(?:,?\s+\d{4})?)",
        text,
        re.IGNORECASE
    )

    if match:

        title, day = match.groups()

        try:
            target = parse_date(day)
        except ValueError:
            return reply("When is the task due?")

        return propose(
            "create_task",
            {
                "title": title,
                "deadline": target
            },
            "Add " + title + " for "
            + readable_date(target) + "?",
            "tasks"
        )

    # COMPLETE A TASK

    match = re.fullmatch(
        r"mark\s+(?:my\s+|the\s+)?"
        r"(.+?)\s+as\s+(?:done|completed|complete)",
        text,
        re.IGNORECASE
    )

    if match:

        title = match.group(1).casefold()

        data = load_data("tasks", mode)

        matches = [
            task for task in data["tasks"]
            if title in task["title"].casefold()
            and task["status"] == "pending"
        ]

        if len(matches) != 1:
            return reply("Which exact task did you complete?")

        task = matches[0]

        return propose(
            "complete_task",
            {"task_id": task["id"]},
            "Complete " + task["title"] + "?",
            "tasks"
        )

    # RECORD ADDITIONAL SPENDING

    match = re.fullmatch(
        r"(?:i\s+spent|record expense)\s+"
        r"\$?\s*(\d+(?:\.\d{1,2})?)"
        r"\s*(?:dollars\s*)?"
        r"\s+on\s+(.+)",
        text,
        re.IGNORECASE
    )

    if match:

        amount, category = match.groups()
        amount = float(amount)

        if amount <= 0:
            return reply("Enter a positive expense amount.")

        data = load_data("finances", mode)

        matches = [
            expense for expense in data["expenses"]
            if expense["category"].casefold()
            == category.casefold()
        ]

        if len(matches) != 1:
            return reply("Which saved expense category is that?")

        category = matches[0]["category"]

        return propose(
            "add_expense",
            {
                "category": category,
                "amount": amount
            },
            f"Add ${amount:.2f} to {category}?",
            "finances"
        )

    # PACKING CHECKLIST

    match = re.fullmatch(
        r"(?:i've packed|i have packed|i packed)\s+"
        r"(?:my\s+|the\s+)?(.+)",
        text,
        re.IGNORECASE
    )

    if match:

        name = match.group(1).casefold()

        data = load_data("travel", mode)

        matches = [
            item for item in data["packing_checklist"]
            if name in item["item"].casefold()
        ]

        if len(matches) != 1:
            return reply("Which packing item do you mean?")

        item = matches[0]

        if item["packed"]:
            return reply("It's already marked as packed.", "answer")

        return propose(
            "mark_item_packed",
            {"item": item["item"]},
            "Mark " + item["item"] + " as packed?",
            "travel"
        )

    return None


_original_handle_command = handle_command


def handle_command(question, mode):

    result = advanced_command(question, mode)

    if result is not None:
        return result

    return _original_handle_command(question, mode)




_original_fast_answer = fast_answer


def fast_answer(question, mode):

    text = question.lower().strip().rstrip("?.!")

    travel_query = re.search(
        r"\b(travel|trip|vacation|hotel|accommodation)\b",
        text
    )

    budget_query = re.search(
        r"\b(budget|cost|price|expenses)\b",
        text
    )

    per_person = re.search(
        r"\b(per person|each|per traveler)\b",
        text
    )

    read_only = re.match(
        r"^(what|how much|tell me|show me)\b",
        text
    )

    if (
        travel_query
        and budget_query
        and per_person
        and read_only
    ):

        data = load_data("travel", mode)

        trips = [
            trip for trip in data.get("trips", [])
            if trip.get("status") in {
                "planned", "confirmed", "booked"
            }
        ]

        matching = [
            trip for trip in trips
            if trip.get("destination", "").lower()
            and trip["destination"].lower() in text
        ]

        if matching:
            trips = matching

        if len(trips) != 1:
            return _original_fast_answer(question, mode)

        trip = trips[0]

        if re.search(
            r"\b(hotel|accommodation)\b",
            text
        ):

            amount = trip.get(
                "accommodation", {}
            ).get("cost_per_person")

            label = "accommodation cost"

        else:

            amount = trip.get(
                "budget", {}
            ).get("total_per_person")

            label = "travel budget"

        if (
            isinstance(amount, (int, float))
            and not isinstance(amount, bool)
        ):

            return {
                "answer": (
                    f"Your {trip['destination']} "
                    f"{label} is ${amount:,.2f} per person."
                ),
                "tool": "get_travel_plan",
                "source": get_source("travel", mode)
            }

    return _original_fast_answer(question, mode)

