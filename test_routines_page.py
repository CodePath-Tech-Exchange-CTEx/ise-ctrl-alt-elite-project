# tests/test_routines_logic.py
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
    assert add_exercise(s, "Leg Day", "") == "empty"
    assert s.routines["Leg Day"] == []


def test_add_exercise_success():
    s = RoutinesState()
    create_routine(s, "Leg Day")
    assert add_exercise(s, "Leg Day", "Squats") == "added"
    assert s.routines["Leg Day"] == ["Squats"]
    assert s.open_routine == "Leg Day"


def test_remove_exercise_success():
    s = RoutinesState()
    create_routine(s, "Leg Day")
    add_exercise(s, "Leg Day", "Squats")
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
    assert start_routine(s, "Leg Day") == "started"
    assert s.active_routine == "Leg Day"