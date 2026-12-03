from datetime import date

import pytest

from splitlite import Budget, Expense, Ledger, month_key, parse_amount, parse_expense


@pytest.fixture
def ledger():
    lg = Ledger(["Asha", "ravi", "meera"])
    lg.add_expense(Expense("Dinner at Swati", 1500, "asha",
                           {"asha": 500, "ravi": 500, "meera": 500},
                           on=date(2026, 11, 5), category="food", tags=("weekend",)))
    lg.add_expense(Expense("Uber to airport", 900, "ravi", {"ravi": 450, "meera": 450},
                           on=date(2026, 11, 20), category="travel"))
    lg.add_expense(Expense("Groceries", 2400, "meera", {"asha": 800, "ravi": 800, "meera": 800},
                           on=date(2026, 12, 1), category="food", tags=("home", "Weekly")))
    return lg


class TestMembers:
    def test_lowercased(self, ledger):
        assert ledger.members == ["asha", "ravi", "meera"]

    def test_duplicate(self, ledger):
        with pytest.raises(ValueError):
            ledger.add_member(" ASHA ")

    def test_empty(self, ledger):
        with pytest.raises(ValueError):
            ledger.add_member("   ")


class TestExpenses:
    def test_unknown_payer(self, ledger):
        with pytest.raises(KeyError):
            ledger.add_expense(Expense("x", 100, "zoe", {"asha": 100}))

    def test_unknown_debtor(self, ledger):
        with pytest.raises(KeyError):
            ledger.add_expense(Expense("x", 100, "asha", {"zoe": 100}))

    def test_parts_must_add_up(self, ledger):
        with pytest.raises(ValueError):
            ledger.add_expense(Expense("x", 100, "asha", {"asha": 60, "ravi": 30}))

    def test_zero_amount(self, ledger):
        with pytest.raises(ValueError):
            ledger.add_expense(Expense("x", 0, "asha", {}))


class TestBalances:
    def test_balances(self, ledger):
        assert ledger.balances() == {"asha": 200, "ravi": -850, "meera": 650}

    def test_balances_sum_zero(self, ledger):
        assert sum(ledger.balances().values()) == 0

    def test_payment_moves_balance(self, ledger):
        ledger.record_payment("ravi", "asha", 200)
        assert ledger.balances()["ravi"] == -650
        assert ledger.balances()["asha"] == 0

    def test_pay_self(self, ledger):
        with pytest.raises(ValueError):
            ledger.record_payment("ravi", "ravi", 10)

    def test_pay_non_positive(self, ledger):
        with pytest.raises(ValueError):
            ledger.record_payment("ravi", "asha", 0)


class TestReports:
    def test_total(self, ledger):
        assert ledger.total_spent() == 4800

    def test_total_category(self, ledger):
        assert ledger.total_spent(category="food") == 3900

    def test_total_date_range_inclusive(self, ledger):
        assert ledger.total_spent(since=date(2026, 11, 5), until=date(2026, 11, 20)) == 2400

    def test_total_since(self, ledger):
        assert ledger.total_spent(since=date(2026, 11, 21)) == 2400

    def test_spent_by_person(self, ledger):
        assert ledger.spent_by_person() == {"asha": 1300, "ravi": 1750, "meera": 1750}

    def test_top_categories(self, ledger):
        assert ledger.top_categories() == [("food", 3900), ("travel", 900)]

    def test_top_categories_k(self, ledger):
        assert ledger.top_categories(k=1) == [("food", 3900)]

    def test_search_description(self, ledger):
        assert [e.description for e in ledger.search("uber")] == ["Uber to airport"]

    def test_search_tags_case_insensitive(self, ledger):
        assert [e.description for e in ledger.search("weekly")] == ["Groceries"]

    def test_search_newest_first(self, ledger):
        assert [e.amount for e in ledger.search("e")] == [2400, 900, 1500]


class TestParse:
    @pytest.mark.parametrize("text,paise", [("250", 25000), ("250.5", 25050), ("₹1,250.75", 125075),
                                            ("Rs. 99", 9900), ("INR 10.05", 1005), ("0.99", 99)])
    def test_amounts(self, text, paise):
        assert parse_amount(text) == paise

    @pytest.mark.parametrize("bad", ["", "abc", "12.345", "-5", "1,25"])
    def test_bad_amounts(self, bad):
        with pytest.raises(ValueError):
            parse_amount(bad)

    def test_expense(self):
        got = parse_expense("250.50 dinner at swati @Ravi @meera #food", "asha")
        assert got == {"amount": 25050, "description": "dinner at swati",
                       "people": ["asha", "ravi", "meera"], "tags": ["food"]}

    def test_payer_mentioned(self):
        got = parse_expense("100 chai @ravi @asha", "Asha")
        assert got["people"] == ["ravi", "asha"]

    def test_duplicate_mentions(self):
        assert parse_expense("100 chai @ravi @RAVI", "asha")["people"] == ["asha", "ravi"]

    def test_alone(self):
        assert parse_expense("40 auto", "asha")["people"] == ["asha"]

    def test_missing_description(self):
        with pytest.raises(ValueError):
            parse_expense("40 @ravi", "asha")

    def test_empty(self):
        with pytest.raises(ValueError):
            parse_expense("   ", "asha")


class TestBudget:
    def test_month_key(self):
        assert month_key(date(2026, 3, 9)) == "2026-03"

    def test_status_ok(self, ledger):
        assert Budget({"food": 10000}).status(ledger, "food", "2026-11") == "ok"

    def test_status_warning_at_80(self, ledger):
        assert Budget({"food": 1875}).status(ledger, "food", "2026-11") == "warning"

    def test_status_warning_at_limit(self, ledger):
        assert Budget({"food": 1500}).status(ledger, "food", "2026-11") == "warning"

    def test_status_over(self, ledger):
        assert Budget({"food": 1499}).status(ledger, "food", "2026-11") == "over"

    def test_untracked(self, ledger):
        assert Budget({"food": 100}).status(ledger, "travel", "2026-11") == "untracked"

    def test_remaining(self, ledger):
        b = Budget({"food": 2000, "travel": 500})
        assert b.remaining(ledger, "food", "2026-11") == 500
        assert b.remaining(ledger, "travel", "2026-11") == 0

    def test_alerts(self, ledger):
        b = Budget({"food": 2000, "travel": 500, "rent": 100})
        assert b.alerts(ledger, "2026-11") == [("travel", "over")]

    def test_invalid_limit(self):
        with pytest.raises(ValueError):
            Budget({"food": 0})
