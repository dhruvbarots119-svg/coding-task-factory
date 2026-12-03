## Bug in cart: "totals: empty subtotal" fails

`Cart.is_empty` in `shopkart/cart.py` does not behave as documented.

### Steps to reproduce

```python
def test_empty_subtotal(self, cart):
    assert cart.subtotal() == 0
    assert cart.is_empty()
```

_(`cart` is a pytest fixture defined in the project's test suite)_

### Actual result

```
assert {}
 +  where {} = is_empty()
 +    where is_empty = <shopkart.cart.Cart object>.is_empty
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- remove: remove all units deletes line
- remove: remove whole line
- place order: empty cart
- place order: inter state
- place order: place
- place order: shipping on discounted subtotal
