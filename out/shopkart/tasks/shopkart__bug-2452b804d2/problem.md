## Bug report: "merge carts: merge clamps" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_merge_clamps(self, cart, products):
    other = Cart()
    cart.add(products["pen"], 8)
    other.add(products["pen"], 8)
    cart.merge(other)
    assert cart.lines()[0].qty == MAX_QTY_PER_LINE
```

_(`cart`, `products` are pytest fixtures defined in the project's test suite)_

### Actual result

```
AssertionError: assert 16 == 10
 +  where 16 = CartLine(product=Product(sku='PEN', name='Blue Gel Pen', price=2500, category='general', weight_g=20, tags=('stationery', 'ink')), qty=16).qty
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- merge carts: merge
