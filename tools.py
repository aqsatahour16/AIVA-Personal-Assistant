from datetime import date
from data_loader import load_data, get_source


# TOOL 1: Personal preferences

def get_profile(mode="demo"):
    data = load_data("profile", mode)

    return {
        "profile": data,
        "source": get_source("profile", mode)
    }


# TOOL 2: Retrieve daily schedule

def get_schedule(target_date, mode="demo"):
    requested_date = date.fromisoformat(target_date)
    data = load_data("schedule", mode)
    events = []

    for event in data["events"]:
        if event.get("cancelled", False):
            continue

        if target_date in event.get("excluded_dates", []):
            continue

        event_date = date.fromisoformat(event["date"])

        if event_date == requested_date:
            events.append(event.copy())

        elif (
            event.get("recurrence") == "daily"
            and requested_date >= event_date
        ):
            recurring_event = event.copy()
            recurring_event["date"] = target_date
            events.append(recurring_event)

    events.sort(key=lambda event: event["start"])

    return {
        "date": target_date,
        "events": events,
        "total_events": len(events),
        "source": get_source("schedule", mode)
    }


# TOOL 3: Detect scheduling conflicts

def detect_conflicts(target_date, mode="demo"):
    schedule = get_schedule(target_date, mode)
    events = schedule["events"]
    conflicts = []

    for i in range(len(events)):
        for j in range(i + 1, len(events)):
            first = events[i]
            second = events[j]

            overlap_start = max(
                first["start"], second["start"]
            )

            overlap_end = min(
                first["end"], second["end"]
            )

            if overlap_start < overlap_end:
                conflicts.append({
                    "event_1": first["title"],
                    "event_2": second["title"],
                    "overlap_start": overlap_start,
                    "overlap_end": overlap_end,
                    "event_1_flexible": first["flexible"],
                    "event_2_flexible": second["flexible"]
                })

    return {
        "date": target_date,
        "conflicts": conflicts,
        "total_conflicts": len(conflicts),
        "source": schedule["source"]
    }


# TOOL 4: Retrieve tasks

def get_tasks(status="pending", mode="demo"):
    if status not in {"pending", "completed", "all"}:
        raise ValueError("Invalid task status.")

    data = load_data("tasks", mode)
    tasks = data["tasks"]

    if status != "all":
        tasks = [
            task for task in tasks
            if task["status"] == status
        ]

    priority_order = {
        "high": 1,
        "medium": 2,
        "low": 3
    }

    tasks.sort(
        key=lambda task: (
            priority_order.get(task["priority"], 4),
            task["deadline"]
        )
    )

    return {
        "tasks": tasks,
        "total_tasks": len(tasks),
        "total_estimated_minutes": sum(
            task["estimated_minutes"] for task in tasks
        ),
        "source": get_source("tasks", mode)
    }
    # TOOL 5: Analyze monthly budget

def analyze_budget(mode="demo"):
    data = load_data("finances", mode)

    income = data["monthly_income"]

    total_expenses = round(sum(
        expense["amount"]
        for expense in data["expenses"]
    ), 2)

    balance = round(income - total_expenses, 2)

    utilization = round(
        (total_expenses / income) * 100, 2
    ) if income > 0 else None

    return {
        "monthly_income": income,
        "total_expenses": total_expenses,
        "remaining_balance": balance,
        "budget_utilization_percent": utilization,
        "budget_status": (
            "Surplus" if balance > 0
            else "Deficit" if balance < 0
            else "Balanced"
        ),
        "expenses": data["expenses"],
        "currency": data["currency"],
        "source": get_source("finances", mode)
    }


# TOOL 6: Simulate a purchase

