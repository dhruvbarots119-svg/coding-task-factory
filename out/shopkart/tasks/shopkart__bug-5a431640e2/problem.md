## Bug in inventory: "inventory: restock invalid" fails

Something in `shopkart/inventory.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_restock_invalid(self, inventory):
    with pytest.raises(ValueError):
        inventory.restock("JKT", 0)
```

_(`inventory` is a pytest fixture defined in the project's test suite)_

### Actual result

```
Failed: DID NOT RAISE ValueError
```

### Expected result

The scenario above passes, and nothing else regresses.
