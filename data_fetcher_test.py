#############################################################################
# data_fetcher_test.py
# Unit tests for data_fetcher.py using mocking so tests run without
# a real BigQuery connection.
#############################################################################

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime

# ============================================================
# MOCK SETUP — patch bigquery client before importing
# ============================================================
import sys
import types

# Mock streamlit secrets so import doesn't fail
st_mock = MagicMock()
st_mock.secrets = {}
sys.modules['streamlit'] = st_mock

# Mock google cloud modules
sys.modules['google'] = MagicMock()
sys.modules['google.cloud'] = MagicMock()
sys.modules['google.cloud.bigquery'] = MagicMock()
sys.modules['google.oauth2'] = MagicMock()
sys.modules['google.oauth2.service_account'] = MagicMock()
sys.modules['google.api_core'] = MagicMock()
sys.modules['google.api_core.exceptions'] = MagicMock()

import data_fetcher

# ============================================================
# MOCK DATA
# ============================================================
MOCK_USERS = [{
    "UserID":      "user1",
    "Username":    "remi_the_rems",
    "Email":       "remi@example.com",
    "DateOfBirth": "1990-01-01",
}]

MOCK_WORKOUTS = [
    {
        "WorkoutID":       "workout1",
        "UserID":          "user1",
        "RoutineID":       "routine1",
        "StartTimestamp":  "2024-07-29T07:00:00",
        "EndTimestamp":    "2024-07-29T08:00:00",
        "DateLogged":      "2024-07-29",
    },
    {
        "WorkoutID":       "workout2",
        "UserID":          "user1",
        "RoutineID":       "routine2",
        "StartTimestamp":  "2024-07-31T09:00:00",
        "EndTimestamp":    "2024-07-31T10:00:00",
        "DateLogged":      "2024-07-31",
    },
]

MOCK_EXERCISES = [
    {
        "ExerciseID":   "exercise1",
        "Name":         "Bicep Curls",
        "MuscleGroup":  "Biceps",
        "Sets":         3,
        "Reps":         12,
        "WeightValue":  30.0,
        "WeightUnit":   "lbs",
        "RestSeconds":  60,
    },
    {
        "ExerciseID":   "exercise2",
        "Name":         "Hammer Curls",
        "MuscleGroup":  "Biceps",
        "Sets":         3,
        "Reps":         10,
        "WeightValue":  25.0,
        "WeightUnit":   "lbs",
        "RestSeconds":  90,
    },
]

MOCK_MILESTONES = [
    {
        "MilestoneID":   "milestone1",
        "ExerciseName":  "Bicep Curls",
        "PRWeightValue": 35.0,
        "PRWeightUnit":  "lbs",
        "DateAchieved":  "2024-07-29",
    }
]

# ============================================================
# TESTS — get_user_workouts
# ============================================================
class TestGetUserWorkouts:
    def test_returns_list(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_WORKOUTS):
            result = data_fetcher.get_user_workouts("user1")
            assert isinstance(result, list)

    def test_returns_correct_count(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_WORKOUTS):
            result = data_fetcher.get_user_workouts("user1")
            assert len(result) == 2

    def test_has_required_keys(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_WORKOUTS):
            result = data_fetcher.get_user_workouts("user1")
            required = {"workout_id", "start_timestamp", "end_timestamp",
                        "start_lat_lng", "end_lat_lng", "distance", "steps", "calories_burned"}
            assert required.issubset(result[0].keys())

    def test_returns_empty_list_when_no_client(self):
        with patch.object(data_fetcher, '_query', return_value=[]):
            result = data_fetcher.get_user_workouts("user1")
            assert result == []

    def test_workout_id_is_populated(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_WORKOUTS):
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
            required = {"full_name", "username", "date_of_birth", "profile_image", "friends"}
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
            result = data_fetcher.get_genai_advice("user1")
            assert isinstance(result, dict)

    def test_has_required_keys(self):
        with patch.object(data_fetcher, 'get_user_workouts', return_value=[]):
            result = data_fetcher.get_genai_advice("user1")
            required = {"advice_id", "timestamp", "content", "image"}
            assert required.issubset(result.keys())

    def test_content_is_string(self):
        with patch.object(data_fetcher, 'get_user_workouts', return_value=[]):
            result = data_fetcher.get_genai_advice("user1")
            assert isinstance(result["content"], str)

    def test_content_changes_with_workout_count(self):
        with patch.object(data_fetcher, 'get_user_workouts', return_value=[]):
            no_workouts = data_fetcher.get_genai_advice("user1")
        with patch.object(data_fetcher, 'get_user_workouts', return_value=MOCK_WORKOUTS):
            with_workouts = data_fetcher.get_genai_advice("user1")
        assert no_workouts["content"] != with_workouts["content"]

    def test_image_is_none(self):
        with patch.object(data_fetcher, 'get_user_workouts', return_value=[]):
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
        with patch.object(data_fetcher, '_query', return_value=MOCK_EXERCISES):
            result = data_fetcher.get_workout_plan("routine1")
            assert result[0]["Name"] == "Bicep Curls"

    def test_returns_empty_when_not_found(self):
        with patch.object(data_fetcher, '_query', return_value=[]):
            result = data_fetcher.get_workout_plan("nonexistent")
            assert result == []

# ============================================================
# TESTS — get_user_milestones
# ============================================================
class TestGetUserMilestones:
    def test_returns_list(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_MILESTONES):
            result = data_fetcher.get_user_milestones("user1")
            assert isinstance(result, list)

    def test_has_required_keys(self):
        with patch.object(data_fetcher, '_query', return_value=MOCK_MILESTONES):
            result = data_fetcher.get_user_milestones("user1")
            required = {"milestone_id", "exercise_name", "pr_weight_value",
                        "pr_weight_unit", "date_achieved"}
            assert required.issubset(result[0].keys())

    def test_returns_empty_when_no_milestones(self):
        with patch.object(data_fetcher, '_query', return_value=[]):
            result = data_fetcher.get_user_milestones("user1")
            assert result == []