def simulate_purchase(amount, item="Purchase", mode="demo"):
    import math

    if (
        isinstance(amount, bool)
        or not isinstance(amount, (int, float))
        or not math.isfinite(amount)
        or amount <= 0
    ):
        raise ValueError("Enter a valid positive amount.")

    budget = analyze_budget(mode)

    current_balance = budget["remaining_balance"]
    new_balance = round(current_balance - amount, 2)

    if new_balance < 0:
        recommendation = "Save or postpone this purchase."

    elif new_balance < 50:
        recommendation = (
            "Affordable within the listed budget, "
            "but leaves very limited funds."
        )

    else:
        recommendation = (
            "Purchase fits within the listed budget."
        )

    return {
        "item": item,
        "purchase_amount": amount,
        "current_balance": current_balance,
        "balance_after_purchase": new_balance,
        "affordable": new_balance >= 0,
        "recommendation": recommendation,
        "simulation_only": True,
        "records_changed": False,
        "source": budget["source"]
    }


# TOOL 7: Simulate missed work

def simulate_missed_work(hours, mode="demo"):
    import math

    if (
        isinstance(hours, bool)
        or not isinstance(hours, (int, float))
        or not math.isfinite(hours)
        or hours <= 0
        or hours > 744
    ):
        raise ValueError("Enter valid work hours.")

    data = load_data("finances", mode)

    hourly_wage = data.get("hourly_wage")

    if hourly_wage is None:
        return {
            "status": "Missing information",
            "message": "Hourly wage has not been recorded.",
            "source": get_source("finances", mode)
        }

    budget = analyze_budget(mode)

    lost_income = round(hours * hourly_wage, 2)

    revised_income = round(
        budget["monthly_income"] - lost_income, 2
    )

    revised_balance = round(
        revised_income - budget["total_expenses"], 2
    )

    return {
        "missed_work_hours": hours,
        "hourly_wage": hourly_wage,
        "estimated_lost_income": lost_income,
        "revised_monthly_income": revised_income,
        "revised_balance": revised_balance,
        "simulation_only": True,
        "records_changed": False,
        "source": budget["source"]
    }
    # TOOL 8: Retrieve wellness information

def get_wellness(mode="demo"):
    data = load_data("wellness", mode)

    return {
        "fitness": data["fitness"],
        "nutrition": data["nutrition"],
        "hydration": data["hydration"],
        "sleep": data["sleep"],
        "mental_wellness": data["mental_wellness"],
        "healthcare": data["healthcare"],
        "source": get_source("wellness", mode)
    }


# TOOL 9: Analyze daily wellness

def analyze_wellness(mode="demo"):
    data = load_data("wellness", mode)

    sleep = data["sleep"]
    hydration = data["hydration"]
    mental = data["mental_wellness"]

    suggestions = []
    missing_information = []

    sleep_hours = sleep.get("last_night_hours")
    target_sleep = sleep["target_hours"]

    if sleep_hours is None:
        missing_information.append("Last night's sleep")

    elif sleep_hours < target_sleep:
        suggestions.append(
            "Prioritize rest and consider lighter activities."
        )

    water_consumed = hydration.get("consumed_today_ml")
    water_goal = hydration["daily_goal_ml"]

    remaining_water = None

    if water_consumed is None:
        missing_information.append("Today's water intake")

    else:
        remaining_water = max(
            0, water_goal - water_consumed
        )

        if remaining_water > 0:
            suggestions.append(
                "Consider drinking water regularly."
            )

    energy = mental.get("energy_level", "Not recorded")
    stress = mental.get("stress_level", "Not recorded")

    if energy.lower() == "low":
        suggestions.append(
            "Consider a lighter workout or recovery day."
        )

    if stress.lower() == "high":
        suggestions.append(
            "Include breaks and reduce nonurgent tasks."
        )

    return {
        "sleep_hours": sleep_hours,
        "sleep_target": target_sleep,
        "water_consumed_ml": water_consumed,
        "water_goal_ml": water_goal,
        "remaining_water_ml": remaining_water,
        "energy_level": energy,
        "stress_level": stress,
        "suggestions": suggestions,
        "missing_information": missing_information,
        "medical_advice": False,
        "source": get_source("wellness", mode)
    }


