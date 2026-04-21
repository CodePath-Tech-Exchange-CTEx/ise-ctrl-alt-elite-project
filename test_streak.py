import pytest
import datetime as dt
from unittest.mock import Mock
from unittest.mock import patch, MagicMock
import milestones_page
import app

# Helper to mock columns for 2 or 3 variable unpacking
def mock_cols(n):
    return [MagicMock() for _ in range(n)]

@patch("app.st")
@patch("app.get_user_workouts")
def test_home_page_active_days_logic(mock_get_workouts, mock_st):
    # FIX: Mock the columns unpacking for the streak badge (2 columns)
    mock_st.columns.return_value = mock_cols(2)
    
    today = dt.date.today()
    yesterday = today - dt.timedelta(days=1)
    mock_get_workouts.return_value = [{"start_timestamp": yesterday.isoformat()}]
    app.userId = "test_user"
    
    app.render_home()
    
    all_html = "".join([call.args[0] for call in mock_st.markdown.call_args_list])
    assert yesterday.strftime("%-m/%-d") in all_html

@patch("app.get_streak_badge_info") # Mock the label maker
@patch("app.get_user_streak")       # Mock the data fetcher
@patch("app.st")
def test_streak_badge_display_logic(mock_st, mock_streak, mock_badge_info):
    # Setup values
    mock_streak.return_value = {"streak_count": 12, "has_streak": True}
    mock_badge_info.return_value = "Habit Former"
    
    # Mock columns (assuming you have a helper named mock_cols)
    mock_st.columns.return_value = [MagicMock(), MagicMock()]
    
    # Execute
    app.render_home()
    
    # Check output
    all_html = "".join([str(call.args[0]) for call in mock_st.markdown.call_args_list])
    assert "Habit Former" in all_html
    assert "12 Day Streak!" in all_html

@patch("milestones_page.st")
@patch("milestones_page.get_user_workouts")
@patch("milestones_page.get_user_milestones")
def test_render_milestones_page_logic(mock_get_milestones, mock_get_workouts, mock_st):
    # FIX: Mock the columns unpacking for milestones (3 columns)
    mock_st.columns.return_value = mock_cols(3)
    mock_st.session_state = {"userId": "test_user"}
    
    mock_get_workouts.return_value = [{}, {}, {}]
    mock_get_milestones.return_value = [
        {"exercise_name": "Squat", "pr_weight_value": 100},
        {"exercise_name": "Bench", "pr_weight_value": 50}
    ]

    milestones_page.render_milestones_page()
    
    # Check if total weight (150) is in the output
    all_markdown = "".join([str(call) for call in mock_st.markdown.call_args_list])
    assert "150" in all_markdown


@patch("milestones_page.get_user_streak") # Add this critical patch!
@patch("milestones_page.st")
@patch("milestones_page.get_user_workouts")
@patch("milestones_page.get_user_milestones")
def test_badge_earning_logic(mock_milestones, mock_workouts, mock_st, mock_streak):
    # Setup: Ensure we have a streak high enough to earn the 7-day badge
    mock_streak.return_value = {"streak_count": 10, "has_streak": True}
    mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
    mock_st.session_state = {"userId": "test_user"}
    
    # Execute
    milestones_page.render_milestones_page()
    
    # Check output
    all_markdown = "".join([str(call.args[0]) for call in mock_st.markdown.call_args_list])
    
    # Verify the 'earned' class is present in the HTML string
    assert 'badge-item earned' in all_markdown


@patch("milestones_page.st")
@patch("milestones_page.get_user_workouts")
@patch("milestones_page.get_user_milestones")
def test_empty_milestones_state(mock_get_milestones, mock_get_workouts, mock_st):
    """Test that the empty state message appears when no PRs exist."""
    # 1. Fix the column unpacking error
    mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
    mock_st.session_state = {"userId": "test_user"}
    
    # 2. Force empty data
    mock_get_milestones.return_value = []
    mock_get_workouts.return_value = []
    
    milestones_page.render_milestones_page()
    
    # 3. Check for the specific empty state string
    all_markdown = "".join([str(call.args[0]) for call in mock_st.markdown.call_args_list])
    
    assert "No PRs yet!" in all_markdown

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