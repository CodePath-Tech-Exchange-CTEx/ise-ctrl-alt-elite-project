#############################################################################
# data_fetcher_test.py
# Unit tests for data_fetcher.py using mocking so tests run without
# a real BigQuery connection and without breaking other test files.
#############################################################################

import pytest
import datetime as dt
from unittest.mock import patch, MagicMock
from datetime import datetime

# ============================================================
# MOCK SETUP
# We mock at the function level using patch.object instead of
# replacing the entire streamlit module, which would break
# modules_test.py and other test files.
# ============================================================
import data_fetcher
from data_fetcher import (
    get_user_workouts,
    get_user_milestones,
    # ADD THESE TWO:
    get_user_streak,
    get_streak_badge_info 
)

# ============================================================
# MOCK DATA
# ============================================================
MOCK_USERS = [{
    "UserID":      "user1",
    "Username":    "remi_the_rems",
    "Email":       "remi@example.com",
    "DateOfBirth": "1990-01-01",
}]

MOCK_WORKOUTS_RAW = [
    {
        "WorkoutID":      "workout1",
        "UserID":         "user1",
        "RoutineID":      "routine1",
        "StartTimestamp": "2024-07-29T07:00:00",
        "EndTimestamp":   "2024-07-29T08:00:00",
        "date":           "2024-07-29",
    },
    {
        "WorkoutID":      "workout2",
        "UserID":         "user1",
        "RoutineID":      "routine2",
        "StartTimestamp": "2024-07-31T09:00:00",
        "EndTimestamp":   "2024-07-31T10:00:00",
        "date":           "2024-07-31",
    },
]

MOCK_EXERCISES = [
    {
        "ExerciseID":  "exercise1",
        "Name":        "Bicep Curls",
        "MuscleGroup": "Biceps",
        "Sets":        3,
        "Reps":        12,
        "WeightValue": 30.0,
        "WeightUnit":  "lbs",
        "RestSeconds": 60,
    },
    {
        "ExerciseID":  "exercise2",
        "Name":        "Hammer Curls",
        "MuscleGroup": "Biceps",
        "Sets":        3,
        "Reps":        10,
        "WeightValue": 25.0,
        "WeightUnit":  "lbs",
        "RestSeconds": 90,
    },
]

MOCK_MILESTONES_RAW = [
    {
        "MilestoneID":   "milestone1",
        "ExerciseName":  "Bicep Curls",
        "PRWeightValue": 35.0,
        "PRWeightUnit":  "lbs",
        "DateAchieved":  "2024-07-29",
    }
]

# Add this helper to data_fetcher_test.py if it's missing
def create_mock_workout(date_str):
    """Helper to create a workout dict for testing."""
    return {
        "WorkoutID": "test-uuid",
        "UserID": "user1",
        "start_timestamp": f"{date_str} 10:00:00",
        "date": date_str
    }

# ============================================================
# TESTS — get_user_workouts
# ============================================================
class TestGetUserWorkouts:
    def test_returns_list(self):
        with patch.object(data_fetcher, 'client', MagicMock()):
            with patch.object(data_fetcher, '_query', return_value=MOCK_WORKOUTS_RAW):
                result = data_fetcher.get_user_workouts("user1")
                assert isinstance(result, list)

    def test_returns_correct_count(self):
        with patch.object(data_fetcher, 'client', MagicMock()):
            with patch.object(data_fetcher, '_query', return_value=MOCK_WORKOUTS_RAW):
                result = data_fetcher.get_user_workouts("user1")
                assert len(result) == 2

    def test_has_required_keys(self):
        with patch.object(data_fetcher, 'client', MagicMock()):
            with patch.object(data_fetcher, '_query', return_value=MOCK_WORKOUTS_RAW):
                result = data_fetcher.get_user_workouts("user1")
                required = {"workout_id", "start_timestamp", "end_timestamp",
                            "start_lat_lng", "end_lat_lng", "distance",
                            "steps", "calories_burned"}
                assert required.issubset(result[0].keys())

    def test_returns_empty_list_when_no_client(self):
        with patch.object(data_fetcher, 'client', None):
            result = data_fetcher.get_user_workouts("user1")
            assert result == []

    def test_workout_id_is_populated(self):
        with patch.object(data_fetcher, 'client', MagicMock()):
            with patch.object(data_fetcher, '_query', return_value=MOCK_WORKOUTS_RAW):
                result = data_fetcher.get_user_workouts("user1")
                assert result[0]["workout_id"] == "workout1"

# ============================================================
# TESTS — get_user_profile
# ============================================================
class TestGetUserProfile:
    def test_returns_dict(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_USERS):
            result = data_fetcher.get_user_profile("user1")
            assert isinstance(result, dict)

    def test_has_required_keys(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_USERS):
            result = data_fetcher.get_user_profile("user1")
            required = {"full_name", "username", "date_of_birth",
                        "profile_image", "friends"}
            assert required.issubset(result.keys())

    def test_returns_default_when_user_not_found(self):
        with patch.object(data_fetcher, '_query', return_value=[]):
            result = data_fetcher.get_user_profile("nonexistent")
            assert result["username"] == "nonexistent"
            assert result["friends"] == []

    def test_username_is_populated(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_USERS):
            result = data_fetcher.get_user_profile("user1")
            assert result["username"] == "remi_the_rems"

    def test_friends_is_list(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_USERS):
            result = data_fetcher.get_user_profile("user1")
            assert isinstance(result["friends"], list)

# ============================================================
# TESTS — get_user_posts
# ============================================================
class TestGetUserPosts:
    def test_returns_list(self):
        result = data_fetcher.get_user_posts("user1")
        assert isinstance(result, list)

