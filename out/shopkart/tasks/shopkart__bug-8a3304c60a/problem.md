## Bug in discounts: "coupon validity: invalid coupon gives zero" fails

`Coupon.discount` in `shopkart/discounts.py` does not behave as documented.

Documented contract:

> Discount in paise, or 0 if the coupon is not valid.

### Steps to reproduce

```python
def test_invalid_coupon_gives_zero(self, full_cart):
    c = Coupon("BK", FlatOff(100), category="books")
    assert c.discount(full_cart, TODAY) == 0
```

_(`full_cart` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert 1 == 0
 +  where 1 = discount(<shopkart.cart.Cart object>, datetime.date(2026, 12, 3))
 +    where discount = Coupon(code='BK', rule=FlatOff(amount_paise=100), min_subtotal=0, expires=None, category='books').discount
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- best coupon: none valid
