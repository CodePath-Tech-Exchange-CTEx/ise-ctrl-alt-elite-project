import streamlit as st
import time

def render_log_workout():
    # ============================================================
    # THEME / STYLING
    # Edit the CSS variables here to restyle the entire page
    # ============================================================
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;600;700&display=swap');

    :root {
        --page-bg:           #ffffff;
        --text-primary:      #111111;
        --text-muted:        #999999;
        --card-bg:           #f2f2f2;
        --card-border:       #e0e0e0;
        --btn-bg:            #111111;
        --btn-text:          #ffffff;
        --tag-bg:            #111111;
        --tag-text:          #ffffff;
        --font-mono:         'DM Mono', monospace;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
        background-color: var(--page-bg);
        color: var(--text-primary);
    }

    h1, h2, h3 { font-family: 'DM Sans', sans-serif; font-weight: 700; }

    .page-title {
        font-family: 'DM Mono', monospace;
        font-size: 12px;
        letter-spacing: 0.28em;
        text-transform: uppercase;
        color: #999;
        margin-bottom: 8px;
    }

    .timer-wrapper {
        display: flex;
        flex-direction: column;
        align-items: center;
        margin: 16px 0;
    }

    .timer-circle {
        width: 200px;
        height: 200px;
        border-radius: 50%;
        background: #f2f2f2;
        border: 6px solid #111;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }

    .timer-digits {
        font-family: 'DM Mono', monospace;
        font-size: 42px;
        font-weight: 500;
        line-height: 1;
        color: #111;
    }

    .timer-label {
        font-family: 'DM Mono', monospace;
        font-size: 11px;
        letter-spacing: 0.3em;
        text-transform: uppercase;
        color: #999;
        margin-top: 6px;
    }

    .ex-card {
        background: #f2f2f2;
        border: 1.5px solid #e0e0e0;
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 8px;
    }

    .ex-card-name {
        font-size: 15px;
        font-weight: 700;
        margin-bottom: 4px;
    }

    .ex-card-meta {
        font-family: 'DM Mono', monospace;
        font-size: 11px;
        color: #555;
    }

    .tag {
        display: inline-block;
        margin-top: 6px;
        padding: 2px 10px;
        border-radius: 999px;
        background: #111;
        color: #fff;
        font-family: 'DM Mono', monospace;
        font-size: 9px;
        letter-spacing: 0.1em;
        text-transform: uppercase;
    }

    .section-label {
        font-family: 'DM Mono', monospace;
        font-size: 10px;
        letter-spacing: 0.25em;
        text-transform: uppercase;
        color: #999;
        margin-bottom: 6px;
    }

    .block-container { padding-top: 2rem; }
    </style>
    """, unsafe_allow_html=True)

    # ============================================================
    # DEFAULT WORKOUT DATA
    # ============================================================
    DEFAULT_EXERCISES = [
        {"name": "Bicep Curls",  "sets": 3, "reps": 12, "weight": "30 lbs", "rest_seconds": 60},
        {"name": "Hammer Curls", "sets": 3, "reps": 10, "weight": "25 lbs", "rest_seconds": 90},
    ]

    # ============================================================
    # SESSION STATE — all keys prefixed with lw_ to avoid
    # conflicts with teammates' code
    # ============================================================
    if "lw_exercises" not in st.session_state:
        st.session_state.lw_exercises = DEFAULT_EXERCISES.copy()

    if "lw_current_index" not in st.session_state:
        st.session_state.lw_current_index = 0

    if "lw_custom_rest" not in st.session_state:
        st.session_state.lw_custom_rest = None

    if "lw_timer_start" not in st.session_state:
        st.session_state.lw_timer_start = time.time()

    if "lw_timer_duration" not in st.session_state:
        st.session_state.lw_timer_duration = DEFAULT_EXERCISES[0].get("rest_seconds", 60)

    if "lw_timer_running" not in st.session_state:
        st.session_state.lw_timer_running = False

    if "lw_timer_remaining" not in st.session_state:
        st.session_state.lw_timer_remaining = None

    # ============================================================
    # HELPERS
    # ============================================================
    def get_rest_seconds():
        """Return rest duration: custom > workout-defined > default."""
        if st.session_state.lw_custom_rest is not None:
            return st.session_state.lw_custom_rest
        ex = st.session_state.lw_exercises[st.session_state.lw_current_index]
        return ex.get("rest_seconds", 60)

    def reset_timer():
        st.session_state.lw_timer_start     = time.time()
        st.session_state.lw_timer_duration  = get_rest_seconds()
        st.session_state.lw_timer_running   = False
        st.session_state.lw_timer_remaining = None

    def format_time(seconds):
        seconds = max(0, int(seconds))
        return f"{seconds // 60}:{str(seconds % 60).zfill(2)}"

    def rest_source_label():
        if st.session_state.lw_custom_rest is not None:
            return "custom rest"
        ex = st.session_state.lw_exercises[st.session_state.lw_current_index]
        return "workout rest" if "rest_seconds" in ex else "default rest"

    # ============================================================
    # TABS
    # ============================================================
    tab_log, tab_manage = st.tabs(["🏋️ Log Workout", "📋 Manage Exercises"])

    # ============================================================
    # TAB 1 — LOG WORKOUT
    # ============================================================
    with tab_log:
        st.markdown('<p class="page-title">Log Workout</p>', unsafe_allow_html=True)

        exercises  = st.session_state.lw_exercises
        curr_idx   = st.session_state.lw_current_index
        current_ex = exercises[curr_idx] if exercises else None
        next_ex    = exercises[curr_idx + 1] if curr_idx + 1 < len(exercises) else None

        # Timer
        if st.session_state.lw_timer_running:
            elapsed   = time.time() - st.session_state.lw_timer_start
            remaining = max(0, st.session_state.lw_timer_duration - elapsed)
        elif st.session_state.lw_timer_remaining is not None:
            remaining = st.session_state.lw_timer_remaining
        else:
            remaining = st.session_state.lw_timer_duration

        timer_label = "REST" if remaining > 0 else "GO!"

        st.markdown(f"""
        <div class="timer-wrapper">
        <div class="timer-circle">
            <span class="timer-digits">{format_time(remaining)}</span>
            <span class="timer-label">{timer_label}</span>
        </div>
        </div>
        """, unsafe_allow_html=True)

        # Start / Pause button
        if not st.session_state.lw_timer_running:
            if st.button("▶ Start Rest Timer", use_container_width=True, key="lw_start_timer"):
                # resume from where it was paused
                st.session_state.lw_timer_start    = time.time() - (st.session_state.lw_timer_duration - remaining)
                st.session_state.lw_timer_running  = True
                st.session_state.lw_timer_remaining = None
                st.rerun()
        else:
            if st.button("⏸ Pause", use_container_width=True, key="lw_pause_timer"):
                st.session_state.lw_timer_remaining = remaining
                st.session_state.lw_timer_running   = False
                st.rerun()

        # Custom timer
        with st.expander("⏱ Set custom rest timer"):
            col_m, col_s = st.columns(2)
            with col_m:
                c_min = st.number_input("Minutes", min_value=0, max_value=10, value=1, key="lw_c_min")
            with col_s:
                c_sec = st.number_input("Seconds", min_value=0, max_value=59, value=0, key="lw_c_sec")

            st.caption("Presets:")
            p_cols = st.columns(5)
            presets = [("30s", 30), ("1 min", 60), ("90s", 90), ("2 min", 120), ("3 min", 180)]
            for i, (label, val) in enumerate(presets):
                if p_cols[i].button(label, key=f"lw_preset_{val}"):
                    st.session_state.lw_custom_rest = val
                    reset_timer()
                    st.rerun()

            if st.button("Apply custom timer", use_container_width=True, key="lw_apply_timer"):
                total = c_min * 60 + c_sec
                if total > 0:
                    st.session_state.lw_custom_rest = total
                    reset_timer()
                    st.rerun()

            if st.session_state.lw_custom_rest is not None:
                if st.button("Reset to workout default", use_container_width=True, key="lw_reset_timer"):
                    st.session_state.lw_custom_rest = None
                    reset_timer()
                    st.rerun()

        st.markdown("---")

        # Stop / Next Set
        col_stop, col_next = st.columns(2)
        with col_stop:
            if st.button("⏹ Stop", use_container_width=True, key="lw_stop"):
                st.session_state.lw_current_index = 0
                reset_timer()
                st.success("Workout stopped. Great work!")

        with col_next:
            if st.button("▶ Next Set", use_container_width=True, type="primary", key="lw_next"):
                if curr_idx + 1 < len(exercises):
                    st.session_state.lw_current_index += 1
                st.session_state.lw_custom_rest = None
                reset_timer()
                st.rerun()

        st.markdown("---")

        # Exercise cards
        col_curr, col_next_card = st.columns(2)

        with col_curr:
            st.markdown('<p class="section-label">Current</p>', unsafe_allow_html=True)
            if current_ex:
                st.markdown(f"""
                <div class="ex-card">
                <div class="ex-card-name">{current_ex['name']}</div>
                <div class="ex-card-meta">
                    {current_ex['sets']} sets · {current_ex['reps']} reps · {current_ex['weight']}
                </div>
                <span class="tag">{rest_source_label()}</span>
                </div>
                """, unsafe_allow_html=True)

        with col_next_card:
            st.markdown('<p class="section-label">Next</p>', unsafe_allow_html=True)
            if next_ex:
                st.markdown(f"""
                <div class="ex-card" style="opacity:0.55">
                <div class="ex-card-name">{next_ex['name']}</div>
                <div class="ex-card-meta">
                    {next_ex['sets']} sets · {next_ex['reps']} reps · {next_ex['weight']}
                </div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class="ex-card" style="opacity:0.4">
                <div class="ex-card-name">Done!</div>
                <div class="ex-card-meta">Last exercise</div>
                </div>
                """, unsafe_allow_html=True)

    # ============================================================
    # TAB 2 — MANAGE EXERCISES
    # ============================================================
    with tab_manage:
        st.markdown('<p class="page-title">Manage Exercises</p>', unsafe_allow_html=True)
        st.caption("Add new exercises, reorder, or remove them from your workout.")

        exercises = st.session_state.lw_exercises

        st.subheader("Your Workout")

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

                if col_up.button("↑", key=f"lw_up_{i}", disabled=(i == 0)):
                    exercises[i], exercises[i-1] = exercises[i-1], exercises[i]
                    st.session_state.lw_current_index = 0
                    reset_timer()
                    st.rerun()

                if col_down.button("↓", key=f"lw_down_{i}", disabled=(i == len(exercises) - 1)):
                    exercises[i], exercises[i+1] = exercises[i+1], exercises[i]
                    st.session_state.lw_current_index = 0
                    reset_timer()
                    st.rerun()

                if col_del.button("✕", key=f"lw_del_{i}"):
                    exercises.pop(i)
                    st.session_state.lw_current_index = 0
                    reset_timer()
                    st.rerun()

        st.markdown("---")

        st.subheader("Log a New Exercise")

        with st.form("lw_add_exercise_form", clear_on_submit=True):
            new_name = st.text_input("Exercise name", placeholder="e.g. Shoulder Press")
            col1, col2, col3 = st.columns(3)
            with col1:
                new_sets = st.number_input("Sets", min_value=1, max_value=20, value=3)
            with col2:
                new_reps = st.number_input("Reps", min_value=1, max_value=100, value=10)
            with col3:
                new_weight = st.text_input("Weight", placeholder="e.g. 25 lbs")
            new_rest = st.slider("Rest period (seconds)", min_value=15, max_value=300, value=60, step=5)

            submitted = st.form_submit_button("Add Exercise", use_container_width=True, type="primary")
            if submitted:
                if new_name.strip():
                    st.session_state.lw_exercises.append({
                        "name":         new_name.strip(),
                        "sets":         int(new_sets),
                        "reps":         int(new_reps),
                        "weight":       new_weight.strip() or "BW",
                        "rest_seconds": int(new_rest),
                    })
                    st.success(f"Added '{new_name}' to your workout!")
                    st.rerun()
                else:
                    st.error("Please enter an exercise name.")

        st.markdown("---")

        if st.button("Reset to default workout", key="lw_reset_defaults"):
            st.session_state.lw_exercises     = DEFAULT_EXERCISES.copy()
            st.session_state.lw_current_index = 0
            st.session_state.lw_custom_rest   = None
            reset_timer()
            st.rerun()

    # Auto-refresh timer AFTER full page renders
    if st.session_state.lw_timer_running and remaining > 0:
        time.sleep(1)
        st.rerun()