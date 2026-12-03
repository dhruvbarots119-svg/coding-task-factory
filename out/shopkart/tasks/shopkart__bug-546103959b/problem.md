## Bug in discounts: "coupon validity: category missing" fails

`Coupon.is_valid` in `shopkart/discounts.py` does not behave as documented.

Documented contract:

> A coupon is valid if it has not expired (it is still valid on the
> expiry date itself), the cart subtotal meets min_subtotal, and - when
> `category` is set - the cart contains at least one item of it.

### Steps to reproduce

```python
def test_category_missing(self, full_cart):
    assert not Coupon("BK", FlatOff(100), category="books").is_valid(full_cart, TODAY)
```

_(`full_cart` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert not True
 +  where True = is_valid(<shopkart.cart.Cart object>, datetime.date(2026, 12, 3))
 +    where is_valid = Coupon(code='BK', rule=FlatOff(amount_paise=100), min_subtotal=0, expires=None, category='books').is_valid
 +      where Coupon(code='BK', rule=FlatOff(amount_paise=100), min_subtotal=0, expires=None, category='books') = Coupon('BK', FlatOff(amount_paise=100), category='books')
 +        where FlatOff(amount_paise=100) = FlatOff(100)
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- best coupon: none valid
- coupon validity: invalid coupon gives zero
