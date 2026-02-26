#############################################################################
# app.py
#
# This file contains the entrypoint for the app.
#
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

userId = 'user1'


def display_app_page():
    """Displays the home page of the app."""
    st.title('Welcome to SDS!')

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
