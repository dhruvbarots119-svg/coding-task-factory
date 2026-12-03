from datetime import date

import pytest

from shopkart import BuyXGetY, Coupon, FlatOff, PercentOff, apply_coupons, best_coupon
from shopkart.discounts import normalize_code

TODAY = date(2026, 12, 3)


@pytest.fixture
def full_cart(cart, products):
    cart.add(products["pen"], 4)       # 10000
    cart.add(products["tee"], 1)       # 79900
    return cart                        # 89900


class TestRules:
    def test_percent(self, full_cart):
        assert PercentOff(10).amount(full_cart) == 8990

    def test_percent_rounding(self, cart, products):
        cart.add(products["pen"])       # 2500
        assert PercentOff(15).amount(cart) == 375

    def test_percent_cap(self, full_cart):
        assert PercentOff(50, max_discount=20000).amount(full_cart) == 20000

    def test_percent_under_cap(self, full_cart):
        assert PercentOff(10, max_discount=20000).amount(full_cart) == 8990

    def test_flat(self, full_cart):
        assert FlatOff(5000).amount(full_cart) == 5000

    def test_flat_not_more_than_subtotal(self, cart, products):
        cart.add(products["pen"])
        assert FlatOff(9999).amount(cart) == 2500

    def test_bogo(self, cart, products):
        cart.add(products["pen"], 4)
        assert BuyXGetY("PEN", 1, 1).amount(cart) == 2 * 2500

    def test_buy_two_get_one(self, cart, products):
        cart.add(products["pen"], 5)
        assert BuyXGetY("PEN", 2, 1).amount(cart) == 2500

    def test_buy_x_not_in_cart(self, full_cart):
        assert BuyXGetY("BOOK", 1, 1).amount(full_cart) == 0


class TestCouponValidity:
    def test_valid(self, full_cart):
        assert Coupon("SAVE", FlatOff(100)).is_valid(full_cart, TODAY)

    def test_expired(self, full_cart):
        c = Coupon("OLD", FlatOff(100), expires=date(2026, 12, 2))
        assert not c.is_valid(full_cart, TODAY)

    def test_valid_on_expiry_day(self, full_cart):
        c = Coupon("LAST", FlatOff(100), expires=TODAY)
        assert c.is_valid(full_cart, TODAY)

    def test_min_subtotal_exact(self, full_cart):
        assert Coupon("MIN", FlatOff(100), min_subtotal=89900).is_valid(full_cart, TODAY)

    def test_min_subtotal_not_met(self, full_cart):
        assert not Coupon("MIN", FlatOff(100), min_subtotal=90000).is_valid(full_cart, TODAY)

    def test_category_present(self, full_cart):
        assert Coupon("APP", FlatOff(100), category="apparel").is_valid(full_cart, TODAY)

    def test_category_missing(self, full_cart):
        assert not Coupon("BK", FlatOff(100), category="books").is_valid(full_cart, TODAY)

    def test_invalid_coupon_gives_zero(self, full_cart):
        c = Coupon("BK", FlatOff(100), category="books")
        assert c.discount(full_cart, TODAY) == 0


class TestNormalize:
    def test_normalize(self):
        assert normalize_code(" diwali-50 ") == "DIWALI50"

    def test_plain(self):
        assert normalize_code("SAVE10") == "SAVE10"


class TestApplyCoupons:
    @pytest.fixture
    def coupons(self):
        return [
            Coupon("FLAT50", FlatOff(5000)),
            Coupon("TEN", PercentOff(10)),
            Coupon("BIG", PercentOff(20), min_subtotal=1000000),
        ]

    def test_best_single(self, full_cart, coupons):
        assert apply_coupons(full_cart, coupons, ["flat50", "ten"], TODAY) == (8990, ["TEN"])

    def test_stackable(self, full_cart, coupons):
        total, codes = apply_coupons(full_cart, coupons, ["FLAT50", "TEN"], TODAY,
                                     stackable=True)
        assert total == 13990
        assert codes == ["FLAT50", "TEN"]

    def test_unknown_ignored(self, full_cart, coupons):
        assert apply_coupons(full_cart, coupons, ["NOPE"], TODAY) == (0, [])

    def test_invalid_ignored(self, full_cart, coupons):
        assert apply_coupons(full_cart, coupons, ["BIG"], TODAY) == (0, [])

    def test_duplicates_counted_once(self, full_cart, coupons):
        total, codes = apply_coupons(full_cart, coupons, ["TEN", "t-e-n"], TODAY,
                                     stackable=True)
        assert (total, codes) == (8990, ["TEN"])

    def test_never_exceeds_subtotal(self, cart, products):
        cart.add(products["pen"])
        coupons = [Coupon("A", FlatOff(2000)), Coupon("B", FlatOff(2000))]
        total, _ = apply_coupons(cart, coupons, ["A", "B"], TODAY, stackable=True)
        assert total == 2500


class TestBestCoupon:
    def test_picks_largest(self, full_cart):
        coupons = [Coupon("A", FlatOff(1000)), Coupon("B", PercentOff(10))]
        assert best_coupon(full_cart, coupons, TODAY) == "B"

    def test_tie_alphabetical(self, full_cart):
        coupons = [Coupon("ZED", FlatOff(1000)), Coupon("ABC", FlatOff(1000))]
        assert best_coupon(full_cart, coupons, TODAY) == "ABC"

    def test_none_valid(self, full_cart):
        coupons = [Coupon("BK", FlatOff(1000), category="books")]
        assert best_coupon(full_cart, coupons, TODAY) is None
