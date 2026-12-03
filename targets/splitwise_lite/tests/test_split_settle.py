import pytest

from splitlite import (Expense, Ledger, settle_plan, simplify_debts, split_equal, split_exact,
                       split_percent, split_shares)
from splitlite.settle import describe


def test_equal_even():
    assert split_equal(900, ["a", "b", "c"]) == {"a": 300, "b": 300, "c": 300}


def test_equal_leftover_goes_to_first():
    assert split_equal(1001, ["a", "b", "c"]) == {"a": 334, "b": 334, "c": 333}


def test_equal_single_person():
    assert split_equal(77, ["a"]) == {"a": 77}


def test_equal_zero_amount():
    assert split_equal(0, ["a", "b"]) == {"a": 0, "b": 0}


def test_equal_no_people():
    with pytest.raises(ValueError):
        split_equal(100, [])


def test_equal_duplicates_rejected():
    with pytest.raises(ValueError):
        split_equal(100, ["a", "a"])


def test_equal_negative_rejected():
    with pytest.raises(ValueError):
        split_equal(-1, ["a"])


def test_exact_ok():
    assert split_exact(500, {"a": 200, "b": 300}) == {"a": 200, "b": 300}


def test_exact_mismatch():
    with pytest.raises(ValueError):
        split_exact(500, {"a": 200, "b": 299})


def test_exact_negative_part():
    with pytest.raises(ValueError):
        split_exact(100, {"a": 150, "b": -50})


def test_shares_basic():
    assert split_shares(300, {"a": 2, "b": 1}) == {"a": 200, "b": 100}


def test_shares_remainder_to_largest_fraction():
    assert split_shares(100, {"a": 1, "b": 1, "c": 1}) == {"a": 34, "b": 33, "c": 33}
    assert split_shares(10, {"a": 1, "b": 2}) == {"a": 3, "b": 7}


def test_shares_zero_share_gets_nothing():
    assert split_shares(100, {"a": 1, "b": 0}) == {"a": 100, "b": 0}


def test_shares_invalid_total():
    with pytest.raises(ValueError):
        split_shares(100, {"a": 0})


def test_shares_negative():
    with pytest.raises(ValueError):
        split_shares(100, {"a": 3, "b": -1})


def test_percent():
    assert split_percent(1000, {"a": 70, "b": 30}) == {"a": 700, "b": 300}


def test_percent_must_sum_100():
    with pytest.raises(ValueError):
        split_percent(1000, {"a": 70, "b": 20})


@pytest.mark.parametrize("amount,people", [(1, ["a", "b"]), (99999, ["a", "b", "c", "d"]),
                                           (7, ["x", "y", "z"])])
def test_equal_always_sums(amount, people):
    assert sum(split_equal(amount, people).values()) == amount


def test_simplify_two_people():
    assert simplify_debts({"a": 500, "b": -500}) == [("b", "a", 500)]


def test_simplify_three_people():
    plan = simplify_debts({"a": 1000, "b": -600, "c": -400})
    assert plan == [("b", "a", 600), ("c", "a", 400)]


def test_simplify_chain():
    plan = simplify_debts({"a": -300, "b": 100, "c": 200})
    assert plan == [("a", "c", 200), ("a", "b", 100)]


def test_simplify_tie_break_by_name():
    plan = simplify_debts({"zed": -100, "amy": -100, "bob": 200})
    assert plan == [("amy", "bob", 100), ("zed", "bob", 100)]


def test_simplify_settled():
    assert simplify_debts({"a": 0, "b": 0}) == []


def test_simplify_unbalanced():
    with pytest.raises(ValueError):
        simplify_debts({"a": 10, "b": -5})


def test_settle_plan_from_ledger():
    lg = Ledger(["asha", "ravi"])
    lg.add_expense(Expense("cab", 600, "asha", {"asha": 300, "ravi": 300}))
    assert settle_plan(lg) == [("ravi", "asha", 300)]


def test_settle_plan_drops_small_amounts():
    lg = Ledger(["a", "b", "c"])
    lg.add_expense(Expense("tea", 1001, "a", split_equal(1001, ["a", "b", "c"])))
    lg.add_expense(Expense("x", 3, "b", {"a": 1, "b": 1, "c": 1}))
    plan = settle_plan(lg, min_amount=5)
    assert all(amt >= 5 for _, _, amt in plan)
    assert settle_plan(lg, min_amount=0) != plan or len(plan) == 2


def test_describe():
    assert describe([("bob", "alice", 1250)]) == ["bob pays alice ₹12.50"]
