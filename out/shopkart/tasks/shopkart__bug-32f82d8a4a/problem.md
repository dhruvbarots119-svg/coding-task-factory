## Bug report: "delivery: metro" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_metro(self):
    assert delivery_days("560034") == 2
```

### Actual result

```
ValueError: pincode 560034 not serviceable
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- place order: inter state
- place order: place
- place order: shipping on discounted subtotal
- delivery: metro express
- delivery: non metro
- delivery: non metro express
- ... and 2 more checks
