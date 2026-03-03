import streamlit as st
from routines_logic import RoutinesState, create_routine, add_exercise, remove_exercise, request_delete, cancel_delete, confirm_delete, start_routine
st.set_page_config(layout="wide")

st.title("Your Routines")
st.caption("Save workouts you repeat. Add exercises, then start when you're ready!")

# Fresh every session (no sample routines)
if "routines" not in st.session_state:
    st.session_state.routines = {}

if "confirm_delete" not in st.session_state:
    st.session_state.confirm_delete = {}

# Track which routine should stay open after reruns
if "open_routine" not in st.session_state:
    st.session_state.open_routine = None

# Create routine
with st.expander("Create a routine", expanded=False):
    with st.form("create_routine_form", clear_on_submit=True):
        name = st.text_input("Routine name", placeholder="e.g., Leg Day", key="routine_name_input")
        submitted = st.form_submit_button("Create")

    if submitted:
        routine_name = name.strip()
        if not routine_name:
            st.warning("Please enter a routine name.")
        elif routine_name in st.session_state.routines:
            st.warning("That routine already exists.")
        else:
            st.session_state.routines[routine_name] = []
            st.session_state.open_routine = routine_name
            st.success("Routine created.")
            st.rerun()

st.divider()

# Empty state
if not st.session_state.routines:
    st.info("No routines yet. Create your first routine above.")
    st.stop()

# Routine list
for routine_name in sorted(st.session_state.routines.keys()):
    exercises = st.session_state.routines[routine_name]
    exercise_count = len(exercises)

    is_open = (st.session_state.open_routine == routine_name)

    with st.expander(
        f"{routine_name}  ·  {exercise_count} exercise{'s' if exercise_count != 1 else ''}",
        expanded=is_open
    ):
        main_col, actions_col = st.columns([3, 1])

        # Exercises list
        with main_col:
            st.subheader("Exercises")
            if not exercises:
                st.caption("No exercises yet. Add one on the right.")
            else:
                for i, ex in enumerate(exercises):
                    ex_col, del_ex_col = st.columns([10, 1])
                    ex_col.write(f"• {ex}")
                    if del_ex_col.button("🗑️", key=f"rm_{routine_name}_{i}", help="Remove exercise"):
                        st.session_state.routines[routine_name].pop(i)
                        st.session_state.open_routine = routine_name
                        st.rerun()

        # Actions sidebar
        with actions_col:
            st.subheader("Actions")

            # Start routine -> redirect intent
            if st.button("▶️ Start Routine", key=f"start_{routine_name}", use_container_width=True):
                st.session_state.active_routine = routine_name
                st.session_state.open_routine = routine_name
                try:
                    # Update this path later to match your teammate's actual log workout filename
                    st.switch_page("pages/3_Log_Workout.py")
                except Exception:
                    st.info(
                        "Log Workout page not merged yet. This button is wired to redirect once it exists."
                    )

            # Delete routine with confirmation
            if st.button("🗑️ Delete Routine", key=f"delete_{routine_name}", use_container_width=True):
                st.session_state.confirm_delete[routine_name] = True
                st.session_state.open_routine = routine_name
                st.rerun()

            if st.session_state.confirm_delete.get(routine_name, False):
                st.warning(f"Are you sure you want to delete **{routine_name}**?")
                c1, c2 = st.columns(2)

                if c1.button("Yes", key=f"confirm_del_{routine_name}", use_container_width=True):
                    del st.session_state.routines[routine_name]
                    st.session_state.confirm_delete[routine_name] = False
                    st.session_state.open_routine = None
                    st.rerun()

                if c2.button("Cancel", key=f"cancel_del_{routine_name}", use_container_width=True):
                    st.session_state.confirm_delete[routine_name] = False
                    st.session_state.open_routine = routine_name
                    st.rerun()

            st.divider()
            st.subheader("Add Exercise")

            # Add exercise
            with st.form(f"add_exercise_form_{routine_name}", clear_on_submit=True):
                new_ex = st.text_input(
                    "New exercise name",
                    placeholder="e.g., Squats",
                    label_visibility="collapsed",
                    key=f"new_ex_input_{routine_name}",
                )
                add = st.form_submit_button("➕ Add")

                if add:
                    ex_name = new_ex.strip()
                    if not ex_name:
                        st.warning("Please enter an exercise name.")
                    else:
                        st.session_state.routines[routine_name].append(ex_name)
                        st.session_state.open_routine = routine_name
                        st.success("Exercise added.")
                        st.rerun()