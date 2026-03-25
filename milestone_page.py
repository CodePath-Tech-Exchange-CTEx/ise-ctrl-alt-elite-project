#############################################################################
# milestones_page.py
# Displays a user's personal records (PRs) and milestones.
#############################################################################

import streamlit as st
from data_fetcher import get_user_milestones, get_user_workouts

def _inject_styles():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;600;700;800&display=swap');
    .ms-wrap { max-width:680px; margin:0 auto; padding:0 8px; }
    .ms-header { font-family:'DM Sans',sans-serif; font-size:28px; font-weight:800; letter-spacing:-0.5px; margin:0; color:#111; }
    .ms-sub { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.2em; text-transform:uppercase; color:#aaa; margin-top:4px; }
    .section-title { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.25em; text-transform:uppercase; color:#aaa; margin:18px 0 10px 0; }
    .pr-card { background:#f5f5f5; border:1.5px solid #e8e8e8; border-radius:14px; padding:16px 20px; margin-bottom:10px; display:flex; justify-content:space-between; align-items:center; }
    .pr-exercise { font-family:'DM Sans',sans-serif; font-size:16px; font-weight:700; color:#111; margin-bottom:2px; }
    .pr-date { font-family:'DM Mono',monospace; font-size:10px; color:#aaa; }
    .pr-weight { font-family:'DM Mono',monospace; font-size:22px; font-weight:500; color:#111; text-align:right; }
    .pr-unit { font-family:'DM Mono',monospace; font-size:11px; color:#aaa; text-align:right; }
    .stat-card { background:#f5f5f5; border:1.5px solid #e8e8e8; border-radius:14px; padding:18px 20px; text-align:center; }
    .stat-value { font-family:'DM Sans',sans-serif; font-size:32px; font-weight:800; color:#111; line-height:1; }
    .stat-label { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.2em; text-transform:uppercase; color:#aaa; margin-top:6px; }
    .empty-state { text-align:center; padding:40px 20px; color:#aaa; font-family:'DM Mono',monospace; font-size:12px; }
    .workout-row { background:#f5f5f5; border:1.5px solid #e8e8e8; border-radius:14px; padding:14px 20px; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center; }
    .workout-name { font-family:'DM Sans',sans-serif; font-size:15px; font-weight:700; color:#111; }
    .workout-date { font-family:'DM Mono',monospace; font-size:10px; color:#aaa; }
    </style>
    """, unsafe_allow_html=True)


def render_milestones_page():
    """Displays the user's personal records and workout milestones."""
    _inject_styles()

    # Get userId from session state (set in app.py sidebar)
    user_id = st.session_state.get("userId", "user1")

    st.markdown('<div class="ms-wrap">', unsafe_allow_html=True)
    st.markdown('<p class="ms-header">Milestones</p>', unsafe_allow_html=True)
    st.markdown('<p class="ms-sub">Your personal records and achievements</p>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # ── Fetch data ──
    try:
        workouts = get_user_workouts(user_id)
    except Exception:
        workouts = []

    try:
        milestones = get_user_milestones(user_id)
    except Exception:
        milestones = []

    # ── Stats row ──
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-value">{len(workouts)}</div>
            <div class="stat-label">Workouts Logged</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-value">{len(milestones)}</div>
            <div class="stat-label">Personal Records</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        total = sum(m.get("pr_weight_value") or 0 for m in milestones)
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-value">{int(total)}</div>
            <div class="stat-label">Total PR Weight</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("---")

    # ── PRs list ──
    st.markdown('<p class="section-title">Personal Records</p>', unsafe_allow_html=True)

    if not milestones:
        st.markdown("""
        <div class="empty-state">
            🏆<br><br>
            No PRs yet — log some workouts to start tracking your records!
        </div>
        """, unsafe_allow_html=True)
    else:
        for m in milestones:
            weight = m.get("pr_weight_value")
            unit   = m.get("pr_weight_unit", "lbs")
            weight_display = f"{weight}" if weight else "BW"
            st.markdown(f"""
            <div class="pr-card">
                <div>
                    <div class="pr-exercise">{m.get('exercise_name', 'Unknown')}</div>
                    <div class="pr-date">{m.get('date_achieved', '')}</div>
                </div>
                <div>
                    <div class="pr-weight">{weight_display}</div>
                    <div class="pr-unit">{unit}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("---")

    # ── Recent workouts ──
    st.markdown('<p class="section-title">Recent Workouts</p>', unsafe_allow_html=True)

    if not workouts:
        st.markdown("""
        <div class="empty-state">
            No workouts logged yet.
        </div>
        """, unsafe_allow_html=True)
    else:
        for w in workouts[:5]:
            start    = w.get("start_timestamp", "")[:10]
            routine  = w.get("routine_id", "Freestyle")
            st.markdown(f"""
            <div class="workout-row">
                <div class="workout-name">{routine}</div>
                <div class="workout-date">{start}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)