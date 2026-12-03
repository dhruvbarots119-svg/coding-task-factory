import pytest

from shopkart import Cart
from shopkart.cart import MAX_QTY_PER_LINE


class TestAdd:
    def test_add_one(self, cart, products):
        cart.add(products["pen"])
        assert cart.item_count() == 1

    def test_merge_same_sku(self, cart, products):
        cart.add(products["pen"], 2)
        cart.add(products["pen"], 3)
        assert len(cart.lines()) == 1
        assert cart.lines()[0].qty == 5

    def test_zero_qty_rejected(self, cart, products):
        with pytest.raises(ValueError):
            cart.add(products["pen"], 0)

    def test_cap_exact(self, cart, products):
        cart.add(products["pen"], MAX_QTY_PER_LINE)
        assert cart.item_count() == MAX_QTY_PER_LINE

    def test_cap_exceeded(self, cart, products):
        cart.add(products["pen"], 6)
        with pytest.raises(ValueError):
            cart.add(products["pen"], 5)

    def test_order_preserved(self, cart, products):
        cart.add(products["tee"])
        cart.add(products["pen"])
        cart.add(products["tee"])
        assert [l.product.sku for l in cart.lines()] == ["TEE", "PEN"]


class TestRemove:
    def test_remove_some(self, cart, products):
        cart.add(products["pen"], 4)
        cart.remove("PEN", 1)
        assert cart.item_count() == 3

    def test_remove_all_units_deletes_line(self, cart, products):
        cart.add(products["pen"], 2)
        cart.remove("PEN", 2)
        assert cart.is_empty()

    def test_remove_whole_line(self, cart, products):
        cart.add(products["pen"], 2)
        cart.remove("PEN")
        assert cart.is_empty()

    def test_remove_unknown(self, cart):
        with pytest.raises(KeyError):
            cart.remove("PEN")


class TestTotals:
    def test_subtotal(self, cart, products):
        cart.add(products["pen"], 2)
        cart.add(products["book"])
        assert cart.subtotal() == 2 * 2500 + 49900

    def test_empty_subtotal(self, cart):
        assert cart.subtotal() == 0
        assert cart.is_empty()

    def test_weight(self, cart, products):
        cart.add(products["pen"], 3)
        cart.add(products["rice"])
        assert cart.total_weight() == 60 + 5000

    def test_line_subtotal(self, cart, products):
        line = cart.add(products["tee"], 2)
        assert line.subtotal == 159800


class TestMostExpensive:
    def test_empty(self, cart):
        assert cart.most_expensive_line() is None

    def test_picks_highest_subtotal(self, cart, products):
        cart.add(products["pen"], 10)
        cart.add(products["book"])
        assert cart.most_expensive_line().product.sku == "BOOK"

    def test_tie_keeps_first(self, cart, products):
        from shopkart import Product
        a = Product("A", "A", 100)
        b = Product("B", "B", 50)
        cart.add(a)
        cart.add(b, 2)
        assert cart.most_expensive_line().product.sku == "A"


class TestMergeCarts:
    def test_merge(self, cart, products):
        other = Cart()
        cart.add(products["pen"], 2)
        other.add(products["pen"], 3)
        other.add(products["book"])
        cart.merge(other)
        assert {l.product.sku: l.qty for l in cart.lines()} == {"PEN": 5, "BOOK": 1}

    def test_merge_clamps(self, cart, products):
        other = Cart()
        cart.add(products["pen"], 8)
        other.add(products["pen"], 8)
        cart.merge(other)
        assert cart.lines()[0].qty == MAX_QTY_PER_LINE
