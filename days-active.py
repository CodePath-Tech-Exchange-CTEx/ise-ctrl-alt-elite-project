import streamlit as st
import streamlit.components.v1 as components
import datetime as dt
import calendar
from data_fetcher import get_user_workouts
from days_active_logic import extract_workout_dates

st.set_page_config(page_title="Days Active", layout="centered")
st.title("Days Active")

workouts = get_user_workouts("user1")

"""db_active_dates = set()
for w in workouts:
    if "date" in w and w["date"] is not None:
        db_active_dates.add(dt.date.fromisoformat(str(w["date"])))
        """
db_active_dates = extract_workout_dates(workouts)

#st.set_page_config(page_title="Days Active", layout="centered")
#st.title("Days Active")

if "active_dates" not in st.session_state:
    st.session_state.active_dates = set(db_active_dates)
else:
    st.session_state.active_dates |= db_active_dates

active_dates: set[dt.date] = st.session_state.active_dates
today = dt.date.today()
# ---------- Date helpers ----------
def start_of_week(d: dt.date, week_start: int = 0) -> dt.date:
    """Return the date for the start of the week containing d.
    week_start: 0=Monday, 6=Sunday
    """
    return d - dt.timedelta(days=(d.weekday() - week_start) % 7)

def end_of_week(d: dt.date, week_start: int = 0) -> dt.date:
    return start_of_week(d, week_start) + dt.timedelta(days=6)

def compute_streaks(active_dates: set[dt.date], today: dt.date) -> tuple[int, int]:
    """Returns (current_streak, best_streak)."""
    # best streak
    best = 0
    cur = 0
    for d in sorted(active_dates):
        if cur == 0:
            cur = 1
        else:
            prev = d - dt.timedelta(days=1)
            if prev in active_dates:
                cur += 1
            else:
                best = max(best, cur)
                cur = 1
    best = max(best, cur) if active_dates else 0

    # current streak (ending today or yesterday, depending on whether today is active)
    current = 0
    probe = today
    if probe not in active_dates:
        probe = today - dt.timedelta(days=1)
    while probe in active_dates:
        current += 1
        probe = probe - dt.timedelta(days=1)

    return current, best

def month_grid(year: int, month: int, week_start: int = 0):
    """Return a matrix of weeks for the month (each week = list of 7 dt.date)."""
    cal = calendar.Calendar(firstweekday=week_start)
    return cal.monthdatescalendar(year, month)

# ---------- Clickable HTML calendar ----------
def render_clickable_calendar(
    year: int,
    month: int,
    active_dates: set[dt.date],
    today: dt.date,
    week_start: int,
    highlight_start: dt.date,
    highlight_end: dt.date,
):
    weekday_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    if week_start == 6:
        weekday_names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

    weeks = month_grid(year, month, week_start=week_start)
    height = 70 + (len(weeks) * 74)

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

            # Disabled for overflow days (prev/next month)
            disabled_attr = "disabled" if not in_month else ""
            badge = "✅" if is_active else ""
            star = "⭐ " if is_today else ""
            iso = d.isoformat()

            cells_html += f"""
              <button class="{' '.join(classes)}" data-date="{iso}" {disabled_attr}>
                <span class="dayNum">{star}{d.day}</span>
                <span class="badge">{badge}</span>
              </button>
            """

    html = f"""
    <div id="calRoot">
      <style>
        .calendar {{
          display: grid;
          grid-template-columns: repeat(7, 1fr);
          gap: 8px;
          max-width: 720px;
          font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
        }}
        .dow {{
           font-weight: 700;
  			padding: 6px 8px;
  			text-align: center;

  			/* NEW — weekday color */
 			 color: #60A5FA;   
        }}
        .cell {{
          border: 1px solid rgba(255,255,255,0.12);
          border-radius: 12px;
          padding: 10px 10px;
          min-height: 54px;
          background: rgba(255,255,255,0.04);
          text-align: left;
          cursor: pointer;
        }}
        .cell:hover {{
          border-color: rgba(255,255,255,0.25);
          background: rgba(255,255,255,0.06);
        }}
        .cell:disabled {{
          cursor: default;
          opacity: 0.35;
        }}

        /* ✅ Current week highlight color (change these values to your theme) */
        .weekHighlight {{
          background: rgba(34, 197, 94, 0.18);     /* green tint */
          border: 1px solid rgba(34, 197, 94, 0.45);
        }}

        /* ⭐ Today outline */
        .today {{
          outline: 2px solid rgba(250, 204, 21, 0.75); /* amber */
          outline-offset: 0px;
        }}

        .dayNum {{
         font-size: 1.05em;
  		font-weight: 700;
  		color: #E5E7EB;   /* light gray (great for dark themes) */
        }}
        .badge {{
          margin-left: 6px;
          font-size: 0.95em;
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

      document.querySelectorAll("button[data-date]").forEach(btn => {{
        btn.addEventListener("click", () => {{
          const iso = btn.getAttribute("data-date");
          sendValue(iso);
        }});
      }});
    </script>
    """

    return components.html(html, height=height, scrolling=False)

