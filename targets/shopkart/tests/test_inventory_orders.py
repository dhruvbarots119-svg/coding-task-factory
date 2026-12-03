from datetime import date

import pytest

from shopkart import (Cart, Coupon, FlatOff, Inventory, OrderStatus, OutOfStock, PercentOff,
                      place_order, points_for, redeem_points, tier_for)
from shopkart.orders import Order


class TestInventory:
    def test_available(self, inventory):
        assert inventory.available("TEE") == 5

    def test_unknown_sku(self, inventory):
        assert inventory.available("NOPE") == 0

    def test_reserve_reduces_available(self, inventory):
        inventory.reserve("TEE", 2)
        assert inventory.available("TEE") == 3
        assert inventory.on_hand("TEE") == 5

    def test_reserve_exact(self, inventory):
        inventory.reserve("JKT", 2)
        assert inventory.available("JKT") == 0

    def test_reserve_too_many(self, inventory):
        with pytest.raises(OutOfStock) as e:
            inventory.reserve("JKT", 3)
        assert (e.value.requested, e.value.available) == (3, 2)

    def test_restock(self, inventory):
        inventory.restock("JKT", 3)
        assert inventory.on_hand("JKT") == 5

    def test_restock_invalid(self, inventory):
        with pytest.raises(ValueError):
            inventory.restock("JKT", 0)

    def test_release(self, inventory):
        inventory.reserve("TEE", 3)
        inventory.release("TEE", 1)
        assert inventory.available("TEE") == 3

    def test_release_too_much(self, inventory):
        inventory.reserve("TEE", 3)
        inventory.release("TEE", 10)
        assert inventory.available("TEE") == 5

    def test_commit(self, inventory):
        inventory.reserve("TEE", 2)
        inventory.commit("TEE", 2)
        assert inventory.on_hand("TEE") == 3
        assert inventory.available("TEE") == 3

    def test_commit_unreserved(self, inventory):
        with pytest.raises(ValueError):
            inventory.commit("TEE", 1)

    def test_low_stock(self, inventory):
        assert inventory.low_stock() == ["JKT", "PHN", "WTC"]

    def test_low_stock_threshold(self, inventory):
        assert inventory.low_stock(threshold=6) == ["JKT", "PHN", "TEE", "WTC"]

    def test_reserve_cart_atomic(self, inventory, cart, products):
        cart.add(products["tee"], 2)
        cart.add(products["jacket"], 3)
        with pytest.raises(OutOfStock):
            inventory.reserve_cart(cart)
        assert inventory.available("TEE") == 5

    def test_reserve_cart_ok(self, inventory, cart, products):
        cart.add(products["tee"], 2)
        cart.add(products["jacket"], 2)
        inventory.reserve_cart(cart)
        assert inventory.available("TEE") == 3
        assert inventory.available("JKT") == 0


def _order(**kw):
    base = dict(order_id="O1", subtotal=10000, discount=1000, tax=1800, shipping=4000,
                pincode="560034")
    base.update(kw)
    return Order(**base)


class TestOrder:
    def test_total(self):
        assert _order().total == 14800

    def test_total_never_negative(self):
        assert _order(discount=99999).total == 0

    def test_happy_path(self):
        o = _order()
        for s in (OrderStatus.PACKED, OrderStatus.SHIPPED, OrderStatus.DELIVERED):
            o.advance(s)
        assert o.status is OrderStatus.DELIVERED
        assert len(o.history) == 3

    def test_illegal_transition(self):
        with pytest.raises(ValueError):
            _order().advance(OrderStatus.DELIVERED)

    def test_cannot_cancel_after_shipping(self):
        o = _order()
        o.advance(OrderStatus.PACKED)
        o.advance(OrderStatus.SHIPPED)
        assert not o.can_cancel()
        with pytest.raises(ValueError):
            o.advance(OrderStatus.CANCELLED)

    def test_refund_when_cancelled(self):
        o = _order()
        o.advance(OrderStatus.CANCELLED)
        assert o.refund_amount() == 14800

    def test_no_refund_when_active(self):
        assert _order().refund_amount() == 0

    def test_history_records_pairs(self):
        o = _order()
        o.advance(OrderStatus.PACKED)
        assert o.history == [(OrderStatus.PLACED, OrderStatus.PACKED)]


class TestPlaceOrder:
    def test_place(self, cart, products, inventory):
        cart.add(products["tee"], 1)
        cart.add(products["pen"], 2)
        coupons = [Coupon("TEN", PercentOff(10))]
        order, eta, gst = place_order("O9", cart, inventory, "560034", coupons, ["ten"],
                                      today=date(2026, 12, 3))
        assert order.subtotal == 84900
        assert order.discount == 8490
        assert order.tax == 3995 + 900
        assert order.shipping == 0
        assert eta == 2
        assert gst == {"cgst": 2448, "sgst": 2447, "igst": 0}
        assert inventory.available("TEE") == 4

    def test_shipping_on_discounted_subtotal(self, cart, products, inventory):
        cart.add(products["book"])                    # 49900, exactly the threshold
        coupons = [Coupon("FLAT", FlatOff(100))]
        order, _, _ = place_order("O2", cart, inventory, "560034", coupons, ["FLAT"],
                                  today=date(2026, 12, 3))
        assert order.shipping == 4000

    def test_empty_cart(self, inventory):
        with pytest.raises(ValueError):
            place_order("O3", Cart(), inventory, "560034")

    def test_bad_pincode_reserves_nothing(self, cart, products, inventory):
        cart.add(products["tee"])
        with pytest.raises(ValueError):
            place_order("O4", cart, inventory, "999999")
        assert inventory.available("TEE") == 5

    def test_inter_state(self, cart, products, inventory):
        cart.add(products["phone"])
        _, _, gst = place_order("O5", cart, inventory, "110001", intra_state=False)
        assert gst["igst"] == 287982


class TestLoyalty:
    @pytest.mark.parametrize("spend,tier", [(0, "bronze"), (499999, "bronze"),
                                            (500000, "silver"), (2000000, "gold"),
                                            (9999999, "platinum")])
    def test_tiers(self, spend, tier):
        assert tier_for(spend) == tier

    def test_points_bronze(self):
        assert points_for(99999, 0) == 9

    def test_points_gold(self):
        assert points_for(100000, 2000000) == 15

    def test_points_silver_rounds_down(self):
        assert points_for(30000, 500000) == 3

    def test_redeem_under_cap(self):
        assert redeem_points(100, 100000) == (100, 2500)

    def test_redeem_capped(self):
        assert redeem_points(10000, 100000) == (800, 20000)

    def test_redeem_zero(self):
        assert redeem_points(0, 100000) == (0, 0)
