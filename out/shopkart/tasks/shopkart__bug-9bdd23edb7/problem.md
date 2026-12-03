## Bug in cart: "most expensive: tie keeps first" fails

Something in `shopkart/cart.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_tie_keeps_first(self, cart, products):
    from shopkart import Product
    a = Product("A", "A", 100)
    b = Product("B", "B", 50)
    cart.add(a)
    cart.add(b, 2)
    assert cart.most_expensive_line().product.sku == "A"
```

_(`cart`, `products` are pytest fixtures defined in the project's test suite)_

### Actual result

```
AssertionError: assert 'B' == 'A'
  - A
  + B
```

### Expected result

The scenario above passes, and nothing else regresses.
