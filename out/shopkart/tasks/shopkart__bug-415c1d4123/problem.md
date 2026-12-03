## Bug in inventory: "inventory: reserve exact" fails

`Inventory.reserve` in `shopkart/inventory.py` does not behave as documented.

Documented contract:

> Reserve units for a pending order or raise OutOfStock.

### Steps to reproduce

```python
def test_reserve_exact(self, inventory):
    inventory.reserve("JKT", 2)
    assert inventory.available("JKT") == 0
```

_(`inventory` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert 4 == 0
 +  where 4 = available('JKT')
 +    where available = <shopkart.inventory.Inventory object>.available
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- inventory: commit
- inventory: release
- inventory: reserve cart ok
- inventory: reserve reduces available
- place order: place
