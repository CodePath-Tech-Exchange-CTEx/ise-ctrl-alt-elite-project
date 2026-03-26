# ============================================================
# ROUTINES PAGE
# ============================================================

import streamlit as st
from data_fetcher import get_user_routines_all, get_workout_plan

def render_routines_page():
    st.markdown('<p class="page-title">Routines</p>', unsafe_allow_html=True)
    st.caption("View your saved workout routines and exercises.")

    user_id = st.session_state.get("user_id", "user1")
    routines = get_user_routines_all(user_id)

    if not routines:
        st.info("No routines found for this user.")
        return

    routine_names = [routine["Name"] for routine in routines]

    selected_name = st.selectbox(
        "Select Routine",
        routine_names
    )

    selected_routine = next(
        (routine for routine in routines if routine["Name"] == selected_name),
        None
    )

    if not selected_routine:
        st.error("Could not load selected routine.")
        return

    st.subheader(selected_routine["Name"])

    if selected_routine.get("Description"):
        st.caption(selected_routine["Description"])

    exercises = get_workout_plan(selected_routine["RoutineID"])

    st.markdown("---")
    st.subheader("Exercises")

    if not exercises:
        st.warning("No exercises found for this routine.")
        return

    for i, ex in enumerate(exercises, start=1):
        name = ex.get("Name", "Unnamed Exercise")
        sets = ex.get("Sets", "-")
        reps = ex.get("Reps", "-")
        weight_value = ex.get("WeightValue")
        weight_unit = ex.get("WeightUnit", "")
        rest = ex.get("RestSeconds", "-")
        muscle_group = ex.get("MuscleGroup", "")

        if weight_value is None or weight_value == "":
            weight_text = "Bodyweight"
        else:
            weight_text = f"{weight_value} {weight_unit}".strip()

        st.markdown(f"""
        <div class="ex-card" style="margin-bottom:8px">
            <div class="ex-card-name">{i}. {name}</div>
            <div class="ex-card-meta">
                {sets} sets · {reps} reps · {weight_text} · rest {rest}s
            </div>
            <div class="ex-card-meta">
                {muscle_group}
            </div>
        </div>
        """, unsafe_allow_html=True)