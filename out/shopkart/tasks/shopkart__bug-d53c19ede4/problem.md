## Bug report: "inventory: available" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_available(self, inventory):
    assert inventory.available("TEE") == 5
```

_(`inventory` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert 0 == 5
 +  where 0 = available('TEE')
 +    where available = <shopkart.inventory.Inventory object>.available
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- inventory: commit
- inventory: low stock
- inventory: low stock threshold
- inventory: release
- inventory: release too much
- inventory: reserve cart atomic
- ... and 8 more checks
