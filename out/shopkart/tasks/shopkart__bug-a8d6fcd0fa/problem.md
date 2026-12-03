## Bug report: "ranges and categories: price range all" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_price_range_all(self, catalog):
    assert catalog.price_range() == (2500, 2499900)
```

_(`catalog` is a pytest fixture defined in the project's test suite)_

### Actual result

```
assert (2500, 2500) == (2500, 2499900)
  At index 1 diff: 2500 != 2499900
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- ranges and categories: price range category
