#############################################################################
# app.py
# Entrypoint for the app — now using navigation_module for top navigation.
#############################################################################

import streamlit as st
from modules import display_my_custom_component, display_post, display_genai_advice, display_activity_summary, display_recent_workouts
from data_fetcher import get_user_posts, get_genai_advice, get_user_profile, get_user_sensor_data, get_user_workouts
from modules import (
    display_my_custom_component,
    display_post,
    display_genai_advice,
    display_activity_summary,
    display_recent_workouts,
    display_days_active_calendar
)

from modules import (
    display_my_custom_component,
    display_post,
    display_genai_advice,
    display_activity_summary,
    display_recent_workouts,
)
from data_fetcher import (
    get_user_posts,
    get_genai_advice,
    get_user_profile,
    get_user_sensor_data,
    get_user_workouts,
)

import navigation_module as nav  # the new module we just added

userId = "user1"


# ---------------- Page renderers ----------------
# each function below is a self-contained renderer for one nav tab

    # Initialize page state
    if "current_page" not in st.session_state:
        st.session_state.current_page = "home"

    # ---------------- HOME PAGE ----------------
    if st.session_state.current_page == "home":
        value = st.text_input('Enter your name')
        display_my_custom_component(value)

        st.divider()

        if st.button("View Days Active 📅"):
            st.session_state.current_page = "days_active"
            st.rerun()

    # ---------------- DAYS ACTIVE PAGE ----------------
    elif st.session_state.current_page == "days_active":
        st.subheader("Days Active")

        workouts = get_user_workouts(userId)

        display_days_active_calendar(
            workouts_list=workouts,
            key="home_days_active"
        )

        st.divider()

        if st.button("⬅ Back to Home"):
            st.session_state.current_page = "home"
            st.rerun()
# This is the starting point for your app. You do not need to change these lines
if __name__ == '__main__':
    display_app_page()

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


# ---------------- Application entry ----------------

def main():
    """Wire navigation to the per-page renderers with navigation_module."""
    st.set_page_config(page_title="SDS Demo", layout="wide")

    # Build mapping: nav label -> renderer function
    mapping = {
        "Home": render_home,
        "Posts": render_posts,
        "Workouts": render_workouts,
        "Advice": render_advice,
        "Profile": render_profile,
    }

    # Let the navigation module render tabs and call our renderers
    nav.render_navigation(mapping)


if __name__ == "__main__":
    main()
