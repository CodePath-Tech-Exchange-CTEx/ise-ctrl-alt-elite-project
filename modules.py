#############################################################################
# modules.py
#
# This file contains modules that may be used throughout the app.
#
# You will write these in Unit 2. Do not change the names or inputs of any
# function other than the example.
#############################################################################

from internals import create_component
from days_active_logic import (
    start_of_week,
    end_of_week,
    compute_streaks,
    extract_workout_dates
)
import datetime as dt
import calendar
import streamlit as st
import streamlit.components.v1 as components

# ---------------- Days Active (Calendar) helpers ----------------
def _start_of_week(d: dt.date, week_start: int = 0) -> dt.date:
    return d - dt.timedelta(days=(d.weekday() - week_start) % 7)

def _end_of_week(d: dt.date, week_start: int = 0) -> dt.date:
    return _start_of_week(d, week_start) + dt.timedelta(days=6)

def _month_grid(year: int, month: int, week_start: int = 0) -> list[list[dt.date]]:
    cal = calendar.Calendar(firstweekday=week_start)
    return cal.monthdatescalendar(year, month)

def _compute_streaks(active_dates: set[dt.date], today: dt.date) -> tuple[int, int]:
    # best streak
    best = 0
    cur = 0
    for d in sorted(active_dates):
        if cur == 0:
            cur = 1
        else:
            cur = cur + 1 if (d - dt.timedelta(days=1)) in active_dates else 1
        best = max(best, cur)

    # current streak ends today if active else yesterday
    probe = today if today in active_dates else today - dt.timedelta(days=1)
    current = 0
    while probe in active_dates:
        current += 1
        probe -= dt.timedelta(days=1)

    return current, best

def _render_clickable_calendar_html(
    *,
    year: int,
    month: int,
    active_dates: set[dt.date],
    today: dt.date,
    week_start: int,
    highlight_start: dt.date,
    highlight_end: dt.date,
    module_id: str,
) -> object:
    weekday_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    if week_start == 6:
        weekday_names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

    weeks = _month_grid(year, month, week_start=week_start)
    height = max(420, 70 + (len(weeks) * 74))

    header_html = "".join([f'<div class="dow">{d}</div>' for d in weekday_names])

    cells_html = ""
    for week in weeks:
        for d in week:
            in_month = (d.month == month)
            is_today = (d == today)
            is_active = (d in active_dates)
            in_current_week = (highlight_start <= d <= highlight_end)

            classes = ["cell"]
            if not in_month:
                classes.append("muted")
            if in_current_week:
                classes.append("weekHighlight")
            if is_today:
                classes.append("today")

            disabled_attr = "disabled" if not in_month else ""
            badge = "✅" if is_active else ""
            star = "⭐ " if is_today else ""
            iso = d.isoformat()

            cells_html += f"""
              <button class="{' '.join(classes)}" data-date="{iso}" {disabled_attr} aria-label="{iso}">
                <span class="dayNum">{star}{d.day}</span>
                <span class="badge">{badge}</span>
              </button>
            """

    html = f"""
    <div id="{module_id}">
      <style>
        /* ✅ Scoped styles: only affect this module */
        #{module_id} .calendar {{
          display: grid;
          grid-template-columns: repeat(7, 1fr);
          gap: 8px;
          max-width: 720px;
          font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
        }}

        /* Weekday header color (non-black) */
        #{module_id} .dow {{
          font-weight: 700;
          padding: 6px 8px;
          text-align: center;
          color: var(--primary-color, #2563EB);
          opacity: 0.95;
        }}

        #{module_id} .cell {{
          border: 1px solid rgba(0, 0, 0, 0.12);
          border-radius: 12px;
          padding: 10px 10px;
          min-height: 54px;
          background: rgba(0, 0, 0, 0.03);
          text-align: left;
          cursor: pointer;
        }}

        #{module_id} .cell:hover {{
          border-color: rgba(0, 0, 0, 0.22);
          background: rgba(0, 0, 0, 0.05);
        }}

        #{module_id} .cell:disabled {{
          cursor: default;
          opacity: 0.35;
        }}

        /* ✅ Current week highlight color */
        #{module_id} .weekHighlight {{
          background: rgba(59, 130, 246, 0.18);
          border: 1px solid rgba(59, 130, 246, 0.45);
        }}

        /* Today outline */
        #{module_id} .today {{
          outline: 2px solid rgba(245, 158, 11, 0.75);
          outline-offset: 0px;
        }}

        /* ✅ Date number color (non-black) */
        #{module_id} .dayNum {{
          font-size: 1.05em;
          font-weight: 700;
          color: rgba(17, 24, 39, 0.88);
        }}

        #{module_id} .muted .dayNum {{
          color: rgba(107, 114, 128, 0.75);
        }}

        #{module_id} .badge {{
          margin-left: 6px;
          font-size: 0.95em;
          color: #16A34A;
        }}

        @media (prefers-color-scheme: dark) {{
          #{module_id} .cell {{
            border: 1px solid rgba(255, 255, 255, 0.14);
            background: rgba(255, 255, 255, 0.05);
          }}
          #{module_id} .cell:hover {{
            border-color: rgba(255, 255, 255, 0.25);
            background: rgba(255, 255, 255, 0.08);
          }}
          #{module_id} .dayNum {{
            color: rgba(229, 231, 235, 0.95);
          }}
          #{module_id} .muted .dayNum {{
            color: rgba(156, 163, 175, 0.7);
          }}
        }}
      </style>

      <div class="calendar">
        {header_html}
        {cells_html}
      </div>
    </div>

    <script>
      function sendValue(value) {{
        const msg = {{
          isStreamlitMessage: true,
          type: "streamlit:setComponentValue",
          value: value
        }};
        window.parent.postMessage(msg, "*");
      }}

      function setHeight(px) {{
        const msg = {{
          isStreamlitMessage: true,
          type: "streamlit:setFrameHeight",
          height: px
        }};
        window.parent.postMessage(msg, "*");
      }}
      setHeight({height});

      document.querySelectorAll("#{module_id} button[data-date]").forEach(btn => {{
        btn.addEventListener("click", () => {{
          const iso = btn.getAttribute("data-date");
          sendValue(iso);
        }});
      }});
    </script>
    """

    return components.html(html, height=height, scrolling=False)


