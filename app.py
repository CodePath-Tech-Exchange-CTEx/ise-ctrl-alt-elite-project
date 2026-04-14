#############################################################################
# app.py
# Entrypoint for the app — now using navigation_module for top navigation.
#############################################################################

import streamlit as st
st.set_page_config(page_title="SDS Workout Tracker", layout="wide")

from recs import get_genai_advice
import routines_logic as logic
from routines_ui import render_routines_page
from modules import (
    display_my_custom_component,
    display_post,
    display_genai_advice,
    display_activity_summary,
    display_recent_workouts,
    display_days_active_calendar,
)
from data_fetcher import (
    get_user_posts,
    get_user_profile,
    get_user_sensor_data,
    get_user_workouts,
    get_user_milestones,
    get_user_routines_all
)
from routines_logic import RoutinesState

if "routines_state" not in st.session_state:
    st.session_state.routines_state = RoutinesState()

import navigation_module as nav

# Allow any user to enter their User ID in the sidebar
if "userId" not in st.session_state:
    st.session_state.userId = "user1"
st.session_state.userId = st.sidebar.text_input("Enter your User ID:", value=st.session_state.userId)
userId = st.session_state.userId


# ---------------- Page renderers ----------------

def render_home():
    """Render the Home/Dashboard tab — with new Streak Badge module."""
    import datetime as dt

    today = dt.date.today()
    week_start = today - dt.timedelta(days=today.weekday())

    # --- 1. MOCK DATA (Your teammates will replace this with real DB calls) ---
    # In the future, you'll use: streak_data = get_user_streak(userId)
    streak_count = 12 
    has_streak = streak_count > 0
    badge_name = "Habit Former" if streak_count >= 7 else "The Spark"

    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;600;700;800&display=swap');
    
    /* Existing Styles */
    .dash-wrap { max-width: 680px; margin: 0 auto; padding: 0 8px; }
    .dash-header { font-family:'DM Sans',sans-serif; font-size:32px; font-weight:800; letter-spacing:-1px; margin:0; color:#111; }
    .dash-week { font-family:'DM Mono',monospace; font-size:11px; letter-spacing:0.2em; color:#aaa; text-transform:uppercase; margin-top:4px; }
    .section-title { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.25em; text-transform:uppercase; color:#aaa; margin:20px 0 10px 0; }
    
    /* Day Pills */
    .day-pill-row { display:flex; gap:10px; justify-content:center; margin:0 0 8px 0; }
    .day-pill { display:flex; flex-direction:column; align-items:center; justify-content:center; flex:1; max-width:72px; height:68px; border-radius:14px; background:#f5f5f5; border:1.5px solid #e8e8e8; gap:2px; }
    .day-pill.active { background:#111; border-color:#111; }
    .day-pill.today:not(.active) { border:2px solid #111; }
    .day-name { font-family:'DM Mono',monospace; font-size:10px; color:#bbb; text-transform:uppercase; }
    .day-pill.active .day-name { color:#ffffff99; }
    .day-date { font-family:'DM Mono',monospace; font-size:9px; color:#ccc; }
    .day-pill.active .day-date { color:#ffffff66; }
    .day-check { font-size:18px; line-height:1; color:#111; }
    .day-pill.active .day-check { color:#fff; }
    .day-dot { width:6px; height:6px; border-radius:50%; background:#ddd; }

    /* --- NEW STREAK BADGE STYLES --- */
    .streak-container {
        display: flex;
        align-items: center;
        background: #fff;
        border: 1.5px solid #ebebeb;
        border-radius: 20px;
        padding: 12px 20px;
        margin-top: 15px;
    }
    .streak-left { display: flex; align-items: center; gap: 15px; }
    .streak-flame {
        font-size: 28px;
        background: #fff0e6;
        width: 50px;
        height: 50px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 12px;
        border: 1px solid #ffd8bf;
    }
    .streak-info-title {
        font-family: 'DM Sans', sans-serif;
        font-weight: 700;
        font-size: 16px;
        margin: 0;
        color: #111;
    }
    .streak-info-sub {
        font-family: 'DM Mono', monospace;
        font-size: 10px;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: #fa541c;
        margin: 0;
    }
    
    /* Workout Card & Others */
    .workout-card { background:#f5f5f5; border-radius:16px; padding:22px 24px; border:1.5px solid #e8e8e8; }
    .workout-card-name { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.2em; text-transform:uppercase; color:#aaa; margin-bottom:6px; }
    .workout-card-title { font-family:'DM Sans',sans-serif; font-size:22px; font-weight:700; margin-bottom:14px; color:#111; }
    .exercise-row { font-family:'DM Mono',monospace; font-size:13px; color:#555; padding:8px 0; border-bottom:1px solid #ebebeb; display:flex; justify-content:space-between; }
    .side-card { background:#f5f5f5; border-radius:16px; padding:20px 22px; border:1.5px solid #e8e8e8; }
    .side-card-label { font-family:'DM Mono',monospace; font-size:9px; letter-spacing:0.2em; text-transform:uppercase; color:#aaa; margin-bottom:8px; }
    .side-card-value { font-family:'DM Sans',sans-serif; font-size:20px; font-weight:700; color:#111; }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<div class="dash-wrap">', unsafe_allow_html=True)

    # ── Header ──
    st.markdown(f"""
    <p class="dash-header">WORKOUTS</p>
    <p class="dash-week">Week of {week_start.strftime("%B %d, %Y")}</p>
    """, unsafe_allow_html=True)

    # ── 7-Day Glance ──
    st.markdown('<p class="section-title">Days Active</p>', unsafe_allow_html=True)

    # (Keep your existing active_dates logic here...)
    try:
        workouts = get_user_workouts(userId)
    except Exception:
        workouts = []
    active_dates = set()
    for w in workouts:
        if isinstance(w, dict):
            for k in ("date", "start_timestamp", "timestamp"):
                val = w.get(k)
                if val:
                    try:
                        if isinstance(val, str): active_dates.add(dt.date.fromisoformat(val[:10]))
                        elif isinstance(val, dt.datetime): active_dates.add(val.date())
                        elif isinstance(val, dt.date): active_dates.add(val)
                    except Exception: pass
                    break
    
    # Render Pills
    days = [today - dt.timedelta(days=i) for i in range(6, -1, -1)]
    pills = ""
    for d in days:
        is_active = d in active_dates
        is_today  = d == today
        cls = "day-pill" + (" active" if is_active else "") + (" today" if is_today else "")
        day_letter = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][d.weekday()]
        inner = f'<span class="day-check">✓</span>' if is_active else f'<span class="day-dot"></span>'
        pills += f'<div class="{cls}">{inner}<span class="day-name">{day_letter}</span><span class="day-date">{d.strftime("%-m/%-d")}</span></div>'

    st.markdown(f'<div class="day-pill-row">{pills}</div>', unsafe_allow_html=True)

    # ── NEW STREAK BADGE MODULE ──
    if has_streak:
        st.markdown(f"""
        <div class="streak-container" style="justify-content: center;">
            <div class="streak-left">
                <div class="streak-flame">🔥</div>
                <div>
                    <p class="streak-info-sub">{badge_name}</p>
                    <p class="streak-info-title">{streak_count} Day Streak!</p>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>---<br>", unsafe_allow_html=True)

    # ── Layout: today left, PRs+tomorrow right ──
    routine_names = {"routine1": "Back & Biceps", "routine2": "Leg Day", "routine3": "Chest Day"}
    day_map       = {0: "routine1", 2: "routine2", 4: "routine3"}

    col_l, col_r = st.columns([1.4, 1])

    with col_l:
        st.markdown("<p class='section-title'>Today's Workout</p>", unsafe_allow_html=True)
        routine_id = day_map.get(today.weekday())
        if routine_id:
            try:
                from data_fetcher import get_workout_plan
                exercises = get_workout_plan(routine_id)
            except Exception:
                exercises = []
            rname = routine_names.get(routine_id, "Workout")
            ex_rows = "".join([
                f"""<div class="exercise-row">
                    <span>{ex.get("Name", ex.get("name",""))}</span>
                    <span class="exercise-meta">{ex.get("Sets", ex.get("sets",""))}×{ex.get("Reps", ex.get("reps",""))} reps</span>
                </div>"""
                for ex in exercises
            ]) if exercises else '<div class="exercise-row" style="color:#bbb">No exercises found</div>'
            st.markdown(f"""
            <div class="workout-card">
                <div class="workout-card-name">Today</div>
                <div class="workout-card-title">{rname}</div>
                {ex_rows}
            </div>""", unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="workout-card">
                <div class="workout-card-name">Today</div>
                <div class="workout-card-title">Rest Day 🛋️</div>
                <div class="exercise-row" style="color:#bbb">Recover and recharge.</div>
            </div>""", unsafe_allow_html=True)

    with col_r:
        # PRs
        st.markdown('<p class="section-title">PRs</p>', unsafe_allow_html=True)
        st.markdown("""
        <div class="side-card" style="margin-bottom:14px">
            <div class="side-card-label">Personal Records</div>
            <div class="side-card-sub">Log workouts to<br>start tracking PRs</div>
        </div>""", unsafe_allow_html=True)

        # Tomorrow
        st.markdown('<p class="section-title">Tomorrow</p>', unsafe_allow_html=True)
        tomorrow   = today + dt.timedelta(days=1)
        tmr_routine = day_map.get(tomorrow.weekday())
        tmr_name   = routine_names.get(tmr_routine, "Rest Day 🛋️") if tmr_routine else "Rest Day 🛋️"
        st.markdown(f"""
        <div class="side-card">
            <div class="side-card-label">Up Next</div>
            <div class="side-card-value">{tmr_name}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)


def render_log_workout():
    """Render the Log Workout tab."""
    from log_workout import render_log_workout_page
    render_log_workout_page()


def render_routines():
    """Render the Routines tab."""
    render_routines_page()


def render_recommendations():
    st.header("Personalized Recommendations")
    
    # Assuming userId is defined globally or passed in
    if st.button("Generate New Routine"):
        with st.spinner("Consulting the AI trainer..."):
            advice = get_genai_advice(userId)
            
            if advice:
                st.subheader(f"Generated on {advice['timestamp']}")
                st.markdown(advice['content'])
            else:
                st.error("Could not generate advice.")


def render_milestones():
    """Render the Milestones tab."""
    from milestones_page import render_milestones_page
    render_milestones_page()


# ---------------- Application entry ----------------

def main():
    """Wire navigation to the per-page renderers with navigation_module."""
    

    mapping = {
        "Home":            render_home,
        "Log Workout":     render_log_workout,
        "Routines":        render_routines,
        "Recommendations": render_recommendations,
        "Milestones":      render_milestones,
    }

    nav.render_navigation(mapping)


if __name__ == "__main__":
    main()