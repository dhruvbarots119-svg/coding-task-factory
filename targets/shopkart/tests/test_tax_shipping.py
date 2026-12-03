import pytest

from shopkart import cart_tax, delivery_days, gst_for_category, is_serviceable, shipping_cost, split_gst
from shopkart.tax import apparel_rate, line_tax
from shopkart.shipping import weight_fee


class TestGst:
    @pytest.mark.parametrize("cat,rate", [("books", 0), ("grocery", 5), ("electronics", 18),
                                          ("luxury", 28), ("toys", 18)])
    def test_rates(self, cat, rate):
        assert gst_for_category(cat) == rate

    def test_apparel_cheap(self):
        assert apparel_rate(100000) == 5

    def test_apparel_expensive(self):
        assert apparel_rate(100001) == 12

    def test_line_tax_apparel(self, cart, products):
        line = cart.add(products["tee"], 2)
        assert line_tax(line) == 7990

    def test_line_tax_electronics(self, cart, products):
        line = cart.add(products["phone"])
        assert line_tax(line) == 287982

    def test_cart_tax(self, cart, products):
        cart.add(products["book"])
        cart.add(products["rice"], 2)
        cart.add(products["jacket"])
        assert cart_tax(cart) == 0 + 8990 + 65988


class TestSplit:
    def test_intra_even(self):
        assert split_gst(1000, True) == {"cgst": 500, "sgst": 500, "igst": 0}

    def test_intra_odd_paisa_to_cgst(self):
        assert split_gst(1001, True) == {"cgst": 501, "sgst": 500, "igst": 0}

    def test_inter(self):
        assert split_gst(1001, False) == {"cgst": 0, "sgst": 0, "igst": 1001}


class TestServiceable:
    @pytest.mark.parametrize("pin", ["110001", "380015", "560034", "700091"])
    def test_ok(self, pin):
        assert is_serviceable(pin)

    @pytest.mark.parametrize("pin", ["12345", "1100011", "11000A", "012345", "999999"])
    def test_not_ok(self, pin):
        assert not is_serviceable(pin)


class TestShipping:
    def test_weight_fee_light(self):
        assert weight_fee(1000) == 0

    def test_weight_fee_started_kg(self):
        assert weight_fee(1001) == 1500

    def test_weight_fee_multiple(self):
        assert weight_fee(3500) == 3 * 1500

    def test_below_threshold(self):
        assert shipping_cost(49899, 500) == 4000

    def test_at_threshold_free(self):
        assert shipping_cost(49900, 500) == 0

    def test_free_but_heavy(self):
        assert shipping_cost(100000, 2500) == 3000

    def test_express(self):
        assert shipping_cost(100000, 500, express=True) == 4000 + 9900


class TestDelivery:
    def test_metro(self):
        assert delivery_days("560034") == 2

    def test_metro_express(self):
        assert delivery_days("110001", express=True) == 1

    def test_non_metro(self):
        assert delivery_days("380015") == 5

    def test_non_metro_express(self):
        assert delivery_days("380015", express=True) == 3

    def test_unserviceable(self):
        with pytest.raises(ValueError):
            delivery_days("999999")
