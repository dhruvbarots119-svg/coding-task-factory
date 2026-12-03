## Bug in cart: "most expensive: picks highest subtotal" fails

`Cart.most_expensive_line` in `shopkart/cart.py` does not behave as documented.

Documented contract:

> Return the line with the highest subtotal (first one on ties) or None.

### Steps to reproduce

```python
def test_picks_highest_subtotal(self, cart, products):
    cart.add(products["pen"], 10)
    cart.add(products["book"])
    assert cart.most_expensive_line().product.sku == "BOOK"
```

_(`cart`, `products` are pytest fixtures defined in the project's test suite)_

### Actual result

```
AttributeError: 'NoneType' object has no attribute 'subtotal'
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- most expensive: tie keeps first
