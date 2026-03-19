#############################################################################
# app.py
# Entrypoint for the app — now using navigation_module for top navigation.
#############################################################################

import streamlit as st
import routines_logic as logic
from routines_ui import render_routines_page
from log_workout import render_log_workout

from data_fetcher import (
    get_workout_plan,
    save_finished_workout,
    get_user_profile,      # Add this
    get_user_workouts,     # Add this
    get_user_posts,        # Add this
    get_genai_advice,      # Add this
    get_user_sensor_data   # Add this (if used in render_workouts)
)

from modules import (
    display_my_custom_component,
    display_post,
    display_genai_advice,
    display_activity_summary,
    display_recent_workouts,
    display_days_active_calendar,

)
from data_fetcher import (
    get_workout_plan,
    save_finished_workout
)

from routines_logic import RoutinesState

if "routines_state" not in st.session_state:
    st.session_state.routines_state = RoutinesState()


import navigation_module as nav  # the new module we just added

userId = "user1"


# ---------------- Page renderers ----------------
# each function below is a self-contained renderer for one nav tab

import routines_logic as logic

def render_routines():
    st.header("Workout Routines")
    state = st.session_state.routines_state

    # --- UI to Create a New Routine ---
    with st.expander("➕ Create New Routine"):
        new_name = st.text_input("Routine Name", key="new_routine_name")
        if st.button("Save Routine"):
            result = logic.create_routine(state, new_name)
            if result == "created":
                st.success(f"Created {new_name}!")
                st.rerun()
            elif result == "duplicate":
                st.error("That name already exists.")

    # --- List Existing Routines ---
    if not state.routines:
        st.info("You haven't created any routines yet.")
    else:
        for name in list(state.routines.keys()):
            col1, col2 = st.columns([4, 1])
            with col1:
                if st.button(f"📖 {name}", key=f"open_{name}"):
                    state.open_routine = name
            with col2:
                if st.button("🗑️", key=f"del_{name}"):
                    logic.request_delete(state, name)

            # Show details if this routine is open
            if state.open_routine == name:
                st.write(f"Exercises in **{name}**:")
                for i, ex in enumerate(state.routines[name]):
                    st.text(f"{i+1}. {ex.get('name')}")
                
                # Simple add exercise UI
                ex_name = st.text_input("Exercise Name", key=f"ex_input_{name}")
                if st.button("Add Exercise", key=f"add_btn_{name}"):
                    logic.add_exercise(state, name, {"name": ex_name})
                    st.rerun()

def render_home():
    """Render the Home tab content."""
    st.title("Welcome to SDS!")

    # Quick welcome + custom component demo
    value = st.text_input("Enter your name", "")
    display_my_custom_component(value)

    # Profile summary in a smaller area
    try:
        profile = get_user_profile(userId)
    except Exception as e:
        st.error(f"Could not load profile: {e}")
        profile = {}

    col1, col2 = st.columns([1, 3])
    with col1:
        if profile.get("profile_image"):
            st.image(profile.get("profile_image"), width=120)
    with col2:
        st.markdown(f"**{profile.get('full_name', 'Unknown')}**")
        st.write(f"@{profile.get('username', '')}")
        st.write(f"Friends: {len(profile.get('friends', []))}")

    st.markdown("---")
    st.write("This is a short overview. Use the tabs above to navigate to Posts, "
             "Workouts, Advice and Profile pages.")


def render_posts():
    """Render the Posts tab content."""
    st.header("Posts")
    try:
        profile = get_user_profile(userId)
    except Exception as e:
        st.error(f"Profile load failed: {e}")
        profile = {}

    try:
        posts = get_user_posts(userId)
    except Exception as e:
        st.error(f"Failed to load posts: {e}")
        posts = []

    if not posts:
        st.info("No posts yet.")
        return

    for p in posts:
        display_post(
            username=profile.get("username", p.get("user_id")),
            user_image=profile.get("profile_image"),
            timestamp=p.get("timestamp"),
            content=p.get("content"),
            post_image=p.get("image") if p.get("image") != "image_url" else None,
        )


def render_workouts():
    """Render the Workouts tab content."""
    st.header("Workouts")
    try:
        workouts = get_user_workouts(userId)
    except Exception as e:
        st.error(f"Failed to load workouts: {e}")
        workouts = []

    display_activity_summary(workouts)
    display_recent_workouts(workouts)

    if workouts:
        first_workout_id = workouts[0].get("workout_id")
        if first_workout_id:
            st.subheader("Sensor data preview (first workout)")
            try:
                sensor_data = get_user_sensor_data(userId, first_workout_id)
                st.write(f"Showing {len(sensor_data)} sensor points.")
                if sensor_data:
                    st.table(sensor_data[:5])
            except Exception as e:
                st.error(f"Failed to load sensor data: {e}")


def render_advice():
    """Render the Advice tab content."""
    st.header("GenAI Advice")
    try:
        advice = get_genai_advice(userId)
    except Exception as e:
        st.error(f"Failed to load GenAI advice: {e}")
        advice = None

    if isinstance(advice, dict):
        display_genai_advice(
            timestamp=advice.get("timestamp"),
            content=advice.get("content"),
            image=advice.get("image"),
        )
    else:
        st.info("No advice available.")


def render_profile():
    """Render the Profile tab content."""
    st.header("Profile")
    try:
        profile = get_user_profile(userId)
    except Exception as e:
        st.error(f"Failed to load profile: {e}")
        profile = {}

    if profile:
        if profile.get("profile_image"):
            st.image(profile.get("profile_image"), width=180)
        st.markdown(f"## {profile.get('full_name', '')}")
        st.write(f"**Username:** @{profile.get('username', '')}")
        st.write(f"**Date of birth:** {profile.get('date_of_birth', 'N/A')}")
        st.write(f"**Friends:** {', '.join(profile.get('friends', []))}")
    else:
        st.info("No profile available.")
def render_days_active():
    """Render the Days Active tab content."""
    st.header("Days Active")

    try:
        workouts = get_user_workouts(userId)
    except Exception as e:
        st.error(f"Failed to load workouts: {e}")
        workouts = []

    # Uses workouts to seed active days + show streaks
    display_days_active_calendar(
        workouts_list=workouts,
        key="days_active_tab",
        week_start_label="Mon",   # or "Sun"
        highlight_mode="today",   # or "focus"
        show_controls=True,
        show_metrics=True,
        show_quick_actions=True,
    )


# ---------------- Application entry ----------------

def main():
    """Wire navigation to the per-page renderers with navigation_module."""
    st.set_page_config(page_title="SDS Demo", layout="wide")
    st.markdown("""
    <style>
    /* Force the Tab text color to be dark/visible */
    button[data-baseweb="tab"] p {
        color: #31333F !important; /* This is Streamlit's default dark text color */
        font-weight: 600;
    }

    /* Optional: Change the color of the active (selected) tab */
    button[aria-selected="true"] p {
        color: #FF4B4B !important; /* A nice red/orange to show it's active */
    }
    </style>
""", unsafe_allow_html=True)

    # Build mapping: nav label -> renderer function
    mapping = {
        "Home": render_home,
        "Routines": render_routines_page,  # <--- ADD THIS LINE
        "Posts": render_posts,
        "Log Workout": render_log_workout,
        "Workouts": render_workouts,
        "Advice": render_advice,
        "Days Active": render_days_active, 
        "Profile": render_profile,
    }

    # Let the navigation module render tabs and call our renderers
    nav.render_navigation(mapping)


if __name__ == "__main__":
    main()