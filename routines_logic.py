# routines_logic.py
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List
#Added for writing routine
import streamlit as st
from data_fetcher import save_routine_to_db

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
    #Added for writing routine
    save_routine_to_db(
        user_id=st.session_state.get("user_id", "user1"),
        routine_name=routine_name,
        exercises=[],
    )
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
    #Added for writing exercies to db
    save_routine_to_db(
        user_id=st.session_state.get("user_id", "user1"),
        routine_name=routine_name,
        exercises=state.routines[routine_name],
    )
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
    # state.active_routine = routine_name
    # state.open_routine = routine_name

    import streamlit as st 
    import uuid
    from datetime import datetime
    #Added for the loggind exercies and routine
    converted = []
    for ex in state.routines[routine_name]:
        converted.append({
            "ExerciseID": ex.get("exercise_id", str(uuid.uuid4())),
            "Name": ex.get("name", ""),
            "Sets": int(ex.get("sets", 3)),
            "Reps": int(ex.get("reps", 10)),
            "WeightValue": float(ex.get("weight_value", 0)),
            "WeightUnit": ex.get("weight_unit", "lbs"),
            "RestSeconds": int(ex.get("rest_seconds", 60)),
        })

    st.session_state.lw_exercises = converted
    st.session_state.lw_current_index = 0
    st.session_state.lw_start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return "started"