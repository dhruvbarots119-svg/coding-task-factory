from decimal import Decimal

import pytest

from shopkart.money import (allocate, format_inr, from_paise, percent_of, round_half_up,
                            to_paise)


class TestToPaise:
    def test_integer_rupees(self):
        assert to_paise(10) == 1000

    def test_string_with_decimals(self):
        assert to_paise("99.99") == 9999

    def test_rounds_half_up(self):
        assert to_paise("10.005") == 1001

    def test_rounds_down_below_half(self):
        assert to_paise("10.004") == 1000

    def test_float_input(self):
        assert to_paise(0.1) == 10

    def test_zero(self):
        assert to_paise(0) == 0

    def test_negative_raises(self):
        with pytest.raises(ValueError):
            to_paise(-1)


class TestFromPaise:
    def test_basic(self):
        assert from_paise(1999) == Decimal("19.99")

    def test_two_places(self):
        assert str(from_paise(500)) == "5.00"


class TestRoundHalfUp:
    def test_half(self):
        assert round_half_up(2.5) == 3

    def test_below_half(self):
        assert round_half_up(2.49) == 2

    def test_negative_half_away_from_zero(self):
        assert round_half_up(-2.5) == -3


class TestFormatInr:
    def test_small(self):
        assert format_inr(5) == "₹0.05"

    def test_hundreds(self):
        assert format_inr(99900) == "₹999.00"

    def test_thousands(self):
        assert format_inr(123400) == "₹1,234.00"

    def test_lakhs(self):
        assert format_inr(12345678) == "₹1,23,456.78"

    def test_crores(self):
        assert format_inr(1234567890) == "₹1,23,45,678.90"

    def test_negative(self):
        assert format_inr(-150050) == "-₹1,500.50"


class TestPercentOf:
    def test_simple(self):
        assert percent_of(10000, 18) == 1800

    def test_rounding(self):
        assert percent_of(333, 5) == 17

    def test_zero_percent(self):
        assert percent_of(12345, 0) == 0


class TestAllocate:
    def test_even(self):
        assert allocate(100, [1, 1]) == [50, 50]

    def test_sums_to_total(self):
        parts = allocate(1000, [1, 1, 1])
        assert sum(parts) == 1000
        assert parts == [334, 333, 333]

    def test_largest_remainder_wins(self):
        assert allocate(10, [3, 7]) == [3, 7]
        assert allocate(10, [1, 2]) == [3, 7]

    def test_empty(self):
        assert allocate(100, []) == []

    def test_zero_weights(self):
        with pytest.raises(ValueError):
            allocate(100, [0, 0])
