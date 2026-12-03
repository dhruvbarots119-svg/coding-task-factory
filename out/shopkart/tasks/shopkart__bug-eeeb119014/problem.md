## Bug report: "ranges and categories: price range empty" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_price_range_empty(self, catalog):
    assert catalog.price_range("toys") is None
```

_(`catalog` is a pytest fixture defined in the project's test suite)_

### Actual result

```
ValueError: min() iterable argument is empty
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- ranges and categories: price range all
- ranges and categories: price range category
