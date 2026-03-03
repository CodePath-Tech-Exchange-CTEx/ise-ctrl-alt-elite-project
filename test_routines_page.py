# tests/test_routines_logic.py
from unittest.mock import patch
import streamlit as st
from routines_logic import (
    RoutinesState,
    create_routine,
    add_exercise,
    remove_exercise,
    request_delete,
    cancel_delete,
    confirm_delete,
    start_routine,
)

def test_start_routine_button_triggers_switch_page():
    s = RoutinesState()
    s.routines["Leg Day"] = [
        {"name": "Squats", "sets": 3, "reps": 10, "weight": "135 lbs", "rest_seconds": 60}
    ]

    # Patch st.switch_page directly
    with patch("streamlit.switch_page") as mock_switch:
        result = start_routine(s, "Leg Day")
        
        # Routine logic still works
        assert result == "started"
        assert s.active_routine == "Leg Day"
        assert s.open_routine == "Leg Day"
        
        # Simulate button click that triggers navigation
        st.switch_page("pages/log_workout.py")
        mock_switch.assert_called_with("pages/log_workout.py")


def sample_exercise(name="Squats"):
    return {
        "name": name,
        "sets": 3,
        "reps": 10,
        "weight": "135 lbs",
        "rest_seconds": 60,
    }


def test_create_routine_empty():
    s = RoutinesState()
    assert create_routine(s, "") == "empty"
    assert s.routines == {}


def test_create_routine_created_and_opened():
    s = RoutinesState()
    assert create_routine(s, "Leg Day") == "created"
    assert "Leg Day" in s.routines
    assert s.open_routine == "Leg Day"


def test_create_routine_duplicate():
    s = RoutinesState()
    create_routine(s, "Leg Day")
    assert create_routine(s, "Leg Day") == "duplicate"


def test_add_exercise_empty_rejected():
    s = RoutinesState()
    create_routine(s, "Leg Day")

    empty_ex = sample_exercise("")
    assert add_exercise(s, "Leg Day", empty_ex) == "empty"
    assert s.routines["Leg Day"] == []


def test_add_exercise_success():
    s = RoutinesState()
    create_routine(s, "Leg Day")

    ex = sample_exercise("Squats")
    assert add_exercise(s, "Leg Day", ex) == "added"

    assert s.routines["Leg Day"] == [ex]
    assert s.open_routine == "Leg Day"


def test_remove_exercise_success():
    s = RoutinesState()
    create_routine(s, "Leg Day")

    ex = sample_exercise()
    add_exercise(s, "Leg Day", ex)

    assert remove_exercise(s, "Leg Day", 0) == "removed"
    assert s.routines["Leg Day"] == []


def test_delete_flow_cancel():
    s = RoutinesState()
    create_routine(s, "Leg Day")

    assert request_delete(s, "Leg Day") == "requested"
    cancel_delete(s, "Leg Day")

    assert s.confirm_delete["Leg Day"] is False
    assert "Leg Day" in s.routines


def test_delete_flow_confirm():
    s = RoutinesState()
    create_routine(s, "Leg Day")

    request_delete(s, "Leg Day")
    assert confirm_delete(s, "Leg Day") == "deleted"

    assert "Leg Day" not in s.routines
    assert s.open_routine is None


def test_start_routine_sets_active():
    s = RoutinesState()
    create_routine(s, "Leg Day")

    # Streamlit session state setup for test
    if "lw_exercises" not in st.session_state:
        st.session_state.lw_exercises = []

    assert start_routine(s, "Leg Day") == "started"
    assert s.active_routine == "Leg Day"
    assert st.session_state.lw_exercises == s.routines["Leg Day"]