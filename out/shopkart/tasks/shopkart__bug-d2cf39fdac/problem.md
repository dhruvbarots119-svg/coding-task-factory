## Bug report: "gst: apparel cheap" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_apparel_cheap(self):
    assert apparel_rate(100000) == 5
```

### Actual result

```
assert 12 == 5
 +  where 12 = apparel_rate(100000)
```

### Expected result

The scenario above passes, and nothing else regresses.
