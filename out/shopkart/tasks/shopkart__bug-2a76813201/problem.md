## Bug in inventory: "inventory: unknown sku" fails

Something in `shopkart/inventory.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_unknown_sku(self, inventory):
    assert inventory.available("NOPE") == 0
```

_(`inventory` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert 1 == 0
 +  where 1 = available('NOPE')
 +    where available = <shopkart.inventory.Inventory object>.available
```

### Expected result

The scenario above passes, and nothing else regresses.