def display_days_active_calendar(
    workouts_list: list[dict] | None = None,
    *,
    key: str = "days_active",
    week_start_label: str = "Mon",     # "Mon" or "Sun"
    highlight_mode: str = "today",     # "today" or "focus"
    show_controls: bool = True,
    show_metrics: bool = True,
    show_quick_actions: bool = True,
):
    """
    Displays a clickable month calendar:
    - highlights the current week with color
    - shows ✅ on days you worked out
    - computes current/best streak
    - click a day to toggle active (updates session state)

    workouts_list: optional list of workout dicts from your data layer.
      If provided, any item with a date will be used to seed active days.
      Supported keys (first match wins): 'date', 'timestamp', 'start_time'
      Values accepted: dt.date, dt.datetime, or ISO string "YYYY-MM-DD" (or datetime ISO)
    """
    # --- derive week start ---
    week_start = 0 if week_start_label == "Mon" else 6

    # --- state keys ---
    ss_active_key = f"{key}:active_dates"
    ss_last_click_key = f"{key}:last_clicked"
    ss_focus_key = f"{key}:focus_date"

    # --- init state ---
    if ss_active_key not in st.session_state:
        st.session_state[ss_active_key] = set()
    if ss_last_click_key not in st.session_state:
        st.session_state[ss_last_click_key] = None
    if ss_focus_key not in st.session_state:
        st.session_state[ss_focus_key] = dt.date.today()

    # --- seed from workouts_list if provided (non-destructive) ---
    if workouts_list:
        seeded = set(st.session_state[ss_active_key])

        def _to_date(val) -> dt.date | None:
            if isinstance(val, dt.date) and not isinstance(val, dt.datetime):
                return val
            if isinstance(val, dt.datetime):
                return val.date()
            if isinstance(val, str):
                # allow "YYYY-MM-DD" or full ISO datetime
                try:
                    return dt.date.fromisoformat(val[:10])
                except Exception:
                    return None
            return None

        for w in workouts_list:
            if not isinstance(w, dict):
                continue
            for k in ("date", "timestamp", "start_time"):
                if k in w:
                    d = _to_date(w.get(k))
                    if d:
                        seeded.add(d)
                    break

        st.session_state[ss_active_key] = seeded

    active_dates: set[dt.date] = set(st.session_state[ss_active_key])
    today = dt.date.today()

    # --- controls ---
    if show_controls:
        colA, colB, colC = st.columns([1.2, 1.2, 1.6])
        with colA:
            week_start_label = st.selectbox(
                "Week starts on", ["Mon", "Sun"],
                index=0 if week_start == 0 else 1,
                key=f"{key}:week_start_label",
            )
        week_start = 0 if week_start_label == "Mon" else 6

        with colB:
            focus = st.date_input("Focus date", value=st.session_state[ss_focus_key], key=f"{key}:focus_input")
            st.session_state[ss_focus_key] = focus

        with colC:
            st.caption("Tip: click a day to toggle ✅")
    else:
        focus = st.session_state[ss_focus_key]

    y, m = focus.year, focus.month

    # --- metrics ---
    if show_metrics:
        current_streak, best_streak = _compute_streaks(active_dates, today)
        m1, m2, m3 = st.columns(3)
        m1.metric("Current Streak", f"{current_streak} 🔥")
        m2.metric("Best Streak", f"{best_streak} 🏆")
        m3.metric("Days Active (month)", str(sum(1 for d in active_dates if d.year == y and d.month == m)))
        st.divider()

    # --- highlight range ---
    base = today if highlight_mode == "today" else focus
    hl_start = _start_of_week(base, week_start)
    hl_end = _end_of_week(base, week_start)

    module_id = f"{key}-calRoot"
    clicked = _render_clickable_calendar_html(
        year=y,
        month=m,
        active_dates=active_dates,
        today=today,
        week_start=week_start,
        highlight_start=hl_start,
        highlight_end=hl_end,
        module_id=module_id,
    )

    # --- toggle on click (safe) ---
    if isinstance(clicked, str) and clicked != st.session_state[ss_last_click_key]:
        st.session_state[ss_last_click_key] = clicked
        try:
            chosen = dt.date.fromisoformat(clicked)
            if chosen in active_dates:
                active_dates.remove(chosen)
            else:
                active_dates.add(chosen)
            st.session_state[ss_active_key] = set(active_dates)
            st.rerun()
        except ValueError:
            pass

    # --- quick actions ---
    if show_quick_actions:
        st.divider()
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("Mark today ✅", key=f"{key}:mark_today"):
                active_dates.add(today)
                st.session_state[ss_active_key] = set(active_dates)
                st.rerun()
        with c2:
            if st.button("Unmark today", key=f"{key}:unmark_today"):
                active_dates.discard(today)
                st.session_state[ss_active_key] = set(active_dates)
                st.rerun()
        with c3:
            if st.button("Clear all", key=f"{key}:clear_all"):
                st.session_state[ss_active_key] = set()
                st.rerun()

    # Return value in case the caller wants it
    return set(st.session_state[ss_active_key])
