import datetime as dt
from days_active_logic import start_of_week, end_of_week, compute_streaks, extract_workout_dates


def test_start_of_week_monday():
    d = dt.date(2026, 2, 18)  # Wednesday
    assert start_of_week(d, 0) == dt.date(2026, 2, 16)


def test_end_of_week_monday():
    d = dt.date(2026, 2, 18)
    assert end_of_week(d, 0) == dt.date(2026, 2, 22)


def test_simple_streak():
    today = dt.date(2026, 2, 18)
    active = {
        dt.date(2026, 2, 16),
        dt.date(2026, 2, 17),
        dt.date(2026, 2, 18),
    }

    current, best = compute_streaks(active, today)

    assert current == 3
    assert best == 3


def test_broken_streak():
    today = dt.date(2026, 2, 18)
    active = {
        dt.date(2026, 2, 14),
        dt.date(2026, 2, 15),
        dt.date(2026, 2, 18),
    }

    current, best = compute_streaks(active, today)

    assert current == 1
    assert best == 2


def test_workout_date_parsing():
    workouts = [
        {"date": "2026-02-15"},
        {"timestamp": "2026-02-16T10:30:00"},
        {"start_time": dt.datetime(2026, 2, 17, 8, 0)},
    ]

    dates = extract_workout_dates(workouts)

    assert dt.date(2026, 2, 15) in dates
    assert dt.date(2026, 2, 16) in dates
    assert dt.date(2026, 2, 17) in dates
    assert len(dates) == 3