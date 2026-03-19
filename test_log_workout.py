import pytest
from unittest.mock import MagicMock, patch
import sys
import types

# ============================================================
# MOCK STREAMLIT
# We have to mock streamlit so the tests can run without
# a real Streamlit server
# ============================================================
st_mock = MagicMock()
st_mock.session_state = {}

# Make session_state behave like a real object (attribute access)
class FakeSessionState(dict):
    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError:
            raise AttributeError(key)
    def __setattr__(self, key, value):
        self[key] = value

st_mock.session_state = FakeSessionState()
sys.modules['streamlit'] = st_mock

# Now we can safely import our functions
# We import them directly so tests don't run the full Streamlit page
import importlib, types, time

# ============================================================
# COPY THE FUNCTIONS WE WANT TO TEST HERE
# (avoids running the full Streamlit page on import)
# ============================================================

DEFAULT_EXERCISES = [
    {"name": "Bicep Curls",  "sets": 3, "reps": 12, "weight": "30 lbs", "rest_seconds": 60},
    {"name": "Hammer Curls", "sets": 3, "reps": 10, "weight": "25 lbs", "rest_seconds": 90},
]

import streamlit as st

def format_time(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 60}:{str(seconds % 60).zfill(2)}"

def get_rest_seconds():
    if st.session_state.lw_custom_rest is not None:
        return st.session_state.lw_custom_rest
    ex = st.session_state.lw_exercises[st.session_state.lw_current_index]
    return ex.get("rest_seconds", 60)

def reset_timer():
    st.session_state.lw_timer_start    = time.time()
    st.session_state.lw_timer_duration = get_rest_seconds()
    st.session_state.lw_timer_running  = False
    st.session_state.lw_timer_remaining = None

def rest_source_label():
    if st.session_state.lw_custom_rest is not None:
        return "custom rest"
    ex = st.session_state.lw_exercises[st.session_state.lw_current_index]
    return "workout rest" if "rest_seconds" in ex else "default rest"

# ============================================================
# UPDATED HELPER — reset session state before each test
# ============================================================
def init_state():
    st.session_state.lw_exercises      = DEFAULT_EXERCISES.copy()
    st.session_state.lw_current_index  = 0
    st.session_state.lw_current_set    = 1 # NEW: Added for set tracking
    st.session_state.lw_custom_rest    = None
    st.session_state.lw_timer_start    = time.time()
    st.session_state.lw_timer_duration = 60
    st.session_state.lw_timer_running  = False
    st.session_state.lw_timer_remaining = 0 # NEW: Changed from None to 0 for math safety

# ============================================================
# NEW TESTS — Set and Exercise Logic
# ============================================================
class TestSetLogic:
    def setup_method(self):
        init_state()

    def test_initial_set_is_one(self):
        assert st.session_state.lw_current_set == 1

    def test_current_index_starts_at_zero(self):
        assert st.session_state.lw_current_index == 0

# ============================================================
# NEW TESTS — Progress Bar Logic
# ============================================================
class TestProgressBar:
    """
    Tests the logic used in the progress bar calculation:
    (Sets from finished exercises + (current_set or current_set - 1)) / Total Sets
    """
    def setup_method(self):
        init_state()

    def get_progress_val(self):
        # This mirrors the logic we wrote in your app
        exercises = st.session_state.lw_exercises
        curr_idx = st.session_state.lw_current_index
        current_set = st.session_state.lw_current_set
        
        total_workout_sets = sum(int(ex.get('sets', 1)) for ex in exercises)
        sets_completed_before_curr = sum(int(exercises[i].get('sets', 1)) for i in range(curr_idx))
        
        if st.session_state.lw_timer_running:
            current_progress_sets = sets_completed_before_curr + current_set
        else:
            current_progress_sets = sets_completed_before_curr + (current_set - 1)
            
        return min(1.0, current_progress_sets / total_workout_sets)

    def test_progress_is_zero_at_start(self):
        # No sets done, timer not running
        assert self.get_progress_val() == 0.0

    def test_progress_updates_during_rest(self):
        # If we finish Set 1 and the timer starts, progress should move
        st.session_state.lw_timer_running = True
        st.session_state.lw_current_set = 1
        # Total sets = 6 (3 for Bicep, 3 for Hammer). 1/6 = ~0.166
        assert self.get_progress_val() == pytest.approx(1/6)

    def test_progress_at_start_of_second_exercise(self):
        # Finished Exercise 1 (3 sets), starting Exercise 2 (Set 1), timer NOT running
        st.session_state.lw_current_index = 1
        st.session_state.lw_current_set = 1
        st.session_state.lw_timer_running = False
        # Should be 3/6 = 0.5
        assert self.get_progress_val() == 0.5

    def test_progress_hits_100_percent(self):
        # Last exercise (idx 1), last set (set 3), timer is RUNNING (rest after last set)
        st.session_state.lw_current_index = 1
        st.session_state.lw_current_set = 3
        st.session_state.lw_timer_running = True
        # 3 + 3 = 6/6 = 1.0
        assert self.get_progress_val() == 1.0

