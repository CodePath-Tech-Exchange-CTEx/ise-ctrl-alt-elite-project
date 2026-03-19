import streamlit as st
import time
import datetime

# ============================================================
# THEME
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
# DEFAULT DATA
# ============================================================
DEFAULT_EXERCISES = [
    {"ExerciseID":"exercise1","Name":"Bicep Curls", "MuscleGroup":"Biceps","Sets":3,"Reps":12,"WeightValue":30.0,"WeightUnit":"lbs","RestSeconds":60},
    {"ExerciseID":"exercise2","Name":"Hammer Curls","MuscleGroup":"Biceps","Sets":3,"Reps":10,"WeightValue":25.0,"WeightUnit":"lbs","RestSeconds":90},
]

ROUTINE_OPTIONS = {
    "Freestyle (no routine)": None,
    "Back & Biceps":          "routine1",
    "Leg Day":                "routine2",
    "Chest Day":              "routine3",
}

# ============================================================
# SESSION STATE
# ============================================================
def _init_state():
    defaults = {
        "lw_phase":           "setup",   # setup | active | finish
        "lw_exercises":       [],
        "lw_routine_id":      None,
        "lw_current_index":   0,
        "lw_custom_rest":     None,
        "lw_timer_start":     time.time(),
        "lw_timer_duration":  60,
        "lw_timer_running":   False,
        "lw_timer_remaining": None,
        "lw_start_ts":        None,
        "lw_manual_adds":     [],       # custom exercises added during setup
        "lw_last_routine":    None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

# ============================================================
# HELPERS
# ============================================================
def _get_rest():
    if st.session_state.lw_custom_rest is not None:
        return st.session_state.lw_custom_rest
    exs = st.session_state.lw_exercises
    idx = st.session_state.lw_current_index
    if exs and idx < len(exs):
        ex = exs[idx]
        return ex.get("RestSeconds", ex.get("rest_seconds", 60))
    return 60

def _reset_timer():
    st.session_state.lw_timer_start     = time.time()
    st.session_state.lw_timer_duration  = _get_rest()
    st.session_state.lw_timer_running   = False
    st.session_state.lw_timer_remaining = None

def _fmt(s):
    s = max(0, int(s))
    return f"{s//60}:{str(s%60).zfill(2)}"

def _remaining():
    if st.session_state.lw_timer_running:
        return max(0, st.session_state.lw_timer_duration - (time.time() - st.session_state.lw_timer_start))
    if st.session_state.lw_timer_remaining is not None:
        return st.session_state.lw_timer_remaining
    return st.session_state.lw_timer_duration

def _ex_name(ex): return ex.get("Name", ex.get("name", ""))
def _ex_muscle(ex): return ex.get("MuscleGroup", ex.get("muscle_group", ""))
def _ex_sets(ex): return ex.get("Sets", ex.get("sets", 3))
def _ex_reps(ex): return ex.get("Reps", ex.get("reps", 10))
def _ex_weight(ex): return ex.get("WeightValue", ex.get("weight", 0))
def _ex_unit(ex): return ex.get("WeightUnit", ex.get("weight_unit", "lbs"))
def _ex_rest(ex): return ex.get("RestSeconds", ex.get("rest_seconds", 60))
def _ex_id(ex): return ex.get("ExerciseID", ex.get("exercise_id", ""))

# ============================================================
# PHASE 1 — SETUP
# ============================================================
def _render_setup():
    st.markdown('<div class="lw-wrap">', unsafe_allow_html=True)
    st.markdown('<p class="lw-header">Log Workout</p>', unsafe_allow_html=True)
    st.markdown('<p class="lw-sub">Choose a routine or build your own</p>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # ── Routine picker ──
    st.markdown('<p class="section-title">Routine</p>', unsafe_allow_html=True)
    routine_choice = st.selectbox("", list(ROUTINE_OPTIONS.keys()),
                                  key="lw_routine_choice", label_visibility="collapsed")
    routine_id = ROUTINE_OPTIONS[routine_choice]

    # Reload exercises if routine changed
    if routine_id != st.session_state.lw_last_routine:
        st.session_state.lw_last_routine = routine_id
        st.session_state.lw_manual_adds  = []
        if routine_id:
            try:
                from data_fetcher import get_workout_plan
                loaded = get_workout_plan(routine_id)
                st.session_state.lw_exercises = loaded if loaded else DEFAULT_EXERCISES.copy()
            except Exception:
                st.session_state.lw_exercises = DEFAULT_EXERCISES.copy()
        else:
            st.session_state.lw_exercises = []

    # Combine routine exercises + manual adds
    all_exercises = st.session_state.lw_exercises + st.session_state.lw_manual_adds

    # ── Exercise list ──
    st.markdown('<p class="section-title">Exercises</p>', unsafe_allow_html=True)

    if not all_exercises:
        st.caption("No exercises yet — add some below.")

    to_remove = None
    for i, ex in enumerate(all_exercises):
        col_info, col_del = st.columns([6, 1])
        with col_info:
            st.markdown(f"""
            <div class="ex-card">
                <div class="ex-card-name">{_ex_name(ex)}</div>
                <div class="ex-card-meta">
                    {_ex_muscle(ex)} &nbsp;·&nbsp;
                    {_ex_sets(ex)} sets &nbsp;·&nbsp;
                    {_ex_reps(ex)} reps &nbsp;·&nbsp;
                    {_ex_weight(ex)} {_ex_unit(ex)} &nbsp;·&nbsp;
                    rest {_ex_rest(ex)}s
                </div>
            </div>
            """, unsafe_allow_html=True)
        with col_del:
            st.markdown("<br><br>", unsafe_allow_html=True)
            if st.button("✕", key=f"lw_del_{i}"):
                to_remove = i

    if to_remove is not None:
        # figure out if it's from routine or manual
        n_routine = len(st.session_state.lw_exercises)
        if to_remove < n_routine:
            st.session_state.lw_exercises.pop(to_remove)
        else:
            st.session_state.lw_manual_adds.pop(to_remove - n_routine)
        st.rerun()

    # ── Add custom exercise ──
    st.markdown('<p class="section-title">Add Exercise</p>', unsafe_allow_html=True)
    with st.form("lw_add_form", clear_on_submit=True):
        ex_name   = st.text_input("Exercise name", placeholder="e.g. Shoulder Press")
        ex_muscle = st.text_input("Muscle group",  placeholder="e.g. Shoulders")
        c1, c2, c3, c4 = st.columns(4)
        with c1: ex_sets   = st.number_input("Sets",   min_value=1, max_value=20,  value=3)
        with c2: ex_reps   = st.number_input("Reps",   min_value=1, max_value=100, value=10)
        with c3: ex_weight = st.number_input("Weight", min_value=0.0, value=0.0,   step=2.5)
        with c4: ex_unit   = st.selectbox("Unit", ["lbs", "kg", "BW"])
        ex_rest = st.slider("Rest (seconds)", min_value=15, max_value=300, value=60, step=5)

        if st.form_submit_button("Add Exercise", use_container_width=True):
            if ex_name.strip():
                st.session_state.lw_manual_adds.append({
                    "ExerciseID":   f"custom_{len(st.session_state.lw_manual_adds)}",
                    "Name":         ex_name.strip(),
                    "MuscleGroup":  ex_muscle.strip() or "Other",
                    "Sets":         int(ex_sets),
                    "Reps":         int(ex_reps),
                    "WeightValue":  float(ex_weight),
                    "WeightUnit":   ex_unit,
                    "RestSeconds":  int(ex_rest),
                })
                st.rerun()
            else:
                st.error("Please enter an exercise name.")

    st.markdown("---")

    # ── Start button ──
    if st.button("▶ Start Workout", use_container_width=True, type="primary",
                 disabled=(len(all_exercises) == 0)):
        st.session_state.lw_exercises  = all_exercises
        st.session_state.lw_current_index = 0
        st.session_state.lw_routine_id = routine_id
        st.session_state.lw_start_ts   = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        st.session_state.lw_manual_adds = []
        _reset_timer()
        st.session_state.lw_phase = "active"
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# ============================================================
# PHASE 2 — ACTIVE WORKOUT
# ============================================================
def _render_active():
    exercises = st.session_state.lw_exercises
    idx       = st.session_state.lw_current_index
    current   = exercises[idx] if idx < len(exercises) else None
    nxt       = exercises[idx + 1] if idx + 1 < len(exercises) else None
    remaining = _remaining()

    st.markdown('<div class="lw-wrap">', unsafe_allow_html=True)
    st.markdown('<p class="lw-header">Log Workout</p>', unsafe_allow_html=True)
    st.markdown(f'<p class="lw-sub">Exercise {idx+1} of {len(exercises)}</p>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # ── Timer ──
    st.markdown(f"""
    <div class="timer-wrap">
        <div class="timer-circle">
            <span class="timer-digits">{_fmt(remaining)}</span>
            <span class="timer-label">{"REST" if remaining > 0 else "GO!"}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Start / Pause
    col_t1, col_t2 = st.columns(2)
    with col_t1:
        if not st.session_state.lw_timer_running:
            if st.button("▶ Start Timer", use_container_width=True, key="lw_start_timer"):
                st.session_state.lw_timer_start     = time.time() - (st.session_state.lw_timer_duration - remaining)
                st.session_state.lw_timer_running   = True
                st.session_state.lw_timer_remaining = None
                st.rerun()
        else:
            if st.button("⏸ Pause", use_container_width=True, key="lw_pause_timer"):
                st.session_state.lw_timer_remaining = remaining
                st.session_state.lw_timer_running   = False
                st.rerun()
    with col_t2:
        with st.expander("⏱ Custom timer"):
            cm = st.number_input("Min", 0, 10, 1, key="lw_cm")
            cs = st.number_input("Sec", 0, 59, 0, key="lw_cs")
            if st.button("Set", key="lw_set_custom"):
                t = cm * 60 + cs
                if t > 0:
                    st.session_state.lw_custom_rest = t
                    _reset_timer()
                    st.rerun()

    st.markdown("---")

    # ── Current exercise ──
    st.markdown('<p class="section-title">Current</p>', unsafe_allow_html=True)
    if current:
        st.markdown(f"""
        <div class="ex-card active-ex">
            <div class="ex-card-name">{_ex_name(current)}</div>
            <div class="ex-card-meta">
                {_ex_muscle(current)} &nbsp;·&nbsp;
                {_ex_sets(current)} sets &nbsp;·&nbsp;
                {_ex_reps(current)} reps &nbsp;·&nbsp;
                {_ex_weight(current)} {_ex_unit(current)}
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ── Next exercise ──
    st.markdown('<p class="section-title">Next</p>', unsafe_allow_html=True)
    if nxt:
        st.markdown(f"""
        <div class="ex-card" style="opacity:0.5">
            <div class="ex-card-name">{_ex_name(nxt)}</div>
            <div class="ex-card-meta">{_ex_sets(nxt)} sets &nbsp;·&nbsp; {_ex_reps(nxt)} reps &nbsp;·&nbsp; {_ex_weight(nxt)} {_ex_unit(nxt)}</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="ex-card" style="opacity:0.4">
            <div class="ex-card-name">Last exercise 🎉</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # ── Stop / Next ──
    col_stop, col_next = st.columns(2)
    with col_stop:
        if st.button("⏹ Finish Workout", use_container_width=True, key="lw_stop"):
            st.session_state.lw_timer_running = False
            st.session_state.lw_phase = "finish"
            st.rerun()
    with col_next:
        if st.button("▶ Next Exercise", use_container_width=True, type="primary", key="lw_next"):
            if idx + 1 < len(exercises):
                st.session_state.lw_current_index += 1
            st.session_state.lw_custom_rest = None
            _reset_timer()
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

    # Auto-refresh timer
    if st.session_state.lw_timer_running and remaining > 0:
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

    # ── Save as Default ──
    st.markdown("""
    <div class="save-card">
        <div class="save-card-title">💾 Save as Default</div>
        <div class="save-card-sub">Saves the workout using each exercise's stored sets, reps, and weight. Nothing gets changed.</div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("Save as Default", use_container_width=True, key="lw_save_default"):
        _save_workout(exercises, modified=False)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Save as Modified ──
    st.markdown("""
    <div class="save-card">
        <div class="save-card-title">✏️ Save as Modified</div>
        <div class="save-card-sub">Edit the sets, reps, or weight for this session before saving. Your stored defaults won't change.</div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("Edit this session's exercises"):
        modified_exercises = []
        for i, ex in enumerate(exercises):
            st.markdown(f"**{_ex_name(ex)}**")
            c1, c2, c3, c4 = st.columns(4)
            with c1: s = st.number_input("Sets",   min_value=1, max_value=20,  value=int(_ex_sets(ex)),   key=f"lw_mod_sets_{i}")
            with c2: r = st.number_input("Reps",   min_value=1, max_value=100, value=int(_ex_reps(ex)),   key=f"lw_mod_reps_{i}")
            with c3: w = st.number_input("Weight", min_value=0.0, value=float(_ex_weight(ex)), step=2.5,  key=f"lw_mod_weight_{i}")
            with c4: u = st.selectbox("Unit", ["lbs","kg","BW"], index=["lbs","kg","BW"].index(_ex_unit(ex)) if _ex_unit(ex) in ["lbs","kg","BW"] else 0, key=f"lw_mod_unit_{i}")
            modified_exercises.append({**ex, "Sets": s, "Reps": r, "WeightValue": w, "WeightUnit": u})
            st.markdown("---")

        if st.button("Save Modified", use_container_width=True, type="primary", key="lw_save_modified"):
            _save_workout(modified_exercises, modified=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Discard ──
    if st.button("Discard Workout", use_container_width=True, key="lw_discard"):
        _reset_all()
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# ============================================================
# SAVE TO DATABASE
# ============================================================
def _save_workout(exercises, modified=False):
    try:
        from data_fetcher import save_finished_workout
        if st.session_state.get("lw_start_ts") is None:
            st.session_state.lw_start_ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        user_id    = "user1"
        routine_id = st.session_state.lw_routine_id
        start_ts   = st.session_state.lw_start_ts
        success    = save_finished_workout(user_id, routine_id, start_ts, exercises)
        if success:
            label = "modified" if modified else "default"
            st.success(f"Workout saved ({label})! Great work 💪")
            _reset_all()
            st.rerun()
        else:
            st.error("Could not save — BigQuery client is not connected. Check your .streamlit/secrets.toml file.")
    except Exception as e:
        st.error(f"Error: {e}")

def _reset_all():
    keys = ["lw_phase","lw_exercises","lw_routine_id","lw_current_index",
            "lw_custom_rest","lw_timer_running","lw_timer_remaining",
            "lw_start_ts","lw_manual_adds","lw_last_routine"]
    for k in keys:
        if k in st.session_state:
            del st.session_state[k]

# ============================================================
# MANAGE EXERCISES SECTION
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
        "", ["🏋️ Log Workout", "📋 Manage Exercises"],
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