# ============================================================
# TESTS — get_user_sensor_data
# ============================================================
class TestGetUserSensorData:
    def test_returns_list(self):
        result = data_fetcher.get_user_sensor_data("user1", "workout1")
        assert isinstance(result, list)

# ============================================================
# TESTS — get_genai_advice
# ============================================================
class TestGetGenaiAdvice:
    def test_returns_dict(self):
        with patch.object(data_fetcher, 'get_user_workouts', return_value=[]):
            with patch('data_fetcher.get_genai_advice', wraps=data_fetcher.get_genai_advice):
                # patch recs import to fail so fallback runs
                with patch.dict('sys.modules', {'recs': None}):
                    result = data_fetcher.get_genai_advice("user1")
                    assert isinstance(result, dict)

    def test_has_required_keys(self):
        with patch.object(data_fetcher, 'get_user_workouts', return_value=[]):
            with patch.dict('sys.modules', {'recs': None}):
                result = data_fetcher.get_genai_advice("user1")
                required = {"advice_id", "timestamp", "content", "image"}
                assert required.issubset(result.keys())

    def test_content_is_string(self):
        with patch.object(data_fetcher, 'get_user_workouts', return_value=[]):
            with patch.dict('sys.modules', {'recs': None}):
                result = data_fetcher.get_genai_advice("user1")
                assert isinstance(result["content"], str)

    def test_image_is_none(self):
        with patch.object(data_fetcher, 'get_user_workouts', return_value=[]):
            with patch.dict('sys.modules', {'recs': None}):
                result = data_fetcher.get_genai_advice("user1")
                assert result["image"] is None

# ============================================================
# TESTS — get_workout_plan
# ============================================================
class TestGetWorkoutPlan:
    def test_returns_list(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_EXERCISES):
            result = data_fetcher.get_workout_plan("routine1")
            assert isinstance(result, list)

    def test_returns_correct_exercises(self):
        with patch.object(data_fetcher, 'client', MagicMock()):
            with patch.object(data_fetcher, '_query', return_value=MOCK_EXERCISES):
                result = data_fetcher.get_workout_plan("routine1")
                assert result[0]["Name"] == "Bicep Curls"

    def test_returns_empty_when_no_client(self):
        with patch.object(data_fetcher, 'client', None):
            result = data_fetcher.get_workout_plan("routine1")
            assert result == []

    def test_returns_empty_when_not_found(self):
        with patch.object(data_fetcher, '_query', return_value=[]):
            result = data_fetcher.get_workout_plan("nonexistent")
            assert result == []

# ============================================================
# TESTS — get_user_milestones
# ============================================================
class TestGetUserMilestones:
    def test_returns_list(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_MILESTONES_RAW):
            result = data_fetcher.get_user_milestones("user1")
            assert isinstance(result, list)

    def test_has_required_keys(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_MILESTONES_RAW):
            result = data_fetcher.get_user_milestones("user1")
            required = {"milestone_id", "exercise_name", "pr_weight_value",
                        "pr_weight_unit", "date_achieved"}
            assert required.issubset(result[0].keys())

    def test_returns_empty_when_no_milestones(self):
        with patch.object(data_fetcher, '_query', return_value=[]):
            result = data_fetcher.get_user_milestones("user1")
            assert result == []

## --- Streak Logic Tests ---
class testStreak:
    def test_get_user_streak_no_workouts():
        """Test that an empty workout list returns a 0 streak."""
        with patch('data_fetcher.get_user_workouts') as mock_fetch:
            mock_fetch.return_value = []
            result = get_user_streak("user1")
            assert result["streak_count"] == 0
            assert result["has_streak"] is False

    def test_get_user_streak_active_today():
        """Test a 3-day streak including today."""
        today = datetime.now().date()
        d1 = (today).isoformat()
        d2 = (today - dt.timedelta(days=1)).isoformat()
        d3 = (today - dt.timedelta(days=2)).isoformat()
        
        mock_data = [create_mock_workout(d1), create_mock_workout(d2), create_mock_workout(d3)]
        
        with patch('data_fetcher.get_user_workouts') as mock_fetch:
            mock_fetch.return_value = mock_data
            result = get_user_streak("user1")
            assert result["streak_count"] == 3
            assert result["has_streak"] is True

    def test_get_user_streak_broken_streak():
        """Test that a gap in days breaks the streak."""
        today = datetime.now().date()
        d1 = (today).isoformat()
        d3 = (today - dt.timedelta(days=2)).isoformat() # Gap on yesterday
        
        mock_data = [create_mock_workout(d1), create_mock_workout(d3)]
        
        with patch('data_fetcher.get_user_workouts') as mock_fetch:
            mock_fetch.return_value = mock_data
            result = get_user_streak("user1")
            # Streak should only be 1 (today) because yesterday was missed
            assert result["streak_count"] == 1

    def test_get_user_streak_stale_streak():
        """Test that if the last workout was 2 days ago, streak is 0."""
        two_days_ago = (datetime.now().date() - dt.timedelta(days=2)).isoformat()
        
        with patch('data_fetcher.get_user_workouts') as mock_fetch:
            mock_fetch.return_value = [create_mock_workout(two_days_ago)]
            result = get_user_streak("user1")
            assert result["streak_count"] == 0

    ## --- Badge Logic Tests ---

    @pytest.mark.parametrize("streak_count, expected_badge", [
        (0, "On the Rise"),
        (7, "Consistent Starter"),
        (14, "Habit Former"),
        (30, "Iron Will"),
        (400, "Legendary Athlete"),
    ])
    def test_get_streak_badge_info(self, streak_count, expected_badge):
        """Verify badge names map correctly to streak counts."""
        # Note the 'self' above—this was the missing piece!
        result = get_streak_badge_info(streak_count)
        assert result == expected_badge