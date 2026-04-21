import streamlit as st
from data_fetcher import get_user_milestones, get_user_workouts, get_user_streak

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
    
    /* Streak Badge Styles */
    .badge-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(100px, 1fr)); gap: 12px; margin-top: 10px; }
    .badge-item { 
        background: #f5f5f5; border: 1.5px solid #e8e8e8; border-radius: 12px; 
        padding: 15px 10px; text-align: center; opacity: 0.3; filter: grayscale(1); 
    }
    .badge-item.earned { 
        background: #f6ffed; border-color: #b7eb8f; opacity: 1; filter: grayscale(0); 
    }
    .badge-icon { font-size: 24px; margin-bottom: 4px; }
    .badge-label { font-family: 'DM Mono', monospace; font-size: 9px; text-transform: uppercase; color: #555; }
    .badge-item.earned .badge-label { color: #52c41a; font-weight: 600; }
    </style>
    """, unsafe_allow_html=True)


def render_milestones_page():
    _inject_styles()
    user_id = st.session_state.get("userId", "user1")

    # ── Header ──
    st.markdown(f"""
    <div class="ms-wrap">
        <p class="ms-header">Milestones</p>
        <p class="ms-sub">Your personal records and achievements</p>
        <br>
    </div>
    """, unsafe_allow_html=True)

    # ── Fetch data ──
    try: workouts = get_user_workouts(user_id)
    except: workouts = []
    try: milestones = get_user_milestones(user_id)
    except: milestones = []

    # ── Stats row ──
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f'<div class="stat-card"><div class="stat-value">{len(workouts)}</div><div class="stat-label">Workouts</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="stat-card"><div class="stat-value">{len(milestones)}</div><div class="stat-label">Records</div></div>', unsafe_allow_html=True)
    with col3:
        total = sum(m.get("pr_weight_value") or 0 for m in milestones)
        st.markdown(f'<div class="stat-card"><div class="stat-value">{int(total)}</div><div class="stat-label">Total Lifts</div></div>', unsafe_allow_html=True)

    st.markdown("<br>---", unsafe_allow_html=True)

    # ── Streak Achievements ──
    st.markdown('<div class="ms-wrap"><p class="section-title">Streak Achievements</p></div>', unsafe_allow_html=True)

    # Logic for badges
    streak_data = get_user_streak(user_id)
    user_streak = streak_data["streak_count"] # Now dynamically pulled from DB!
    
    streak_milestones = [
        {"days": 7, "label": "7 Days", "icon": "🌱"},
        {"days": 14, "label": "14 Days", "icon": "🔥"},
        {"days": 30, "label": "1 Month", "icon": "🏆"},
        {"days": 90, "label": "3 Months", "icon": "👑"},
        {"days": 365, "label": "1 Year", "icon": "💎"},
    ]

    badge_html = '<div class="ms-wrap"><div class="badge-grid">'
    for sm in streak_milestones:
        earned_class = "earned" if user_streak >= sm["days"] else ""
        badge_html += f"""
        <div class="badge-item {earned_class}">
            <div class="badge-icon">{sm['icon']}</div>
            <div class="badge-label">{sm['label']}</div>
        </div>"""
    badge_html += '</div></div>'
    
    st.markdown(badge_html, unsafe_allow_html=True)

    st.markdown("<br>---", unsafe_allow_html=True)

    # ── PRs list ──
    st.markdown('<div class="ms-wrap"><p class="section-title">Personal Records</p>', unsafe_allow_html=True)

    if not milestones:
        st.markdown('<div class="empty-state">🏆<br><br>No PRs yet!</div>', unsafe_allow_html=True)
    else:
        for m in milestones:
            weight = m.get("pr_weight_value")
            unit = m.get("pr_weight_unit", "lbs")
            st.markdown(f"""
            <div class="pr-card">
                <div>
                    <div class="pr-exercise">{m.get('exercise_name', 'Unknown')}</div>
                    <div class="pr-date">{m.get('date_achieved', '')}</div>
                </div>
                <div>
                    <div class="pr-weight">{weight if weight else "BW"}</div>
                    <div class="pr-unit">{unit}</div>
                </div>
            </div>""", unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)