# This one has been written for you as an example. You may change it as wanted.
def display_my_custom_component(value):
    """Displays a 'my custom component' which showcases an example of how custom
    components work.

    value: the name you'd like to be called by within the app
    """
    # Define any templated data g your HTML file. The contents of
    # 'value' will be inserted to the templated HTML file wherever '{{NAME}}'
    # occurs. You can add as many variables as you want.
    data = {
        'NAME': value,
    }
    # Register and display the component by providing the data and name
    # of the HTML file. HTML must be placed inside the "custom_components" folder.
    html_file_name = "my_custom_component"
    create_component(data, html_file_name)


def display_post(username, user_image, timestamp, content, post_image):
    """Write a good docstring here."""
    pass


def display_activity_summary(workouts_list):
    """Write a good docstring here."""
    pass


def display_recent_workouts(workouts_list):
    """Write a good docstring here."""
    pass


def display_genai_advice(timestamp, content, image):
    """Write a good docstring here."""
    pass

def display_log_workout(workouts_list):
    """Displays the log workout page, allowing users to track their current
    workout session with a rest timer, and manage their exercise list.

    workouts_list: a list of workout dictionaries from get_user_workouts()
    """
    import streamlit as st
    # The full page logic lives in pages/log_workout.py
    # This function can be used to embed the component elsewhere in the app
    st.write(f"Total workouts logged: {len(workouts_list)}")



