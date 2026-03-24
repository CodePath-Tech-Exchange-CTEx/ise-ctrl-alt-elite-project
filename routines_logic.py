# routines_logic.py
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class RoutinesState:
    routines: Dict[str, List[dict]] = field(default_factory=dict)
    confirm_delete: Dict[str, bool] = field(default_factory=dict)
    open_routine: str | None = None
    active_routine: str | None = None


def create_routine(state: RoutinesState, name: str) -> str:
    """Create a routine. Returns status: 'empty'|'duplicate'|'created'."""
    routine_name = (name or "").strip()
    if not routine_name:
        return "empty"
    if routine_name in state.routines:
        return "duplicate"
    state.routines[routine_name] = []
    state.open_routine = routine_name
    return "created"


def add_exercise(state: RoutinesState, routine_name: str, exercise_data: dict) -> str:
    """Add exercise to a routine. Returns 'missing_routine'|'empty'|'added'."""
    
    if routine_name not in state.routines:
        return "missing_routine"

    # Validate exercise name only
    name = exercise_data.get("name", "").strip()
    if not name:
        return "empty"

    state.routines[routine_name].append(exercise_data)
    state.open_routine = routine_name
    return "added"


def remove_exercise(state: RoutinesState, routine_name: str, index: int) -> str:
    """Remove exercise by index. Returns 'missing_routine'|'bad_index'|'removed'."""
    if routine_name not in state.routines:
        return "missing_routine"
    if index < 0 or index >= len(state.routines[routine_name]):
        return "bad_index"
    state.routines[routine_name].pop(index)
    state.open_routine = routine_name
    return "removed"


def request_delete(state: RoutinesState, routine_name: str) -> str:
    """Mark routine for delete confirmation. Returns 'missing_routine'|'requested'."""
    if routine_name not in state.routines:
        return "missing_routine"
    state.confirm_delete[routine_name] = True
    state.open_routine = routine_name
    return "requested"


def cancel_delete(state: RoutinesState, routine_name: str) -> None:
    state.confirm_delete[routine_name] = False
    state.open_routine = routine_name


def confirm_delete(state: RoutinesState, routine_name: str) -> str:
    """Delete the routine. Returns 'missing_routine'|'deleted'."""
    if routine_name not in state.routines:
        return "missing_routine"
    del state.routines[routine_name]
    state.confirm_delete[routine_name] = False
    state.open_routine = None
    return "deleted"


def start_routine(state: RoutinesState, routine_name: str) -> str:
    """Start routine. Returns 'missing_routine'|'started'."""
    if routine_name not in state.routines:
        return "missing_routine"
    state.active_routine = routine_name
    state.open_routine = routine_name

    import streamlit as st 
    st.session_state.lw_exercises = state.routines[routine_name].copy()
    return "started"

def load_routines_from_db(state: RoutinesState, user_id: str) -> None:
    from data_fetcher import get_user_routines

    routines = get_user_routines(user_id)
    state.routines = routines if routines else {}

    if state.routines:
        if state.open_routine not in state.routines:
            state.open_routine = next(iter(state.routines))
    else:
        state.open_routine = None