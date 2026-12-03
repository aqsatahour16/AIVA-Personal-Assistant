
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


from calendar_input import parse_date, parse_clock, clean, event_draft, DATE


def _cancel_restore_command(question, mode):

    text = clean(question)

    match = re.fullmatch(
        rf"(?:remove|cancel|skip|restore|delete)\s+(?:my\s+|the\s+)?(.+?)(?:\s+(?:from|in)\s+my\s+(?:schedule|calendar|planner))?(?:\s+(?:on|for))?\s+({DATE})",
        text, re.I
    )
    # Keep the operation separate from the event title.
    if match:
        match = (text.split()[0], *match.groups())

    if not match:

        if re.match(
            r"^(?:please\s+)?"
            r"(remove|cancel|skip|restore|delete)\b",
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

    verb, title, date_text = match

    try:

        target = parse_date(date_text)

    except ValueError:

        return {
            "answer": "Which date do you mean?",
            "reason": "clarification_required"
        }

    title = title.lower().strip()

    if title in {"gym session", "gym routine"}:
        title = "gym"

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

        matches_title = title == event_title or (
            len(title) >= 3 and re.search(r"\b" + re.escape(title) + r"\b", event_title) is not None
        )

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

def _basic_fast_answer(question, mode):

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
        return {"answer": "No upcoming " + ("exams" if exam_question else "trips") + " are recorded.", "tool": "get_upcoming_events", "source": get_source("schedule", mode)}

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

    text = clean(question)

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

    # Create a calendar event from explicit user-provided fields.
    try:
        draft = event_draft(text)
    except ValueError as error:
        return reply(str(error))
    if draft is not None:
        if mode not in {"personal", "professor"}:
            return reply("Changes are restricted in Guest Demo.", "access_denied")
        if not draft["date"]:
            return reply("What date should I schedule " + draft["title"] + " for?")
        if not draft["start"] or not draft["end"]:
            return reply("What start and end times should I use?" if not draft["start"] else "What time should the event finish?")
        if draft["start"] >= draft["end"]:
            return reply("End time must be after start time on the same day.")
        events = get_schedule(draft["date"], mode)["events"]
        overlaps = [e for e in events if max(e["start"], draft["start"]) < min(e["end"], draft["end"])]
        if overlaps:
            return reply("That time overlaps with " + "; ".join(e["title"] for e in overlaps) + ". Please choose a different time.", "schedule_conflict")
        return propose("create_event", draft,
            "Add " + draft["title"] + " on " + draft["date"]
            + " from " + readable_time(draft["start"]) + " to " + readable_time(draft["end"]) + "?", "schedule")

    # RESCHEDULE AN EXISTING NON-RECURRING EVENT

    match = re.fullmatch(
        r"(?:move|reschedule)\s+"
        r"(?:my\s+|the\s+)?"
        rf"(.+?)(?:\s+on)?\s+({DATE})\s+to\s+"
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

        overlaps = [other for other in events if other["id"] != event["id"]
                    and max(other["start"], start) < min(other["end"], end)]
        if overlaps:
            return reply("That time overlaps with " + "; ".join(other["title"] for other in overlaps) + ". Please choose another time.", "schedule_conflict")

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

    # Update a recorded expense amount only through the approval workflow.
    match = re.fullmatch(r"(?:update|change|set)\s+(?:my\s+)?(.+?)\s+(?:budget|expense|spending)(?:\s+amount)?\s+to\s+\$?\s*(\d+(?:\.\d{1,2})?)(?:\s+dollars)?", text, re.I)
    if match:
        category, amount = match.groups()
        data = load_data("finances", mode)
        matches = [e for e in data["expenses"] if e["category"].casefold() == category.casefold()]
        if len(matches) != 1:
            return reply("Which saved expense category do you mean?")
        category = matches[0]["category"]
        amount = float(amount)
        return propose("update_expense", {"category":category, "amount":amount}, f"Set {category} to ${amount:,.2f}?", "finances")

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


def handle_command(question, mode):

    result = advanced_command(question, mode)

    if result is not None:
        return result

    return _cancel_restore_command(question, mode)




def fast_answer(question, mode):

    text = clean(question).lower()

    from tools import detect_conflicts, get_travel_plan, simulate_purchase
    purchase = re.fullmatch(r"can i afford (?:an? )?(?:optional )?\$\s*(\d+(?:\.\d{1,2})?)\s+(.+?)(?: from my remaining monthly budget)?", text)
    if purchase:
        amount, item = purchase.groups()
        if float(amount) > 0:
            data = simulate_purchase(float(amount), item, mode)
            answer = (f"The ${float(amount):,.2f} purchase fits your recorded budget; ${data['balance_after_purchase']:,.2f} would remain." if data["affordable"] else f"You cannot afford that purchase within your recorded budget; you would be ${abs(data['balance_after_purchase']):,.2f} short.")
            return {"answer": answer, "tool":"simulate_purchase", "source":data["source"]}
    trip_date = re.fullmatch(rf"where am i (?:travelling|traveling|going) on ({DATE})", text)
    if trip_date:
        target = parse_date(trip_date[1])
        data = get_travel_plan(mode=mode)
        trips = [t for t in data["trips"] if t.get("departure_date") == target]
        return {"answer": ("Your recorded departure on " + target + " is to " + "; ".join(t["destination"] for t in trips) + ".") if trips else "No recorded trip departs on " + target + ".", "tool":"get_travel_plan", "source":data["source"]}
    if re.fullmatch(r"(?:what is|what's) (?:today's date|the date today|the current date|the date)|what date is it(?: today)?|what day is it(?: today)?", text):
        return {"answer": "Today is " + date.today().strftime("%A, %B %d, %Y") + ".", "tool": "system_clock", "source": "system:local_clock"}
    if re.fullmatch(r"(?:what is|what's) (?:the time|the current time|the time now)|what time is it(?: now)?", text):
        return {"answer": "It is " + datetime.now().strftime("%I:%M %p").lstrip("0") + ".", "tool": "system_clock", "source": "system:local_clock"}

    if re.fullmatch(r"(?:how much money do i have (?:left|remaining)(?: this month)?|what is my remaining (?:monthly )?budget|what's my remaining (?:monthly )?budget|how much (?:money )?(?:is|do i have) (?:left|remaining) (?:in )?my (?:monthly )?budget)", text):
        return _basic_fast_answer("What is my remaining budget?", mode)
    if re.fullmatch(r"(?:what is|what's) my monthly income|how much (?:is my monthly income|do i earn (?:a|per) month)", text):
        data = analyze_budget(mode)
        return {"answer": f"Your recorded monthly income is ${data['monthly_income']:,.2f}.", "tool":"analyze_budget", "source":data["source"]}

    conflict = re.fullmatch(rf"(?:do i have (?:any )?(?:scheduling |schedule )?conflicts|(?:show me|check|tell me)(?: my)? (?:schedule |scheduling )?conflicts)(?:\s+(?:on|for))?\s+({DATE})", text, re.I)
    overlap_question = re.fullmatch(rf"do (?:my|the) .+ and .+ overlap on ({DATE})(?:\?\s*explain the conflict)?", text, re.I)
    if conflict or overlap_question:
        target = parse_date((conflict or overlap_question)[1])
        data = detect_conflicts(target, mode)
        lines = [c["event_1"] + " overlaps with " + c["event_2"] + " from " + readable_time(c["overlap_start"]) + " to " + readable_time(c["overlap_end"]) for c in data["conflicts"]]
        return {"answer": ("Conflicts on " + target + ": " + "; ".join(lines) + ".") if lines else "No recorded scheduling conflicts on " + target + ".", "tool":"detect_conflicts", "source":data["source"]}


    if re.fullmatch(
        r"(?:what is|what's|show me|tell me)\s+"
        r"(?:my\s+)?(?:fitness plan|workout plan|gym schedule)"
        r"(?:\s+for)?\s+(today|tomorrow|yesterday)",
        text
    ):
        from datetime import timedelta
        from tools import get_fitness_plan

        offset = 0

        if text.endswith("tomorrow"):
            offset = 1
        elif text.endswith("yesterday"):
            offset = -1

        target = (date.today() + timedelta(days=offset)).isoformat()

        data = get_fitness_plan(target, mode)
        events = data["scheduled_workouts"]

        if events:
            details = [
                event["title"]
                + " from " + readable_time(event["start"])
                + " to " + readable_time(event["end"])
                for event in events
            ]

            answer = (
                "Your fitness schedule for "
                + readable_date(target)
                + ": " + "; ".join(details) + "."
            )
        else:
            answer = (
                "You have no scheduled workouts on "
                + readable_date(target) + "."
            )

        if data["schedule_conflicts"]:
            answer += " There are scheduling conflicts that day."

        return {
            "answer": answer,
            "tool": "get_fitness_plan",
            "source": get_source("schedule", mode),
            "sources": data["sources"]
        }

    travel_details = re.fullmatch(r"(?:tell me about my (?:upcoming|next|planned(?: .+)? )?trip|(?:what is|what's) my travel plan)", text)
    if travel_details:
        data = get_travel_plan(mode=mode)
        trips = [t for t in data["trips"] if t.get("status") in {"planned", "confirmed", "booked"}]
        if len(trips) == 1:
            trip = trips[0]
            details = ["Destination: " + str(trip.get("destination", "Not recorded"))]
            for key, label in (("departure_date", "Departure"), ("return_date", "Return")):
                if trip.get(key): details.append(label + ": " + str(trip[key]))
            return {"answer": "; ".join(details) + ".", "tool": "get_travel_plan", "source": data["source"]}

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
            return _basic_fast_answer(question, mode)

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

    return _basic_fast_answer(question, mode)

