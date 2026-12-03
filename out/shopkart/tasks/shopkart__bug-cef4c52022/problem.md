## Bug report: "catalog add: zero price rejected" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_zero_price_rejected(self):
    with pytest.raises(ValueError):
        Catalog().add(Product("Z", "Zero", 0))
```

### Actual result

```
Failed: DID NOT RAISE ValueError
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- catalog add: float price rejected
