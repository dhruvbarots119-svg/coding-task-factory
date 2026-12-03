## Bug report: "budget: invalid limit" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_invalid_limit(self):
    with pytest.raises(ValueError):
        Budget({"food": 0})
```

### Actual result

```
Failed: DID NOT RAISE ValueError
```

### Expected result

The scenario above passes, and nothing else regresses.
