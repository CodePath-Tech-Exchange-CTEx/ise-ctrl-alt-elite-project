import streamlit as st
import time
from datetime import datetime
from data_fetcher import get_workout_plan, save_finished_workout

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

    def format_time(seconds):
        """Converts seconds (int) into MM:SS format."""
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins:02d}:{secs:02d}"

    def get_rest_seconds():
        """Gets rest time from session state, the current exercise, or a default."""
        if st.session_state.get("lw_custom_rest"):
            return st.session_state.lw_custom_rest
        
        exercises = st.session_state.get("lw_exercises", [])
        curr_idx = st.session_state.get("lw_current_index", 0)
        
        if exercises and curr_idx < len(exercises):
            # BigQuery columns are usually capitalized, matching your current_ex dict keys
            return exercises[curr_idx].get("RestSeconds", 60)
        return 60

    def rest_source_label():
        """Returns a label for the UI showing where the rest time came from."""
        if st.session_state.get("lw_custom_rest"):
            return "Custom Rest"
        return "Prescribed Rest"

    def reset_timer():
        """Stops the timer and resets it to the next exercise's rest time."""
        st.session_state.lw_timer_running = False
        st.session_state.lw_timer_remaining = get_rest_seconds()
    # ============================================================
    # 1. ROUTINE SELECTION & LOADING (UPDATED WITH MAPPING)
    # ============================================================
    st.markdown('<p class="section-label">Select Plan</p>', unsafe_allow_html=True)

    # Map Pretty Names (User sees) to Database IDs (BigQuery sees)
    routine_options = {
        "Push Day": "routine_push_01",
        "Leg Day": "routine2",
        "Upper Body": "routine1",
        "Core Blaster": "routine3"
    }

    selected_label = st.selectbox(
        "Choose a routine to load:", 
        options=list(routine_options.keys()), 
        key="lw_routine_select"
    )

    # Convert label to actual ID
    selected_routine_id = routine_options[selected_label]

    if st.button("📥 Load Workout"):
        with st.spinner("Fetching routine..."):
            db_exercises = get_workout_plan(selected_routine_id)
            if db_exercises:
                # 1. Load the new exercises
                st.session_state.lw_exercises = db_exercises
                
                # --- NEW: RESET PROGRESS TRACKERS ---
                st.session_state.lw_current_index = 0   # Move back to first exercise
                st.session_state.lw_current_set = 1     # Move back to first set
                st.session_state.lw_timer_running = False # Kill any active timer
                st.session_state.lw_timer_remaining = 0  # Zero out the clock
                st.session_state.lw_custom_rest = None   # Clear custom rest settings
                # -------------------------------------

                st.session_state.lw_start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                st.success(f"Loaded {len(db_exercises)} exercises!")
                st.rerun()
            else:
                st.error(f"Routine ID '{selected_routine_id}' not found or has no exercises.")

    # ============================================================
    # SESSION STATE INITIALIZATION (UPDATED)
    # ============================================================
    # --- SESSION STATE INITIALIZATION ---
    if "lw_exercises" not in st.session_state:
        st.session_state.lw_exercises = []
    if "lw_current_index" not in st.session_state:
        st.session_state.lw_current_index = 0
    if "lw_current_set" not in st.session_state:
        st.session_state.lw_current_set = 1 
    if "lw_start_time" not in st.session_state:
        st.session_state.lw_start_time = None
    if "lw_timer_running" not in st.session_state:
        st.session_state.lw_timer_running = False
    if "lw_timer_remaining" not in st.session_state:
        st.session_state.lw_timer_remaining = 0

    # ============================================================
    # TABS
    # ============================================================
    tab_log, tab_manage = st.tabs(["🏋️ Log Workout", "📋 Manage Exercises"])

    with tab_log:
        st.markdown('<p class="page-title">Log Workout</p>', unsafe_allow_html=True)

        exercises = st.session_state.lw_exercises
        if not exercises:
            st.info("Please select a routine above and click 'Load Workout' to begin.")
            return 

       # ============================================================
        # 1. DEFINE VARIABLES FIRST (To avoid 'not defined' errors)
        # ============================================================
        curr_idx = st.session_state.lw_current_index # Define this first!
        current_ex = exercises[curr_idx]
        current_set = st.session_state.lw_current_set
        total_sets = int(current_ex.get('Sets', 1))
        next_ex = exercises[curr_idx + 1] if curr_idx + 1 < len(exercises) else None

        # ============================================================
        # 2. CALCULATE OVERALL PROGRESS BAR
        # ============================================================
        # Total sets in the entire workout
        total_workout_sets = sum(int(ex.get('Sets', 1)) for ex in exercises)
        
        # Sets from exercises you've already finished completely
        sets_completed_before_curr = sum(int(exercises[i].get('Sets', 1)) for i in range(curr_idx))
        
        # Logic: If timer is running, the current set is "done" (we are resting)
        if st.session_state.lw_timer_running:
            current_progress_sets = sets_completed_before_curr + current_set
        else:
            current_progress_sets = sets_completed_before_curr + (current_set - 1)

        # Calculate final percentage
        progress_val = min(1.0, current_progress_sets / total_workout_sets)
        
        # Display the Bar
        st.progress(progress_val) 
        st.markdown(f'<p style="font-size:10px; text-align:right; color:#999; margin-top:-10px;">PROGRESS: {int(progress_val*100)}%</p>', unsafe_allow_html=True)

        # --- TIMER LOGIC ---
        rest_period = get_rest_seconds()
        if st.session_state.lw_timer_running:
            elapsed = time.time() - st.session_state.lw_timer_start
            remaining = max(0, rest_period - elapsed)
            if remaining <= 0:
                st.session_state.lw_timer_running = False
                st.session_state.lw_timer_remaining = 0
                st.toast("Rest Over! Get to work! 🏋️")
        else:
            remaining = st.session_state.lw_timer_remaining if st.session_state.lw_timer_remaining > 0 else 0

        # --- UI TIMER ---
        timer_label = "REST" if st.session_state.lw_timer_running else f"SET {current_set}/{total_sets}"
        st.markdown(f"""
        <div class="timer-wrapper">
            <div class="timer-circle">
                <span class="timer-digits">{format_time(remaining) if st.session_state.lw_timer_running else "GO!"}</span>
                <span class="timer-label">{timer_label}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # --- ACTION BUTTONS ---
        col_finish, col_next = st.columns(2)
        with col_finish:
            if st.button("🏁 Finish & Save", use_container_width=True, key="lw_finish"):
                with st.spinner("Saving to BigQuery..."):
                    # user_id should come from your login session, using "user1" as placeholder
                    success = save_finished_workout(
                        user_id="user1",
                        routine_id=selected_routine_id,
                        start_time=st.session_state.lw_start_time,
                        exercises_completed=st.session_state.lw_exercises
                    )

                    if success:
                        st.balloons()
                        st.success("Workout saved!")
                        st.session_state.lw_exercises = []
                        st.session_state.lw_start_time = None
                        st.rerun()
                pass

        with col_next:
            # --- 1. DETERMINE BUTTON STATE ---
            is_resting = st.session_state.lw_timer_running
            has_more_sets = current_set < total_sets
            has_more_exercises = curr_idx + 1 < len(exercises)

            # --- 2. SET DYNAMIC LABEL ---
            if is_resting:
                button_label = "⏭ Skip Rest / Start Set"
                button_type = "secondary"
            elif has_more_sets:
                button_label = f"✅ Complete Set {current_set}"
                button_type = "primary"
            else:
                button_label = "⏭ Next Exercise"
                button_type = "primary"

            # --- 3. DYNAMIC BUTTON CLICK LOGIC ---
            if st.button(button_label, use_container_width=True, type=button_type, key="btn_dynamic_action"):
                
                if is_resting:
                    # ACTION: User clicked "Skip Rest"
                    st.session_state.lw_timer_running = False
                    st.session_state.lw_timer_remaining = 0
                    st.rerun()

                elif has_more_sets:
                    # ACTION: User finished a set, START REST
                    st.session_state.lw_current_set += 1
                    st.session_state.lw_timer_start = time.time()
                    st.session_state.lw_timer_running = True
                    st.rerun()

                elif has_more_exercises:
                    # ACTION: No more sets, GO TO NEXT EXERCISE
                    st.session_state.lw_current_index += 1
                    st.session_state.lw_current_set = 1
                    st.session_state.lw_timer_running = False
                    st.session_state.lw_timer_remaining = 0
                    st.rerun()
                
                else:
                    st.warning("Workout complete! Click Finish & Save.")

        st.markdown("---")

        # --- RESTORED: THE BOTTOM CARDS (CURRENT vs NEXT) ---
        col_curr, col_next_card = st.columns(2)
        with col_curr:
            st.markdown('<p class="section-label">Current</p>', unsafe_allow_html=True)
            st.markdown(f"""
            <div class="ex-card">
                <div class="ex-card-name">{current_ex['Name']}</div>
                <div class="ex-card-meta">
                    Set {current_set} of {total_sets} · {current_ex['Reps']} reps · {current_ex['WeightValue']} {current_ex['WeightUnit']}
                </div>
                <span class="tag">{rest_source_label()}</span>
            </div>
            """, unsafe_allow_html=True)

        with col_next_card:
            st.markdown('<p class="section-label">Next</p>', unsafe_allow_html=True)
            if next_ex:
                st.markdown(f"""
                <div class="ex-card" style="opacity:0.55">
                    <div class="ex-card-name">{next_ex['Name']}</div>
                    <div class="ex-card-meta">
                        {next_ex['Sets']} sets · {next_ex['Reps']} reps · {next_ex['WeightValue']} {next_ex['WeightUnit']}
                    </div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown('<div class="ex-card" style="opacity:0.4"><div class="ex-card-name">Finish Line!</div></div>', unsafe_allow_html=True)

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
                <div class="ex-card-name">{i+1}. {ex['Name']}</div> 
                <div class="ex-card-meta">
                    {ex['Sets']} sets · {ex['Reps']} reps · {ex['WeightValue']} {ex['WeightUnit']} · rest {ex.get('RestSeconds', 60)}s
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

        if st.button("Clear current workout", key="lw_reset_defaults"):
            st.session_state.lw_exercises     = [] # Change this to empty list
            st.session_state.lw_current_index = 0
            st.session_state.lw_custom_rest   = None
            st.session_state.lw_start_time    = None # Also clear the start time
            reset_timer()
            st.rerun()

    # Auto-refresh timer
    if st.session_state.lw_timer_running and remaining > 0:
        time.sleep(1)
        st.rerun()