#############################################################################
# goals_page.py
# Displays a user's fitness goals with progress rings and a form to add new
# goals. Uses get_goals() and get_goal_exercises() from data_fetcher.py.
#############################################################################

import streamlit as st
import math

def _inject_styles():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;600;700;800&display=swap');
    .goals-wrap { max-width:740px; margin:0 auto; padding:0 8px; }
    .goals-header { font-family:'DM Sans',sans-serif; font-size:28px; font-weight:800; letter-spacing:-0.5px; margin:0; color:var(--color-text-primary, #111); }
    .goals-sub { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.2em; text-transform:uppercase; color:#aaa; margin-top:4px; }
    .section-title { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.25em; text-transform:uppercase; color:#aaa; margin:18px 0 12px 0; }
    .ring-label { font-family:'DM Mono',monospace; font-size:11px; letter-spacing:0.1em; text-transform:uppercase; color:#aaa; text-align:center; margin-top:8px; }
    .ring-title { font-family:'DM Sans',sans-serif; font-size:13px; font-weight:700; text-align:center; color:var(--color-text-primary, #111); margin-bottom:4px; }
    .todo-card { background:#f5f5f5; border:1.5px solid #e8e8e8; border-radius:14px; padding:14px 16px; margin-top:8px; }
    .todo-title { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.2em; text-transform:uppercase; color:#aaa; margin-bottom:8px; }
    .todo-row { font-family:'DM Mono',monospace; font-size:12px; color:var(--color-text-primary, #111); padding:5px 0; border-bottom:1px solid #ebebeb; display:flex; justify-content:space-between; }
    .todo-row:last-child { border-bottom:none; }
    .todo-done { text-decoration:line-through; color:#bbb; }
    .status-tag { display:inline-block; padding:2px 8px; border-radius:999px; font-family:'DM Mono',monospace; font-size:9px; letter-spacing:0.1em; text-transform:uppercase; margin-left:6px; }
    .tag-active { background:#111; color:#fff; }
    .tag-completed { background:#EAF3DE; color:#27500A; }
    .tag-archived { background:#f2f2f2; color:#aaa; }
    .empty-state { text-align:center; padding:32px 20px; color:#aaa; font-family:'DM Mono',monospace; font-size:12px; }
    </style>
    """, unsafe_allow_html=True)


def _progress_ring_svg(pct, size=120, color="#111"):
    """Returns an SVG donut ring showing the given percentage (0-100)."""
    r             = size * 0.38
    cx = cy       = size / 2
    circumference = 2 * math.pi * r
    dash          = circumference * (pct / 100)
    gap           = circumference - dash
    stroke_w      = size * 0.09
    font_size     = size * 0.18

    return f"""
    <svg width="{size}" height="{size}" viewBox="0 0 {size} {size}">
      <circle cx="{cx}" cy="{cy}" r="{r}"
        fill="none" stroke="#e8e8e8" stroke-width="{stroke_w}"/>
      <circle cx="{cx}" cy="{cy}" r="{r}"
        fill="none" stroke="{color}" stroke-width="{stroke_w}"
        stroke-dasharray="{dash:.2f} {gap:.2f}"
        stroke-linecap="round"
        transform="rotate(-90 {cx} {cy})"/>
      <text x="{cx}" y="{cy}" text-anchor="middle" dominant-baseline="central"
        font-family="DM Mono, monospace" font-size="{font_size:.1f}"
        font-weight="500" fill="{color}">{int(pct)}%</text>
    </svg>
    """


def _calc_progress(exercises):
    """Calculate overall % completion for a goal's exercises."""
    if not exercises:
        return 0
    total = 0
    done  = 0
    for ex in exercises:
        target   = ex.get("TargetReps") or ex.get("TargetSets") or ex.get("TargetDurationMinutes") or 1
        achieved = ex.get("CompletedReps") or ex.get("CompletedSets") or ex.get("CompletedDurationMinutes") or 0
        total   += target
        done    += min(achieved, target)
    return round((done / total) * 100) if total > 0 else 0


def _ring_color(pct):
    if pct >= 80: return "#3B6D11"
    if pct >= 50: return "#BA7517"
    return "#111"


def render_goals_page():
    """Main entry point — called from app.py render_goals()."""
    _inject_styles()

    user_id = st.session_state.get("userId", "user1")

    st.markdown('<div class="goals-wrap">', unsafe_allow_html=True)
    st.markdown('<p class="goals-header">Goals</p>', unsafe_allow_html=True)
    st.markdown('<p class="goals-sub">Track your fitness targets</p>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # ── Fetch goals ──
    try:
        from data_fetcher import get_goals, get_goal_exercises, create_goal, add_goal_exercise
        goals = get_goals(user_id, include_exercises=True)
        has_real_functions = True
    except (ImportError, AttributeError):
        has_real_functions = False
        goals = [
            {
                "GoalID": "goal1", "GoalTitle": "Build arm strength",
                "DurationType": "monthly", "Status": "active",
                "StartDate": "2026-04-01", "EndDate": "2026-04-30",
                "exercises": [
                    {"Name": "Bicep Curls",  "TargetReps": 12, "CompletedReps": 10},
                    {"Name": "Hammer Curls", "TargetReps": 10, "CompletedReps": 10},
                ]
            },
            {
                "GoalID": "goal2", "GoalTitle": "Improve leg day",
                "DurationType": "weekly", "Status": "active",
                "StartDate": "2026-04-14", "EndDate": "2026-04-20",
                "exercises": [
                    {"Name": "Squat", "TargetReps": 10, "CompletedReps": 5},
                ]
            },
            {
                "GoalID": "goal3", "GoalTitle": "April chest goal",
                "DurationType": "monthly", "Status": "completed",
                "StartDate": "2026-04-01", "EndDate": "2026-04-30",
                "exercises": [
                    {"Name": "Bench Press", "TargetReps": 8, "CompletedReps": 8},
                ]
            },
        ]

    active_goals = [g for g in goals if g.get("Status") == "active"]
    other_goals  = [g for g in goals if g.get("Status") != "active"]

    # ── Progress rings ──
    st.markdown('<p class="section-title">Current Goals</p>', unsafe_allow_html=True)

    if not active_goals:
        st.markdown("""
        <div class="empty-state">No active goals — add one below!</div>
        """, unsafe_allow_html=True)
    else:
        chunks = [active_goals[i:i+3] for i in range(0, len(active_goals), 3)]
        for chunk in chunks:
            cols = st.columns(len(chunk))
            for col, goal in zip(cols, chunk):
                exercises = goal.get("exercises", [])
                pct       = _calc_progress(exercises)
                color     = _ring_color(pct)
                with col:
                    st.markdown(
                        f'<div style="display:flex;justify-content:center">'
                        f'{_progress_ring_svg(pct, size=120, color=color)}'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                    st.markdown(
                        f'<p class="ring-title">{goal.get("GoalTitle","")}</p>'
                        f'<p class="ring-label">{goal.get("DurationType","")}</p>',
                        unsafe_allow_html=True
                    )
                    if exercises:
                        rows = ""
                        for ex in exercises:
                            name     = ex.get("Name", ex.get("ExerciseID", ""))
                            target   = ex.get("TargetReps") or ex.get("TargetSets") or ex.get("TargetDurationMinutes")
                            achieved = ex.get("CompletedReps") or ex.get("CompletedSets") or ex.get("CompletedDurationMinutes") or 0
                            unit     = "reps" if ex.get("TargetReps") else ("sets" if ex.get("TargetSets") else "min")
                            done     = target and achieved >= target
                            cls      = "todo-done" if done else ""
                            rows    += f'<div class="todo-row"><span class="{cls}">{name}</span><span class="{cls}">{target} {unit}</span></div>'
                        st.markdown(f"""
                        <div class="todo-card">
                            <div class="todo-title">To Dos</div>
                            {rows}
                        </div>
                        """, unsafe_allow_html=True)

    # ── Past goals ──
    if other_goals:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<p class="section-title">Past Goals</p>', unsafe_allow_html=True)
        for goal in other_goals:
            exercises = goal.get("exercises", [])
            pct       = _calc_progress(exercises)
            status    = goal.get("Status", "archived")
            tag_cls   = "tag-completed" if status == "completed" else "tag-archived"
            st.markdown(f"""
            <div class="todo-card" style="margin-bottom:8px">
                <div style="display:flex;justify-content:space-between;align-items:center">
                    <span style="font-family:'DM Sans',sans-serif;font-size:14px;font-weight:700">
                        {goal.get("GoalTitle","")}
                    </span>
                    <span>
                        <span class="status-tag {tag_cls}">{status}</span>
                        <span style="font-family:'DM Mono',monospace;font-size:12px;color:#aaa;margin-left:8px">{pct}%</span>
                    </span>
                </div>
                <div style="font-family:'DM Mono',monospace;font-size:10px;color:#aaa;margin-top:4px">
                    {goal.get("DurationType","")} · {goal.get("StartDate","")} → {goal.get("EndDate","")}
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    # ── Add Goal form ──
    st.markdown('<p class="section-title">Add Goal</p>', unsafe_allow_html=True)

    with st.form("goals_add_form", clear_on_submit=True):
        goal_title    = st.text_input("Goal title", placeholder="e.g. Build arm strength")
        duration_type = st.selectbox("Duration", ["daily", "weekly", "monthly", "yearly", "custom"])

        col_start, col_end = st.columns(2)
        with col_start:
            start_date = st.date_input("Start date")
        with col_end:
            end_date = st.date_input("End date")

        st.markdown("**Exercises**")
        ex1_name = st.text_input("Exercise name", placeholder="e.g. Bicep Curls")
        col_r, col_s, col_w = st.columns(3)
        with col_r: ex1_reps = st.number_input("Target reps",  min_value=0, value=10, key="g_r1")
        with col_s: ex1_sets = st.number_input("Target sets",  min_value=0, value=3,  key="g_s1")
        with col_w: ex1_wt   = st.number_input("Target weight (lbs)", min_value=0.0, value=0.0, key="g_w1")

        submitted = st.form_submit_button("Submit Goal", use_container_width=True, type="primary")
        if submitted:
            if goal_title.strip():
                if has_real_functions:
                    goal_id = create_goal(
                        user_id=user_id,
                        title=goal_title.strip(),
                        duration_type=duration_type,
                        start_date=str(start_date),
                        end_date=str(end_date),
                    )
                    if goal_id and ex1_name.strip():
                        # Look up exercise ID by name
                        from data_fetcher import _query
                        ex_rows = _query(f"""
                            SELECT ExerciseID FROM `christian-stokes-hu.ISE.Exercise`
                            WHERE LOWER(Name) = LOWER('{ex1_name.strip()}')
                            LIMIT 1
                        """)
                        if ex_rows:
                            add_goal_exercise(
                                goal_id=goal_id,
                                exercise_id=ex_rows[0]["ExerciseID"],
                                target_reps=int(ex1_reps) if ex1_reps else None,
                                target_sets=int(ex1_sets) if ex1_sets else None,
                                target_weight_value=float(ex1_wt) if ex1_wt else None,
                                target_weight_unit="lbs",
                            )
                    st.success(f"Goal '{goal_title}' saved!")
                    st.rerun()
                else:
                    st.success(f"Goal '{goal_title}' added! (DB write pending)")
            else:
                st.error("Please enter a goal title.")

    st.markdown("</div>", unsafe_allow_html=True)