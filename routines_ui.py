# ============================================================
# ROUTINES PAGE
# ============================================================

import streamlit as st
from data_fetcher import get_user_routines_all, get_workout_plan, save_routine

def _inject_styles():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;600;700;800&display=swap');
    .rt-wrap { max-width:680px; margin:0 auto; padding:0 8px; }
    .rt-header { font-family:'DM Sans',sans-serif; font-size:28px; font-weight:800; letter-spacing:-0.5px; margin:0; color:#111; }
    .rt-sub { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.2em; text-transform:uppercase; color:#aaa; margin-top:4px; }
    .section-title { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.25em; text-transform:uppercase; color:#aaa; margin:18px 0 10px 0; }
    .ex-card { background:#f5f5f5; border:1.5px solid #e8e8e8; border-radius:14px; padding:16px 18px; margin-bottom:10px; }
    .ex-card-name { font-family:'DM Sans',sans-serif; font-size:17px; font-weight:700; color:#111; margin-bottom:2px; }
    .ex-card-meta { font-family:'DM Mono',monospace; font-size:11px; color:#aaa; letter-spacing:0.08em; margin-top:4px; }
    </style>
    """, unsafe_allow_html=True)

def render_routines_page():
    _inject_styles()

    st.markdown('<div class="rt-wrap">', unsafe_allow_html=True)
    st.markdown('<p class="rt-header">Routines</p>', unsafe_allow_html=True)
    st.markdown('<p class="rt-sub">View and manage your workout library</p>', unsafe_allow_html=True)

    user_id = st.session_state.get("userId", "user1") # Use "userId" for consistency with app.py

    if "temp_exercises" not in st.session_state:
        st.session_state["temp_exercises"] = []

    st.markdown("<br>", unsafe_allow_html=True)

    # --- New Routine Creation Section ---
    st.markdown('<p class="section-title">Create New Routine</p>', unsafe_allow_html=True)
    
    new_routine_name = st.text_input("Routine Name", placeholder="e.g., Full Body Workout")
    
    st.write("**Add Exercises to Routine**")
    col_ex, col_s, col_r = st.columns([3, 1, 1])
    with col_ex:
        ex_name = st.text_input("Exercise Name", key="new_ex_name_input")
    with col_s:
        ex_sets = st.number_input("Sets", 1, 20, 3, key="new_ex_sets_input")
    with col_r:
        ex_reps = st.number_input("Reps", 1, 100, 10, key="new_ex_reps_input")
        
    if st.button("Add Exercise"):
        if ex_name:
            st.session_state["temp_exercises"].append({
                "name": ex_name,
                "sets": ex_sets,
                "reps": ex_reps
            })
        else:
            st.warning("Please enter an exercise name.")

    if st.session_state["temp_exercises"]:
        st.markdown('<p class="section-title">Pending Exercises</p>', unsafe_allow_html=True)
        for i, ex in enumerate(st.session_state["temp_exercises"]):
            st.markdown(f"""
            <div class="ex-card">
                <div class="ex-card-name">{i+1}. {ex['name']}</div>
                <div class="ex-card-meta">
                    {ex['sets']} sets · {ex['reps']} reps
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        if st.button("Clear Pending List"): st.session_state["temp_exercises"] = []; st.rerun()

    if st.button("Create Routine", type="primary"):
        if not new_routine_name:
            st.warning("Routine name cannot be empty.")
        elif not st.session_state["temp_exercises"]:
            st.warning("Please add at least one exercise.")
        else:
            if save_routine(user_id, new_routine_name, st.session_state["temp_exercises"]):
                st.success(f"Routine '{new_routine_name}' created successfully!")
                st.session_state["temp_exercises"] = [] # Reset pending list
                st.session_state["selected_routine_name"] = new_routine_name 
                st.rerun()
            else:
                st.error("Failed to create routine. Please try again.")

    st.markdown("---")
    # --- End New Routine Creation Section ---

    routines = get_user_routines_all(user_id)
    if not routines:
        st.info("No routines found for this user.")
        return

    st.markdown('<p class="section-title">My Saved Routines</p>', unsafe_allow_html=True)

    routine_names = [routine["Name"] for routine in routines]

    selected_name = st.selectbox(
        "Select Routine", 
        routine_names,
        # Pre-select the newly created routine if available
        index=routine_names.index(st.session_state["selected_routine_name"]) 
              if "selected_routine_name" in st.session_state and st.session_state["selected_routine_name"] in routine_names 
              else 0

    )

    selected_routine = next(
        (routine for routine in routines if routine["Name"] == selected_name),
        None
    )

    if not selected_routine:
        st.error("Could not load selected routine.")
        return
    
    if selected_routine.get("Description"):
        st.caption(selected_routine["Description"])

    exercises = get_workout_plan(selected_routine["RoutineID"])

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

    st.markdown('</div>', unsafe_allow_html=True)