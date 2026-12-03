
import re
from datetime import date, timedelta

from tools import (
    get_schedule,
    get_travel_plan,
    analyze_budget,
    get_tasks,
    get_packing_list,
    analyze_wellness,
    detect_conflicts
)

from data_loader import load_data, get_source
from calendar_input import extract_date


def identify_topics(text):

    text = text.lower()

    patterns = {
        "travel": r"\b(trip|trips|travel|vacation|flight|itinerary|hotel)\b",
        "schedule": r"\b(schedule|agenda|appointment|shift|exam|exams|class|calendar|tomorrow|today)\b",
        "finance": r"\b(budget|money|income|expenses|afford|balance|spending|finances)\b",
        "tasks": r"\b(tasks?|assignments?|deadlines?|homework|priorities)\b",
        "packing": r"\b(pack|packing|luggage|suitcase)\b",
        "wellness": r"\b(wellness|gym|fitness|workout|hydration|sleep)\b"
    }

    return [
        topic
        for topic, pattern in patterns.items()
        if re.search(pattern, text)
    ]


def retrieve_context(question, history, mode):

    text = question.lower().strip()

    topics = identify_topics(text)

    follow_up = bool(re.fullmatch(
        r"(yes|yeah|sure|tell me|go ahead|continue|"
        r"tell me more|more details|okay|ok|please do)[.!? ]*",
        text
    ))

    if follow_up and not topics:

        for message in reversed(history):

            if message.get("role") != "user":
                continue

            previous = message.get("content", "")

            topics = identify_topics(previous)

            if topics:
                text = previous.lower()
                break

    personal_request = bool(re.search(
        r"\b(my|me|i|mine|our|upcoming|next|today|tomorrow|"
        r"morning brief|night reset|rescue mode)\b",
        text
    ))

    if not personal_request and not follow_up:
        return []

    if re.search(
        r"\b(morning brief|night reset|rescue mode|plan my day)\b",
        text
    ):
        topics = ["schedule", "tasks"]

    results = []

    def add(name, function, **kwargs):

        try:

            result = function(mode=mode, **kwargs)
            results.append((name, result))

        except Exception:

            results.append((
                name,
                {"status": "ERROR", "message": "Records unavailable."}
            ))

    target = date.today()

    if "tomorrow" in text or "night reset" in text:
        target += timedelta(days=1)

    explicit_date = extract_date(text)
    if explicit_date:
        target = date.fromisoformat(explicit_date)

    if "travel" in topics:
        add("get_travel_plan", get_travel_plan)

    if "finance" in topics:
        add("analyze_budget", analyze_budget)

    if "tasks" in topics:
        add("get_tasks", get_tasks)

    if "packing" in topics:
        add("get_packing_list", get_packing_list)

    if "wellness" in topics:
        add("analyze_wellness", analyze_wellness)

    if "schedule" in topics:

        add(
            "get_schedule",
            get_schedule,
            target_date=target.isoformat()
        )

        if re.search(r"\b(conflict|conflicts|rescue)\b", text):

            add(
                "detect_conflicts",
                detect_conflicts,
                target_date=target.isoformat()
            )

        if re.search(r"\b(upcoming|next|exam|exams)\b", text):

            try:

                data = load_data("schedule", mode)

                events = [
                    event for event in data["events"]
                    if event.get("date", "") >= date.today().isoformat()
                    and not event.get("recurrence")
                    and not event.get("cancelled", False)
                    and event.get("date") not in event.get("excluded_dates", [])
                ]

                events.sort(key=lambda event: (
                    event.get("date", ""),
                    event.get("start", "")
                ))

                results.append((
                    "upcoming_events",
                    {
                        "events": events[:12],
                        "source": get_source("schedule", mode)
                    }
                ))

            except Exception:

                results.append((
                    "upcoming_events",
                    {"status": "ERROR"}
                ))

    return results