# ---------- UI ----------
#st.set_page_config(page_title="Days Active", layout="centered")
#st.title("Days Active")

# Session state: store active days
if "active_dates" not in st.session_state:
    st.session_state.active_dates = set(db_active_dates)
else:
    # merge DB data with any manual toggles
    st.session_state.active_dates |= db_active_dates

active_dates: set[dt.date] = st.session_state.active_dates
today = dt.date.today()

# Controls
colA, colB, colC = st.columns([1.2, 1.2, 1.6])
with colA:
    week_start_label = st.selectbox("Week starts on", ["Mon", "Sun"], index=0)
week_start = 0 if week_start_label == "Mon" else 6

with colB:
    focus = st.date_input("Focus date", value=today)

with colC:
    y = focus.year
    m = focus.month
    st.caption("Tip: click a day to toggle ✅")

# Streak metrics
current_streak, best_streak = compute_streaks(active_dates, today)
m1, m2, m3 = st.columns(3)
m1.metric("Current Streak", f"{current_streak} 🔥")
m2.metric("Best Streak", f"{best_streak} 🏆")
m3.metric("Days Active (month)", str(sum(1 for d in active_dates if d.year == y and d.month == m)))

st.divider()

# Current week range (based on *today*, not focus — change if you want focus-week)
cw_start = start_of_week(today, week_start)
cw_end = end_of_week(today, week_start)

# Render clickable calendar with a colored current-week highlight
clicked_iso = render_clickable_calendar(
    year=y,
    month=m,
    active_dates=active_dates,
    today=today,
    week_start=week_start,
    highlight_start=cw_start,
    highlight_end=cw_end,
)

# Toggle on click
# initialize click memory
if "last_clicked" not in st.session_state:
    st.session_state.last_clicked = None

# Only process valid string clicks
if isinstance(clicked_iso, str) and clicked_iso != st.session_state.last_clicked:
    st.session_state.last_clicked = clicked_iso

    try:
        chosen = dt.date.fromisoformat(clicked_iso)

        if chosen in active_dates:
            active_dates.remove(chosen)
        else:
            active_dates.add(chosen)

        st.session_state.active_dates = active_dates
        st.rerun()

    except ValueError:
        # protects against partial messages from the iframe
        pass


st.divider()

# Quick actions
c1, c2, c3 = st.columns(3)
with c1:
    if st.button("Mark today ✅"):
        active_dates.add(today)
        st.session_state.active_dates = active_dates
        st.rerun()
with c2:
    if st.button("Unmark today"):
        active_dates.discard(today)
        st.session_state.active_dates = active_dates
        st.rerun()
with c3:
    if st.button("Clear all"):
        st.session_state.active_dates = set()
        st.rerun()

#with st.expander("Active dates (debug)"):
 #   st.write(sorted(active_dates))
