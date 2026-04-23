import streamlit as st
import time
import datetime
from data_fetcher import get_workout_plan, save_finished_workout, get_user_routines_all, update_goal_progress, get_goals

# ============================================================
# THEME & STYLES
# ============================================================
def _inject_styles():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;600;700;800&display=swap');
    .lw-wrap { max-width:680px; margin:0 auto; padding:0 8px; }
    .lw-header { font-family:'DM Sans',sans-serif; font-size:28px; font-weight:800; letter-spacing:-0.5px; margin:0; color:#111; }
    .lw-sub { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.2em; text-transform:uppercase; color:#aaa; margin-top:4px; }
    .section-title { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.25em; text-transform:uppercase; color:#aaa; margin:18px 0 8px 0; }
    .ex-card { background:#f5f5f5; border:1.5px solid #e8e8e8; border-radius:14px; padding:16px 18px; margin-bottom:10px; }
    .ex-card.active-ex { border-color:#111; background:#fff; box-shadow:0 2px 12px rgba(0,0,0,0.06); }
    .ex-card-name { font-family:'DM Sans',sans-serif; font-size:17px; font-weight:700; color:#111; margin-bottom:2px; }
    .ex-card-meta { font-family:'DM Mono',monospace; font-size:11px; color:#aaa; letter-spacing:0.08em; margin-top:4px; }
    .timer-wrap { display:flex; flex-direction:column; align-items:center; margin:12px 0; }
    .timer-circle { width:160px; height:160px; border-radius:50%; background:#f5f5f5; border:5px solid #111; display:flex; flex-direction:column; align-items:center; justify-content:center; }
    .timer-digits { font-family:'DM Mono',monospace; font-size:36px; font-weight:500; color:#111; line-height:1; }
    .timer-label { font-family:'DM Mono',monospace; font-size:10px; letter-spacing:0.3em; text-transform:uppercase; color:#aaa; margin-top:4px; }
    .save-card { background:#f5f5f5; border:1.5px solid #e8e8e8; border-radius:14px; padding:20px 22px; margin-bottom:12px; }
    .save-card-title { font-family:'DM Sans',sans-serif; font-size:16px; font-weight:700; color:#111; margin-bottom:4px; }
    .save-card-sub { font-family:'DM Mono',monospace; font-size:11px; color:#aaa; }
    </style>
    """, unsafe_allow_html=True)

# ============================================================
# HELPERS
# ============================================================
def _ex_name(ex):   return ex.get("Name", "Exercise")
def _ex_sets(ex):   return ex.get("Sets", 1)
def _ex_reps(ex):   return ex.get("Reps", 0)
def _ex_weight(ex): return ex.get("WeightValue", 0.0)
def _ex_unit(ex):   return ex.get("WeightUnit", "lbs")
def _ex_rest(ex):   return ex.get("RestSeconds", 60)
def _ex_muscle(ex): return ex.get("MuscleGroup", "Other")
def _ex_id(ex):     return ex.get("ExerciseID", "")

def _fmt(s):
    if s <= 0: return "00:00"
    m, s = divmod(int(s), 60)
    return f"{m:02d}:{s:02d}"

def _remaining():
    if not st.session_state.lw_timer_running: return 0
    elapsed = time.time() - st.session_state.lw_timer_start
    return max(0, st.session_state.lw_timer_duration - elapsed)

def _get_rest():
    if st.session_state.lw_custom_rest is not None:
        return st.session_state.lw_custom_rest
    exs = st.session_state.lw_exercises
    idx = st.session_state.lw_current_index
    if exs and idx < len(exs):
        return _ex_rest(exs[idx])
    return 60

def _reset_timer():
    st.session_state.lw_timer_start    = time.time()
    st.session_state.lw_timer_duration = _get_rest()
    st.session_state.lw_timer_running  = False

def _reset_all():
    for k in list(st.session_state.keys()):
        if k.startswith("lw_"):
            del st.session_state[k]
    _init_state()

# ============================================================
# SESSION STATE
# ============================================================
def _init_state():
    defaults = {
        "lw_phase":          "setup",
        "lw_exercises":      [],
        "lw_routine_id":     None,
        "lw_current_index":  0,
        "lw_current_set":    1,
        "lw_custom_rest":    None,
        "lw_timer_start":    time.time(),
        "lw_timer_duration": 60,
        "lw_timer_running":  False,
        "lw_start_ts":       None,
        "lw_manual_adds":    [],
        "lw_freestyle":      False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

# ============================================================
# PHASE 1 — SETUP
# ============================================================
def _render_setup():
    st.markdown('<div class="lw-wrap">', unsafe_allow_html=True)
    st.markdown('<p class="lw-header">Log Workout</p>', unsafe_allow_html=True)
    st.markdown('<p class="lw-sub">Prepare your session</p>', unsafe_allow_html=True)

    user_id = st.session_state.get("userId", "user1")

    # ── Mode toggle ──
    mode = st.radio("", ["📋 Pick a Routine", "🆓 Freestyle"],
                    horizontal=True, key="lw_mode_select",
                    label_visibility="collapsed")
    st.markdown("---")

    if mode == "📋 Pick a Routine":
        st.session_state.lw_freestyle = False
        db_routines = get_user_routines_all(user_id)
        routines = {
            r.get("Name", r.get("RoutineName", r.get("RoutineID", "Unknown"))): r.get("RoutineID")
            for r in db_routines
        }

        if not routines:
            st.warning("No routines found. Create one on the Routines page first.")
            st.stop()

        selected_name = st.selectbox("Choose a routine", list(routines.keys()))
        selected_routine_id = routines[selected_name]

        if st.button("📥 Load Workout", use_container_width=True):
            db_exercises = get_workout_plan(selected_routine_id)
            if db_exercises:
                st.session_state.lw_exercises    = db_exercises
                st.session_state.lw_routine_id   = selected_routine_id
                st.session_state.lw_current_index = 0
                st.session_state.lw_current_set   = 1
                st.session_state.lw_start_ts      = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                st.success(f"Loaded {len(db_exercises)} exercises!")
                st.rerun()
            else:
                st.warning("This routine has no exercises. Add some on the Routines page.")

    else:
        st.session_state.lw_freestyle = True
        st.session_state.lw_routine_id = None
        st.markdown('<p class="section-title">Add Exercises</p>', unsafe_allow_html=True)

        # Show already added exercises
        for i, ex in enumerate(st.session_state.lw_manual_adds):
            col_name, col_del = st.columns([5, 1])
            with col_name:
                st.markdown(f"""
                <div class="ex-card">
                    <div class="ex-card-name">{_ex_name(ex)}</div>
                    <div class="ex-card-meta">{_ex_sets(ex)} sets · {_ex_reps(ex)} reps · {_ex_weight(ex)} {_ex_unit(ex)}</div>
                </div>
                """, unsafe_allow_html=True)
            with col_del:
                st.markdown("<br><br>", unsafe_allow_html=True)
                if st.button("✕", key=f"lw_free_del_{i}"):
                    st.session_state.lw_manual_adds.pop(i)
                    st.rerun()

        with st.form("lw_freestyle_form", clear_on_submit=True):
            ex_name   = st.text_input("Exercise name", placeholder="e.g. Shoulder Press")
            ex_muscle = st.text_input("Muscle group",  placeholder="e.g. Shoulders")
            c1, c2, c3, c4 = st.columns(4)
            with c1: ex_sets   = st.number_input("Sets",   1, 20,  3)
            with c2: ex_reps   = st.number_input("Reps",   1, 100, 10)
            with c3: ex_weight = st.number_input("Weight", 0.0, value=0.0, step=2.5)
            with c4: ex_unit   = st.selectbox("Unit", ["lbs", "kg", "BW"])
            ex_rest = st.slider("Rest (s)", 15, 300, 60, step=5)

            if st.form_submit_button("➕ Add Exercise", use_container_width=True):
                if ex_name.strip():
                    st.session_state.lw_manual_adds.append({
                        "ExerciseID":  f"freestyle_{len(st.session_state.lw_manual_adds)}",
                        "Name":        ex_name.strip(),
                        "MuscleGroup": ex_muscle.strip() or "Other",
                        "Sets":        int(ex_sets),
                        "Reps":        int(ex_reps),
                        "WeightValue": float(ex_weight),
                        "WeightUnit":  ex_unit,
                        "RestSeconds": int(ex_rest),
                    })
                    st.rerun()
                else:
                    st.error("Please enter an exercise name.")

        if st.session_state.lw_manual_adds:
            st.session_state.lw_exercises = st.session_state.lw_manual_adds.copy()

    st.markdown("---")

    all_exs = st.session_state.lw_exercises
    if st.button("▶ Start Workout", use_container_width=True, type="primary",
                 disabled=(len(all_exs) == 0)):
        st.session_state.lw_current_index = 0
        st.session_state.lw_current_set   = 1
        st.session_state.lw_start_ts      = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _reset_timer()
        st.session_state.lw_phase = "active"
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# ============================================================
# PHASE 2 — ACTIVE WORKOUT
# ============================================================
def _render_active():
    exercises    = st.session_state.lw_exercises
    curr_idx     = st.session_state.lw_current_index
    current_ex   = exercises[curr_idx]
    current_set  = st.session_state.lw_current_set
    total_sets   = int(_ex_sets(current_ex))
    nxt          = exercises[curr_idx + 1] if curr_idx + 1 < len(exercises) else None
    remaining    = _remaining()
    is_resting   = st.session_state.lw_timer_running

    st.markdown('<div class="lw-wrap">', unsafe_allow_html=True)
    st.markdown('<p class="lw-header">Log Workout</p>', unsafe_allow_html=True)
    st.markdown(f'<p class="lw-sub">Exercise {curr_idx+1} of {len(exercises)}</p>', unsafe_allow_html=True)

    # Progress bar
    total_sets_all = sum(int(_ex_sets(ex)) for ex in exercises)
    sets_before    = sum(int(_ex_sets(exercises[i])) for i in range(curr_idx))
    current_prog   = sets_before + (current_set if is_resting else current_set - 1)
    st.progress(min(1.0, current_prog / total_sets_all))

    # Timer
    timer_digits = _fmt(remaining) if is_resting else "GO!"
    timer_label  = "REST" if is_resting else f"SET {current_set}/{total_sets}"
    st.markdown(f"""
    <div class="timer-wrap">
        <div class="timer-circle">
            <span class="timer-digits">{timer_digits}</span>
            <span class="timer-label">{timer_label}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Buttons
    col_stop, col_next = st.columns(2)
    with col_stop:
        if st.button("⏹ Finish Workout", use_container_width=True):
            st.session_state.lw_timer_running = False
            st.session_state.lw_phase = "finish"
            st.rerun()

    with col_next:
        if is_resting:
            btn_label, btn_type = "⏭ Skip Rest / Start Set", "secondary"
        elif current_set < total_sets:
            btn_label, btn_type = f"✅ Complete Set {current_set}", "primary"
        else:
            btn_label, btn_type = "⏭ Next Exercise", "primary"

        if st.button(btn_label, use_container_width=True, type=btn_type, key="active_next_btn"):
            if is_resting:
                st.session_state.lw_timer_running = False
            elif current_set < total_sets:
                st.session_state.lw_current_set += 1
                _reset_timer()
                st.session_state.lw_timer_running = True
            elif nxt:
                st.session_state.lw_current_index += 1
                st.session_state.lw_current_set    = 1
                st.session_state.lw_timer_running  = False
                _reset_timer()
            st.rerun()

    # Exercise cards
    st.markdown("---")
    col_c, col_n = st.columns(2)
    with col_c:
        st.markdown('<p class="section-title">Current</p>', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="ex-card active-ex">
            <div class="ex-card-name">{_ex_name(current_ex)}</div>
            <div class="ex-card-meta">Set {current_set} of {total_sets} · {_ex_reps(current_ex)} reps · {_ex_weight(current_ex)} {_ex_unit(current_ex)}</div>
        </div>
        """, unsafe_allow_html=True)
    with col_n:
        st.markdown('<p class="section-title">Next</p>', unsafe_allow_html=True)
        if nxt:
            st.markdown(f'<div class="ex-card" style="opacity:0.55"><div class="ex-card-name">{_ex_name(nxt)}</div></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="ex-card" style="opacity:0.4"><div class="ex-card-name">Finish Line! 🎉</div></div>', unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

    if is_resting and remaining > 0:
        time.sleep(1)
        st.rerun()

# ============================================================
# PHASE 3 — FINISH / SAVE
# ============================================================
def _render_finish():
    exercises = st.session_state.lw_exercises

    st.markdown('<div class="lw-wrap">', unsafe_allow_html=True)
    st.markdown('<p class="lw-header">Save Workout</p>', unsafe_allow_html=True)
    st.markdown('<p class="lw-sub">How do you want to save this session?</p>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # Save as Default
    st.markdown("""
    <div class="save-card">
        <div class="save-card-title">💾 Save as Default</div>
        <div class="save-card-sub">Saves using each exercise's stored sets, reps, and weight.</div>
    </div>
    """, unsafe_allow_html=True)
    if st.button("Save as Default", use_container_width=True, key="lw_save_default"):
        _save_workout(exercises)

    st.markdown("<br>", unsafe_allow_html=True)

    # Save as Modified
    st.markdown("""
    <div class="save-card">
        <div class="save-card-title">✏️ Save as Modified</div>
        <div class="save-card-sub">Edit what you actually did before saving. Stored defaults won't change.</div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("Edit this session"):
        modified = []
        for i, ex in enumerate(exercises):
            st.markdown(f"**{_ex_name(ex)}**")
            c1, c2, c3, c4 = st.columns(4)
            with c1: s = st.number_input("Sets",   1, 20,  int(_ex_sets(ex)),         key=f"lw_mod_s_{i}")
            with c2: r = st.number_input("Reps",   1, 100, int(_ex_reps(ex)),          key=f"lw_mod_r_{i}")
            with c3: w = st.number_input("Weight", 0.0, value=float(_ex_weight(ex)),   key=f"lw_mod_w_{i}", step=2.5)
            with c4: u = st.selectbox("Unit", ["lbs","kg","BW"],
                                      index=["lbs","kg","BW"].index(_ex_unit(ex)) if _ex_unit(ex) in ["lbs","kg","BW"] else 0,
                                      key=f"lw_mod_u_{i}")
            modified.append({**ex, "Sets": s, "Reps": r, "WeightValue": w, "WeightUnit": u})
            st.markdown("---")

        if st.button("Save Modified", use_container_width=True, type="primary", key="lw_save_modified"):
            _save_workout(modified)

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Discard Workout", use_container_width=True, key="lw_discard"):
        _reset_all()
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# ============================================================
# SAVE TO DATABASE + UPDATE GOALS
# ============================================================
def _save_workout(exercises):
    user_id    = st.session_state.get("userId", "user1")
    routine_id = st.session_state.lw_routine_id
    start_ts   = st.session_state.lw_start_ts

    if not start_ts:
        start_ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        success = save_finished_workout(
            user_id=user_id,
            routine_id=routine_id,
            start_time=start_ts,
            exercises_completed=exercises,
        )
    except Exception as e:
        st.error(f"Error saving workout: {e}")
        return

    if success:
        # ── Update goal progress ──
        try:
            goals = get_goals(user_id, include_exercises=True)
            exercise_ids = {_ex_id(ex): ex for ex in exercises}

            for goal in goals:
                if goal.get("Status") != "active":
                    continue
                for ge in goal.get("exercises", []):
                    ge_ex_id = ge.get("ExerciseID")
                    if ge_ex_id in exercise_ids:
                        matched = exercise_ids[ge_ex_id]
                        update_goal_progress(
                            goal_exercise_id=ge.get("GoalExerciseID"),
                            completed_sets=int(_ex_sets(matched)),
                            completed_reps=int(_ex_reps(matched)),
                            completed_weight_value=float(_ex_weight(matched)),
                            completed_weight_unit=_ex_unit(matched),
                        )
        except Exception as e:
            print(f"Goal progress update error: {e}")

        st.balloons()
        st.success("Workout saved!")
    else:
        st.error("Failed to save workout. Check your database connection.")

    _reset_all()
    st.rerun()

# ============================================================
# MANAGE EXERCISES
# ============================================================
def _render_manage():
    DEFAULT_EXERCISES_LIST = [
        {"ExerciseID":"exercise1","Name":"Bicep Curls", "MuscleGroup":"Biceps","Sets":3,"Reps":12,"WeightValue":30.0,"WeightUnit":"lbs","RestSeconds":60},
        {"ExerciseID":"exercise2","Name":"Hammer Curls","MuscleGroup":"Biceps","Sets":3,"Reps":10,"WeightValue":25.0,"WeightUnit":"lbs","RestSeconds":90},
    ]

    if "lw_manage_exercises" not in st.session_state:
        st.session_state.lw_manage_exercises = DEFAULT_EXERCISES_LIST.copy()

    st.markdown('<div class="lw-wrap">', unsafe_allow_html=True)
    st.markdown('<p class="lw-header">Manage Exercises</p>', unsafe_allow_html=True)
    st.markdown('<p class="lw-sub">Edit default sets, reps, and weight for each exercise</p>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    exercises = st.session_state.lw_manage_exercises
    to_remove = None

    for i, ex in enumerate(exercises):
        with st.expander(f"{_ex_name(ex)} — {_ex_muscle(ex)}"):
            c1, c2, c3, c4 = st.columns(4)
            with c1: new_sets   = st.number_input("Sets",   1, 20,  int(_ex_sets(ex)),   key=f"lw_mgmt_sets_{i}")
            with c2: new_reps   = st.number_input("Reps",   1, 100, int(_ex_reps(ex)),   key=f"lw_mgmt_reps_{i}")
            with c3: new_weight = st.number_input("Weight", 0.0, value=float(_ex_weight(ex)), step=2.5, key=f"lw_mgmt_weight_{i}")
            with c4: new_unit   = st.selectbox("Unit", ["lbs","kg","BW"],
                                               index=["lbs","kg","BW"].index(_ex_unit(ex)) if _ex_unit(ex) in ["lbs","kg","BW"] else 0,
                                               key=f"lw_mgmt_unit_{i}")
            new_rest = st.slider("Rest (s)", 15, 300, int(_ex_rest(ex)), step=5, key=f"lw_mgmt_rest_{i}")

            col_save, col_del = st.columns(2)
            with col_save:
                if st.button("Save changes", key=f"lw_mgmt_save_{i}", use_container_width=True):
                    exercises[i] = {**ex, "Sets": new_sets, "Reps": new_reps,
                                    "WeightValue": new_weight, "WeightUnit": new_unit,
                                    "RestSeconds": new_rest}
                    st.success(f"Updated {_ex_name(ex)}")
                    st.rerun()
            with col_del:
                if st.button("Remove", key=f"lw_mgmt_del_{i}", use_container_width=True):
                    to_remove = i

    if to_remove is not None:
        exercises.pop(to_remove)
        st.rerun()

    st.markdown("---")
    st.markdown('<p class="section-title">Add New Exercise</p>', unsafe_allow_html=True)

    with st.form("lw_manage_add", clear_on_submit=True):
        name   = st.text_input("Exercise name", placeholder="e.g. Shoulder Press")
        muscle = st.text_input("Muscle group",  placeholder="e.g. Shoulders")
        c1, c2, c3, c4 = st.columns(4)
        with c1: s = st.number_input("Sets",   1, 20,  3)
        with c2: r = st.number_input("Reps",   1, 100, 10)
        with c3: w = st.number_input("Weight", 0.0, value=0.0, step=2.5)
        with c4: u = st.selectbox("Unit", ["lbs","kg","BW"])
        rest = st.slider("Rest (s)", 15, 300, 60, step=5)

        if st.form_submit_button("Add Exercise", use_container_width=True, type="primary"):
            if name.strip():
                exercises.append({
                    "ExerciseID":  f"custom_{len(exercises)}",
                    "Name":        name.strip(),
                    "MuscleGroup": muscle.strip() or "Other",
                    "Sets": s, "Reps": r,
                    "WeightValue": float(w), "WeightUnit": u,
                    "RestSeconds": int(rest),
                })
                st.success(f"Added {name}")
                st.rerun()
            else:
                st.error("Please enter a name.")

    st.markdown("---")
    if st.button("Reset to defaults", key="lw_mgmt_reset"):
        st.session_state.lw_manage_exercises = DEFAULT_EXERCISES_LIST.copy()
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# ============================================================
# MAIN ENTRY POINT
# ============================================================
def render_log_workout_page():
    _inject_styles()
    _init_state()

    section = st.radio(
        "Select Section",
        ["🏋️ Log Workout", "📋 Manage Exercises"],
        horizontal=True,
        key="lw_section",
        label_visibility="collapsed"
    )
    st.markdown("---")

    if section == "🏋️ Log Workout":
        phase = st.session_state.lw_phase
        if phase == "setup":
            _render_setup()
        elif phase == "active":
            _render_active()
        elif phase == "finish":
            _render_finish()
    else:
        _render_manage()