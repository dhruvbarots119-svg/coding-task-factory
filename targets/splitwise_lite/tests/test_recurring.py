from datetime import date

import pytest

from splitlite import add_months, next_occurrences
from splitlite.recurring import prorate


def test_add_months_simple():
    assert add_months(date(2026, 1, 15), 1) == date(2026, 2, 15)


def test_add_months_clamps():
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)


def test_add_months_leap_year():
    assert add_months(date(2028, 1, 31), 1) == date(2028, 2, 29)


def test_add_months_year_rollover():
    assert add_months(date(2026, 11, 30), 3) == date(2027, 2, 28)


def test_add_months_backwards():
    assert add_months(date(2026, 3, 31), -1) == date(2026, 2, 28)


def test_add_twelve_months():
    assert add_months(date(2026, 5, 4), 12) == date(2027, 5, 4)


def test_daily():
    assert next_occurrences(date(2026, 12, 30), "daily", 3) == [
        date(2026, 12, 30), date(2026, 12, 31), date(2027, 1, 1)]


def test_weekly():
    assert next_occurrences(date(2026, 12, 1), "weekly", 2) == [date(2026, 12, 1), date(2026, 12, 8)]


def test_monthly_keeps_day():
    assert next_occurrences(date(2026, 1, 31), "monthly", 3) == [
        date(2026, 1, 31), date(2026, 2, 28), date(2026, 3, 31)]


def test_after_is_exclusive():
    got = next_occurrences(date(2026, 12, 1), "weekly", 2, after=date(2026, 12, 8))
    assert got == [date(2026, 12, 15), date(2026, 12, 22)]


def test_zero_count():
    assert next_occurrences(date(2026, 1, 1), "daily", 0) == []


def test_negative_count():
    with pytest.raises(ValueError):
        next_occurrences(date(2026, 1, 1), "daily", -1)


def test_unknown_schedule():
    with pytest.raises(ValueError):
        next_occurrences(date(2026, 1, 1), "yearly", 1)


def test_prorate_partial():
    assert prorate(3000, date(2026, 12, 1), date(2026, 12, 10)) == 1000


def test_prorate_single_day():
    assert prorate(3000, date(2026, 12, 1), date(2026, 12, 1)) == 100


def test_prorate_capped():
    assert prorate(3000, date(2026, 12, 1), date(2027, 1, 31)) == 3000


def test_prorate_rounds_down():
    assert prorate(1000, date(2026, 12, 1), date(2026, 12, 1)) == 33


def test_prorate_bad_range():
    with pytest.raises(ValueError):
        prorate(1000, date(2026, 12, 2), date(2026, 12, 1))
