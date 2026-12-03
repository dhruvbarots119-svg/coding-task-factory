## Bug in discounts: "rules: bogo" fails

Something in `shopkart/discounts.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_bogo(self, cart, products):
    cart.add(products["pen"], 4)
    assert BuyXGetY("PEN", 1, 1).amount(cart) == 2 * 2500
```

_(`cart`, `products` are pytest fixtures defined in the project's test suite)_

### Actual result

```
ZeroDivisionError: integer division or modulo by zero
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- rules: buy two get one
