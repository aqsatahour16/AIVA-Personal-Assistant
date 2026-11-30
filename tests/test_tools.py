import pytest

from tools import (
    get_profile,
    get_schedule,
    detect_conflicts,
    get_tasks,
    analyze_budget,
    simulate_purchase,
    simulate_missed_work,
    get_wellness,
    analyze_wellness,
    get_fitness_plan,
    get_travel_plan,
    analyze_trip_budget,
    get_packing_list,
    get_food_options
)


def test_profile():
    result = get_profile()
    assert result["profile"]["display_name"] == "Diva"


def test_schedule():
    result = get_schedule("2026-12-11")
    assert result["total_events"] == 3


def test_conflicts():
    result = detect_conflicts("2026-12-11")
    assert result["total_conflicts"] == 1
    assert result["conflicts"][0]["overlap_start"] == "10:00"
    assert result["conflicts"][0]["overlap_end"] == "11:00"


def test_recurring_gym_conflict():
    result = detect_conflicts("2026-12-12")
    assert result["total_conflicts"] == 1


def test_tasks():
    result = get_tasks()
    assert result["total_tasks"] == 5
    assert result["tasks"][0]["priority"] == "high"


def test_budget():
    result = analyze_budget()
    assert result["monthly_income"] == 2600
    assert result["total_expenses"] == 2360
    assert result["remaining_balance"] == 240


def test_affordable_purchase():
    result = simulate_purchase(100, "Shoes")
    assert result["affordable"] is True
    assert result["balance_after_purchase"] == 140
    assert result["records_changed"] is False


def test_unaffordable_purchase():
    result = simulate_purchase(500, "Laptop")
    assert result["affordable"] is False
    assert result["balance_after_purchase"] == -260


def test_invalid_purchase():
    with pytest.raises(ValueError):
        simulate_purchase(-100)


def test_missed_work():
    result = simulate_missed_work(8)
    assert result["estimated_lost_income"] == 128
    assert result["revised_balance"] == 112
    assert result["records_changed"] is False


def test_wellness():
    result = get_wellness()
    assert result["sleep"]["last_night_hours"] == 5


def test_wellness_analysis():
    result = analyze_wellness()
    assert result["remaining_water_ml"] == 1000
    assert result["energy_level"] == "Low"
    assert len(result["suggestions"]) > 0


def test_fitness_plan():
    result = get_fitness_plan("2026-12-12")
    assert len(result["scheduled_workouts"]) == 1
    assert len(result["schedule_conflicts"]) == 1


def test_travel_plan():
    result = get_travel_plan("2026-12-16")
    assert len(result["itinerary"]) == 1
    assert result["trips"][0]["destination"] == "Chicago"


def test_trip_budget():
    result = analyze_trip_budget()
    assert result["budget_per_person"] == 900
    assert result["accommodation_per_person"] == 160
    assert result["remaining_budget_per_person"] == 740


def test_packing_list():
    result = get_packing_list()
    assert result["total_items"] == 6
    assert len(result["unpacked_items"]) == 6


def test_food_options():
    result = get_food_options()
    assert result["food_preference"] == "Halal"
    assert result["verification_required"] is True


def test_invalid_date():
    with pytest.raises(ValueError):
        get_schedule("invalid-date")


def test_invalid_trip():
    with pytest.raises(ValueError):
        analyze_trip_budget("UNKNOWN")


def test_invalid_mode():
    with pytest.raises(ValueError):
        get_profile("unknown")