# ============================================================
# ROUTINES PAGE
# ============================================================

import streamlit as st
from routines_logic import (
    create_routine,
    add_exercise,
    remove_exercise,
    start_routine,
    load_routines_from_db
)

def render_routines_page():
    state = st.session_state.routines_state
    user_id = st.session_state.get("user_id", "user1")

    if not state.routines:
        load_routines_from_db(state, user_id)

    st.markdown('<p class="page-title">Routines</p>', unsafe_allow_html=True)
    st.caption("Create and manage structured workout routines.")

    # ------------------------------------------------------------
    # CREATE ROUTINE
    # ------------------------------------------------------------

    with st.form("create_routine_form"):
        routine_name = st.text_input("New Routine Name")
        submitted = st.form_submit_button("Create Routine", use_container_width=True)

        if submitted:
            result = create_routine(state, routine_name)

            if result == "empty":
                st.error("Routine name cannot be empty.")
            elif result == "duplicate":
                st.error("Routine already exists.")
            else:
                st.success("Routine created!")
                st.rerun()

    st.markdown("---")

    # ------------------------------------------------------------
    # SELECT ROUTINE
    # ------------------------------------------------------------

    if state.routines:
        selected = st.selectbox(
            "Select Routine",
            list(state.routines.keys()),
            index=list(state.routines.keys()).index(state.open_routine)
            if state.open_routine in state.routines else 0
        )
        state.open_routine = selected

        exercises = state.routines[selected]

        st.subheader("Exercises")

        # --------------------------------------------------------
        # DISPLAY EXERCISES (Manage Workouts Style)
        # --------------------------------------------------------

        for i, ex in enumerate(exercises):
            with st.container():
                col_name, col_up, col_down, col_del = st.columns([4, 1, 1, 1])

                col_name.markdown(f"""
                <div class="ex-card" style="margin-bottom:4px">
                <div class="ex-card-name">{i+1}. {ex['name']}</div>
                <div class="ex-card-meta">
                    {ex['sets']} sets · {ex['reps']} reps · {ex['weight']} · rest {ex.get('rest_seconds', 60)}s
                </div>
                </div>
                """, unsafe_allow_html=True)

                if col_up.button("↑", key=f"r_up_{i}", disabled=(i == 0)):
                    exercises[i], exercises[i-1] = exercises[i-1], exercises[i]
                    st.rerun()

                if col_down.button("↓", key=f"r_down_{i}", disabled=(i == len(exercises)-1)):
                    exercises[i], exercises[i+1] = exercises[i+1], exercises[i]
                    st.rerun()

                if col_del.button("✕", key=f"r_del_{i}"):
                    remove_exercise(state, selected, i)
                    st.rerun()

        st.markdown("---")

        # --------------------------------------------------------
        # ADD EXERCISE (Same Form As Manage Tab)
        # --------------------------------------------------------

        st.subheader("Add Exercise to Routine")

        with st.form("add_exercise_form", clear_on_submit=True):
            new_name = st.text_input("Exercise name")
            col1, col2, col3 = st.columns(3)

            with col1:
                new_sets = st.number_input("Sets", 1, 20, 3)
            with col2:
                new_reps = st.number_input("Reps", 1, 100, 10)
            with col3:
                new_weight = st.text_input("Weight", placeholder="e.g. 25 lbs")

            new_rest = st.slider("Rest period (seconds)", 15, 300, 60, step=5)

            submitted = st.form_submit_button("Add Exercise", use_container_width=True)

            if submitted:
                if new_name.strip():
                    add_exercise(
                        state,
                        selected,
                        {
                            "name": new_name.strip(),
                            "sets": int(new_sets),
                            "reps": int(new_reps),
                            "weight": new_weight.strip() or "BW",
                            "rest_seconds": int(new_rest),
                        }
                    )
                    st.success("Exercise added!")
                    st.rerun()
                else:
                    st.error("Please enter an exercise name.")

        st.markdown("---")

        # --------------------------------------------------------
        # START ROUTINE
        # --------------------------------------------------------

        if st.button("Start This Routine", use_container_width=True, type="primary"):
            result = start_routine(state, selected)
            
            if result == "started":
                st.switch_page("pages/log_workout.py") 

    else:
        st.info("Create a routine to get started.")