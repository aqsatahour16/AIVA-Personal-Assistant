import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEMO_DIR = BASE_DIR / "data" / "demo"

DEMO_DIR.mkdir(parents=True, exist_ok=True)


def save_data(filename, content):
    path = DEMO_DIR / filename

    with open(path, "w", encoding="utf-8") as file:
        json.dump(content, file, indent=4)

    print(f"[SUCCESS] Created {filename}")


# 1. Fictional personal profile

profile = {
    "profile_id": "DEMO001",
    "display_name": "Diva",
    "occupation": "University student and part-time employee",
    "timezone": "America/Chicago",
    "currency": "USD",
    "preferences": {
        "communication_style": "Friendly and professional",
        "food_preference": "Halal",
        "preferred_cuisine": ["Indian", "Italian"],
        "study_preference": "Quiet environment",
        "preferred_workout": "Walking and strength training",
        "travel_style": "Safe and budget-friendly",
        "voice_style": "Calm and confident"
    },
    "priorities": [
        "Academic success",
        "Health and wellness",
        "Financial stability",
        "Career growth",
        "Personal time"
    ],
    "daily_goals": {
        "sleep_hours": 8,
        "water_ml": 2000,
        "activity_minutes": 30,
        "study_minutes": 120,
        "personal_time_minutes": 60
    },
    "decision_rules": {
        "avoid_schedule_conflicts": True,
        "prioritize_urgent_deadlines": True,
        "consider_health_and_energy": True,
        "check_budget_before_spending": True,
        "require_approval_for_changes": True
    },
    "data_type": "Fictional demonstration profile"
}


# 2. Fictional schedule

schedule = {
    "reference_date": "2026-12-10",
    "timezone": "America/Chicago",
    "events": [
        {
            "id": "EV001",
            "title": "Database Final Exam",
            "category": "academic",
            "date": "2026-12-11",
            "start": "09:00",
            "end": "11:00",
            "priority": "high",
            "flexible": False
        },
        {
            "id": "EV002",
            "title": "Part-time Work Shift",
            "category": "work",
            "date": "2026-12-11",
            "start": "10:00",
            "end": "16:00",
            "priority": "medium",
            "flexible": True
        },
        {
            "id": "EV003",
            "title": "Project Study Session",
            "category": "academic",
            "date": "2026-12-12",
            "start": "10:00",
            "end": "12:00",
            "priority": "high",
            "flexible": True
        },
        {
            "id": "EV004",
            "title": "Dinner with Friends",
            "category": "social",
            "date": "2026-12-12",
            "start": "19:30",
            "end": "21:00",
            "priority": "medium",
            "flexible": True
        },
        {
            "id": "EV005",
            "title": "Daily Gym Session",
            "category": "fitness",
            "date": "2026-12-10",
            "start": "19:00",
            "end": "20:00",
            "recurrence": "daily",
            "priority": "medium",
            "flexible": True
        },
        {
            "id": "EV006",
            "title": "Vacation Departure",
            "category": "travel",
            "date": "2026-12-15",
            "start": "08:00",
            "end": "12:00",
            "priority": "high",
            "flexible": False
        }
    ],
    "data_type": "Fictional demonstration schedule"
}


# 3. Fictional tasks

tasks = {
    "tasks": [
        {
            "id": "TASK001",
            "title": "Review database concepts",
            "category": "academic",
            "deadline": "2026-12-10",
            "estimated_minutes": 120,
            "priority": "high",
            "status": "pending"
        },
        {
            "id": "TASK002",
            "title": "Complete programming assignment",
            "category": "academic",
            "deadline": "2026-12-12",
            "estimated_minutes": 90,
            "priority": "high",
            "status": "pending"
        },
        {
            "id": "TASK003",
            "title": "Prepare vacation packing checklist",
            "category": "travel",
            "deadline": "2026-12-14",
            "estimated_minutes": 45,
            "priority": "medium",
            "status": "pending"
        },
        {
            "id": "TASK004",
            "title": "Review monthly spending",
            "category": "finance",
            "deadline": "2026-12-13",
            "estimated_minutes": 20,
            "priority": "medium",
            "status": "pending"
        },
        {
            "id": "TASK005",
            "title": "Organize wardrobe",
            "category": "personal",
            "deadline": "2026-12-14",
            "estimated_minutes": 60,
            "priority": "low",
            "status": "pending"
        },
        {
            "id": "TASK006",
            "title": "Complete daily walking goal",
            "category": "fitness",
            "deadline": "2026-12-10",
            "estimated_minutes": 30,
            "priority": "medium",
            "status": "completed"
        }
    ],
    "data_type": "Fictional demonstration tasks"
}


# 4. Fictional finances

