## Bug in split: "percent" fails

`split_percent` in `splitlite/split.py` does not behave as documented.

Documented contract:

> Split by percentages that must sum to exactly 100.

### Steps to reproduce

```python
def test_percent():
    assert split_percent(1000, {"a": 70, "b": 30}) == {"a": 700, "b": 300}
```

### Actual result

```
ValueError: percentages must add up to 100
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- percent must sum 100