# ============================================================
# NEW TESTS — Dynamic Button State Logic
# ============================================================
class TestButtonLabels:
    def setup_method(self):
        init_state()

    def get_button_label(self):
        # Mirrors the dynamic button logic
        is_resting = st.session_state.lw_timer_running
        current_set = st.session_state.lw_current_set
        total_sets = DEFAULT_EXERCISES[st.session_state.lw_current_index]["sets"]
        
        if is_resting:
            return "Skip Rest"
        elif current_set < total_sets:
            return "Complete Set"
        else:
            return "Next Exercise"

    def test_label_during_work(self):
        assert "Complete Set" in self.get_button_label()

    def test_label_during_rest(self):
        st.session_state.lw_timer_running = True
        assert "Skip Rest" in self.get_button_label()

    def test_label_on_last_set(self):
        st.session_state.lw_current_set = 3 # Max sets for Bicep Curls
        assert "Next Exercise" in self.get_button_label()

# ============================================================
# TESTS — format_time
# ============================================================
class TestFormatTime:
    def test_zero_seconds(self):
        assert format_time(0) == "0:00"

    def test_under_a_minute(self):
        assert format_time(9)  == "0:09"
        assert format_time(30) == "0:30"
        assert format_time(59) == "0:59"

    def test_exactly_one_minute(self):
        assert format_time(60) == "1:00"

    def test_over_one_minute(self):
        assert format_time(90)  == "1:30"
        assert format_time(120) == "2:00"
        assert format_time(180) == "3:00"

    def test_negative_seconds_returns_zero(self):
        assert format_time(-5) == "0:00"

    def test_seconds_padded_with_zero(self):
        assert format_time(61) == "1:01"
        assert format_time(65) == "1:05"

# ============================================================
# TESTS — get_rest_seconds
# ============================================================
class TestGetRestSeconds:
    def setup_method(self):
        init_state()

    def test_returns_workout_rest_by_default(self):
        # Bicep Curls has rest_seconds=60
        assert get_rest_seconds() == 60

    def test_returns_custom_rest_when_set(self):
        st.session_state.lw_custom_rest = 120
        assert get_rest_seconds() == 120

    def test_custom_rest_overrides_workout_rest(self):
        st.session_state.lw_custom_rest = 45
        assert get_rest_seconds() == 45

    def test_returns_correct_rest_for_second_exercise(self):
        # Hammer Curls has rest_seconds=90
        st.session_state.lw_current_index = 1
        assert get_rest_seconds() == 90

    def test_returns_default_60_when_no_rest_seconds_defined(self):
        st.session_state.lw_exercises = [
            {"name": "Push Ups", "sets": 3, "reps": 10, "weight": "BW"}
        ]
        assert get_rest_seconds() == 60

# ============================================================
# TESTS — reset_timer
# ============================================================
class TestResetTimer:
    def setup_method(self):
        init_state()

    def test_timer_is_not_running_after_reset(self):
        st.session_state.lw_timer_running = True
        reset_timer()
        assert st.session_state.lw_timer_running == False

    def test_timer_remaining_is_cleared_after_reset(self):
        st.session_state.lw_timer_remaining = 30
        reset_timer()
        assert st.session_state.lw_timer_remaining is None

    def test_timer_duration_set_from_workout(self):
        reset_timer()
        assert st.session_state.lw_timer_duration == 60

    def test_timer_duration_set_from_custom_rest(self):
        st.session_state.lw_custom_rest = 90
        reset_timer()
        assert st.session_state.lw_timer_duration == 90

    def test_timer_start_is_recent(self):
        before = time.time()
        reset_timer()
        after = time.time()
        assert before <= st.session_state.lw_timer_start <= after

# ============================================================
# TESTS — rest_source_label
# ============================================================
class TestRestSourceLabel:
    def setup_method(self):
        init_state()

    def test_shows_workout_rest_by_default(self):
        assert rest_source_label() == "workout rest"

    def test_shows_custom_rest_when_set(self):
        st.session_state.lw_custom_rest = 45
        assert rest_source_label() == "custom rest"

    def test_shows_default_rest_when_no_rest_seconds(self):
        st.session_state.lw_exercises = [
            {"name": "Push Ups", "sets": 3, "reps": 10, "weight": "BW"}
        ]
        assert rest_source_label() == "default rest"

# ============================================================
# TESTS — default exercise data
# ============================================================
class TestDefaultExercises:
    def test_has_two_default_exercises(self):
        assert len(DEFAULT_EXERCISES) == 2

    def test_first_exercise_is_bicep_curls(self):
        assert DEFAULT_EXERCISES[0]["name"] == "Bicep Curls"

    def test_second_exercise_is_hammer_curls(self):
        assert DEFAULT_EXERCISES[1]["name"] == "Hammer Curls"

    def test_all_exercises_have_required_fields(self):
        required = {"name", "sets", "reps", "weight", "rest_seconds"}
        for ex in DEFAULT_EXERCISES:
            assert required.issubset(ex.keys()), f"{ex['name']} missing fields"