finances = {
    "currency": "USD",
    "month": "2026-12",
    "monthly_income": 2600,
    "hourly_wage": 16,
    "savings": 1500,
    "expenses": [
        {"category": "Rent", "amount": 650},
        {"category": "WiFi", "amount": 25},
        {"category": "Phone Bill", "amount": 40},
        {"category": "Transportation", "amount": 250},
        {"category": "Gas", "amount": 90},
        {"category": "Gym Membership", "amount": 35},
        {"category": "Groceries", "amount": 220},
        {"category": "Shopping", "amount": 150},
        {"category": "University Fees", "amount": 900}
    ],
    "financial_rules": {
        "prioritize_essential_expenses": True,
        "prioritize_university_fees": True,
        "review_purchase_above": 100,
        "check_budget_before_purchase": True,
        "warn_if_expenses_exceed_income": True,
        "require_approval_for_expense_changes": True
    },
    "data_type": "Fictional demonstration finances"
}


# 5. Fictional health and wellness

wellness = {
    "fitness": {
        "gym_frequency": "daily",
        "gym_start": "19:00",
        "gym_end": "20:00",
        "preferred_activities": [
            "Walking",
            "Cardio",
            "Strength training"
        ],
        "goal": "Improve overall fitness"
    },
    "nutrition": {
        "diet_type": "Halal",
        "preferred_cuisines": ["Indian", "Italian"],
        "meals_per_day": 3,
        "disliked_foods": [],
        "goal": "Balanced and healthy eating"
    },
    "hydration": {
        "daily_goal_ml": 2000,
        "consumed_today_ml": 1000
    },
    "sleep": {
        "target_hours": 8,
        "last_night_hours": 5
    },
    "mental_wellness": {
        "energy_level": "Low",
        "stress_level": "High",
        "mood": "Tired",
        "personal_time_minutes": 60
    },
    "healthcare": {
        "appointments": [],
        "medication_reminders": []
    },
    "wellness_rules": {
        "consider_energy_before_workouts": True,
        "prioritize_rest_when_needed": True,
        "schedule_regular_meals": True,
        "encourage_hydration": True,
        "allow_recovery_days": True,
        "no_medical_diagnosis": True,
        "no_medication_changes": True
    },
    "data_type": "Fictional demonstration wellness"
}


# 6. Fictional travel itinerary

travel = {
    "trips": [
        {
            "id": "TRIP001",
            "destination": "Chicago",
            "departure_date": "2026-12-15",
            "return_date": "2026-12-18",
            "travelers": 2,
            "status": "planned",
            "accommodation": {
                "type": "Hotel",
                "status": "booked",
                "total_cost": 320,
                "cost_per_person": 160
            },
            "budget": {
                "currency": "USD",
                "total_per_person": 900,
                "total_for_two": 1800,
                "accommodation_cost_total": 320,
                "accommodation_cost_per_person": 160,
                "actual_expenses": []
            }
        }
    ],
    "travel_preferences": {
        "prioritize_safety": True,
        "budget_friendly": True,
        "food_preference": "Halal",
        "preferred_transport": "Public transportation",
        "luggage_type": "Carry-on"
    },
    "itinerary": [
        {
            "day": 1,
            "date": "2026-12-15",
            "theme": "Arrival",
            "activities": [
                "Travel to Chicago",
                "Hotel check-in",
                "Explore downtown"
            ]
        },
        {
            "day": 2,
            "date": "2026-12-16",
            "theme": "Sightseeing",
            "activities": [
                "Millennium Park",
                "Chicago Riverwalk",
                "Museum visit"
            ]
        },
        {
            "day": 3,
            "date": "2026-12-17",
            "theme": "Shopping and Food",
            "activities": [
                "Explore local cafes",
                "Shopping",
                "Try local halal food"
            ]
        },
        {
            "day": 4,
            "date": "2026-12-18",
            "theme": "Departure",
            "activities": [
                "Hotel checkout",
                "Return home"
            ]
        }
    ],
    "packing_checklist": [
        {"item": "Identification documents", "packed": False},
        {"item": "Flight tickets", "packed": False},
        {"item": "Winter jacket", "packed": False},
        {"item": "Phone charger", "packed": False},
        {"item": "Comfortable shoes", "packed": False},
        {"item": "Toiletries", "packed": False}
    ],
    "travel_rules": {
        "check_schedule_conflicts": True,
        "check_remaining_budget": True,
        "prioritize_safe_routes": True,
        "require_approval_for_changes": True,
        "allow_real_bookings": False,
        "never_invent_live_information": True
    },
    "data_type": "Fictional demonstration travel"
}


# Generate all six datasets

if __name__ == "__main__":
    print("\nAIVA - Demo Data Setup")
    print("Be the DIVA, leave the rest to AIVA.")
    print("-" * 45)

    save_data("profile.json", profile)
    save_data("schedule.json", schedule)
    save_data("tasks.json", tasks)
    save_data("finances.json", finances)
    save_data("wellness.json", wellness)
    save_data("travel.json", travel)

    print("-" * 45)
    print("All six demo datasets created successfully!")
    print("Your personal datasets remain unchanged.")