"""Recurring expenses (rent, subscriptions)."""

import calendar
from datetime import date, timedelta


def add_months(d, n):
    """Add n months, clamping the day to the end of the target month:
    add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)."""
    month_index = d.month - 1 + n
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(d.day, last))


def next_occurrences(start, every, count, after=None):
    """The next `count` dates of a schedule starting at `start`.

    `every` is "daily", "weekly" or "monthly". Monthly schedules keep the
    original day where possible (Jan 31 -> Feb 28 -> Mar 31). If `after` is
    given, only dates strictly after it are returned.
    """
    if count < 0:
        raise ValueError("count must be non-negative")
    if every not in ("daily", "weekly", "monthly"):
        raise ValueError(f"unknown schedule {every}")
    out, i = [], 0
    while len(out) < count:
        if every == "daily":
            d = start + timedelta(days=i)
        elif every == "weekly":
            d = start + timedelta(weeks=i)
        else:
            d = add_months(start, i)
        if after is None or d > after:
            out.append(d)
        i += 1
    return out


def prorate(amount, start, end, period_days=30):
    """Charge for a partial period: amount * days / period_days, where days
    counts both start and end, rounded down to whole paise, capped at amount."""
    if end < start:
        raise ValueError("end before start")
    days = (end - start).days + 1
    return min(amount, amount * days // period_days)
