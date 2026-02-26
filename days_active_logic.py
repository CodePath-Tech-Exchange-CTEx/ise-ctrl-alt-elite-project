import datetime as dt


def start_of_week(d: dt.date, week_start: int = 0) -> dt.date:
    return d - dt.timedelta(days=(d.weekday() - week_start) % 7)


def end_of_week(d: dt.date, week_start: int = 0) -> dt.date:
    return start_of_week(d, week_start) + dt.timedelta(days=6)


def compute_streaks(active_dates: set[dt.date], today: dt.date) -> tuple[int, int]:
    best = 0
    cur = 0

    for d in sorted(active_dates):
        if cur == 0:
            cur = 1
        else:
            if (d - dt.timedelta(days=1)) in active_dates:
                cur += 1
            else:
                best = max(best, cur)
                cur = 1

    best = max(best, cur) if active_dates else 0

    # current streak
    probe = today if today in active_dates else today - dt.timedelta(days=1)
    current = 0

    while probe in active_dates:
        current += 1
        probe -= dt.timedelta(days=1)

    return current, best


def extract_workout_dates(workouts_list):
    """Pulls dates out of workout dicts."""
    dates = set()

    def to_date(val):
        if isinstance(val, dt.date) and not isinstance(val, dt.datetime):
            return val
        if isinstance(val, dt.datetime):
            return val.date()
        if isinstance(val, str):
            try:
                return dt.date.fromisoformat(val[:10])
            except Exception:
                return None
        return None

    for w in workouts_list:
        if not isinstance(w, dict):
            continue
        for key in ("date", "timestamp", "start_time"):
            if key in w:
                d = to_date(w[key])
                if d:
                    dates.add(d)
                break

    return dates