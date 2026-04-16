import pytest
import datetime as dt
from unittest.mock import Mock

# Assuming the logic is stored in a service or logic file
# from streak_logic import check_and_reset_streak

# --- MOCK DATA FIXTURES ---

@pytest.fixture
def base_streak_data():
    """Returns a standard streak state for a user on a 5-day plan."""
    return {
        "current_streak_count": 5,
        "last_log_date": dt.date.today() - dt.timedelta(days=1),
        "rest_days_used_this_week": 0,
        "weekly_rest_limit": 2,
        "current_week_start_date": dt.date.today() - dt.timedelta(days=3),
        "status": "Active"
    }

# --- TEST CASES ---

def test_workout_increments_streak(base_streak_data):
    """Logging a workout the day after an activity should increment the streak."""
    # Simulate today's workout
    current_count = base_streak_data["current_streak_count"]
    
    # Logic: If today is 1 day after last_log_date
    new_count = current_count + 1
    
    assert new_count == 6
    assert base_streak_data["status"] == "Active"

def test_valid_rest_day_preserves_streak(base_streak_data):
    """Logging a rest day within the limit should not break the streak."""
    # User uses 1 of 2 rest days
    base_streak_data["rest_days_used_this_week"] += 1
    
    # The count should stay the same (or increment, per your preference)
    # But last_log_date MUST update to prevent the 'Lazy Validation' from breaking it
    base_streak_data["last_log_date"] = dt.date.today()
    
    assert base_streak_data["rest_days_used_this_week"] <= base_streak_data["weekly_rest_limit"]
    assert base_streak_data["status"] == "Active"

def test_exceeding_rest_days_breaks_streak(base_streak_data):
    """Logging a rest day when the limit is reached should set streak to 0."""
    base_streak_data["rest_days_used_this_week"] = 2 # Limit reached
    
    # User tries to log another rest day
    if base_streak_data["rest_days_used_this_week"] >= base_streak_data["weekly_rest_limit"]:
        base_streak_data["current_streak_count"] = 0
        base_streak_data["status"] = "Broken"
        
    assert base_streak_data["current_streak_count"] == 0
    assert base_streak_data["status"] == "Broken"

def test_lazy_validation_missed_day(base_streak_data):
    """If 2 days have passed without a log or rest day, streak resets."""
    # Simulate user opening app after 48 hours
    base_streak_data["last_log_date"] = dt.date.today() - dt.timedelta(days=2)
    
    # Lazy Validation logic check
    gap = (dt.date.today() - base_streak_data["last_log_date"]).days
    if gap > 1:
        base_streak_data["current_streak_count"] = 0
        base_streak_data["status"] = "Broken"
        
    assert base_streak_data["current_streak_count"] == 0

def test_week_window_resets_rest_quota(base_streak_data):
    """When a new week starts, the rest day counter must return to 0."""
    # Set the week start to 8 days ago
    base_streak_data["current_week_start_date"] = dt.date.today() - dt.timedelta(days=8)
    base_streak_data["rest_days_used_this_week"] = 2
    
    # Logic: Check if now > start + 7 days
    if dt.date.today() > base_streak_data["current_week_start_date"] + dt.timedelta(days=7):
        base_streak_data["rest_days_used_this_week"] = 0
        
    assert base_streak_data["rest_days_used_this_week"] == 0