# TOOL 10: Check fitness schedule

def get_fitness_plan(target_date, mode="demo"):
    wellness = get_wellness(mode)
    schedule = get_schedule(target_date, mode)
    conflicts = detect_conflicts(target_date, mode)

    fitness_events = [
        event for event in schedule["events"]
        if event["category"] in {"fitness", "wellness"}
    ]

    return {
        "date": target_date,
        "fitness_preferences": wellness["fitness"],
        "scheduled_workouts": fitness_events,
        "schedule_conflicts": conflicts["conflicts"],
        "wellness_assessment": analyze_wellness(mode),
        "records_changed": False,
        "sources": [
            get_source("wellness", mode),
            get_source("schedule", mode)
        ]
    }
    # TOOL 11: Retrieve travel itinerary

def get_travel_plan(target_date=None, mode="demo"):
    data = load_data("travel", mode)

    itinerary = data.get("itinerary", [])

    if target_date is not None:
        date.fromisoformat(target_date)

        itinerary = [
            day for day in itinerary
            if day["date"] == target_date
        ]

    return {
        "trips": data["trips"],
        "requested_date": target_date,
        "itinerary": itinerary,
        "travel_preferences": data["travel_preferences"],
        "transportation": data.get("transportation", {}),
        "prayer_reference": data.get("prayer_reference", {}),
        "live_information_verified": False,
        "source": get_source("travel", mode)
    }


# TOOL 12: Analyze trip budget

def analyze_trip_budget(trip_id="TRIP001", mode="demo"):
    data = load_data("travel", mode)

    trip = next(
        (trip for trip in data["trips"]
         if trip["id"] == trip_id),
        None
    )

    if trip is None:
        raise ValueError("Trip not found.")

    budget = trip["budget"]

    total_budget = budget["total_per_person"]
    accommodation = budget["accommodation_cost_per_person"]

    other_expenses = sum(
        expense["amount"]
        for expense in budget.get("actual_expenses", [])
    )

    total_spent = round(
        accommodation + other_expenses, 2
    )

    remaining = round(
        total_budget - total_spent, 2
    )

    return {
        "destination": trip["destination"],
        "travelers": trip["travelers"],
        "budget_per_person": total_budget,
        "accommodation_per_person": accommodation,
        "other_expenses_per_person": other_expenses,
        "total_recorded_spending_per_person": total_spent,
        "remaining_budget_per_person": remaining,
        "budget_status": (
            "Within budget" if remaining >= 0
            else "Over budget"
        ),
        "note": "Only recorded per-person expenses are included.",
        "source": get_source("travel", mode)
    }


# TOOL 13: Retrieve packing checklist

def get_packing_list(mode="demo"):
    data = load_data("travel", mode)

    checklist = data.get("packing_checklist", [])

    packed = [
        item["item"] for item in checklist
        if item["packed"]
    ]

    unpacked = [
        item["item"] for item in checklist
        if not item["packed"]
    ]

    return {
        "total_items": len(checklist),
        "packed_items": packed,
        "unpacked_items": unpacked,
        "completion_percent": round(
            len(packed) / len(checklist) * 100, 2
        ) if checklist else 0,
        "source": get_source("travel", mode)
    }


# TOOL 14: Retrieve saved food recommendations

def get_food_options(mode="demo"):
    data = load_data("travel", mode)
    profile = load_data("profile", mode)

    return {
        "food_preference": profile["preferences"].get(
            "food_preference"
        ),
        "restaurants": data.get("food_directory", []),
        "foods_to_try": data.get("food_to_try", []),
        "daily_food_options": [
            {
                "date": day["date"],
                "options": day.get("food_options", [])
            }
            for day in data.get("itinerary", [])
        ],
        "verification_required": True,
        "note": "Verify restaurant hours and halal status.",
        "sources": [
            get_source("travel", mode),
            get_source("profile", mode)
        ]
    }