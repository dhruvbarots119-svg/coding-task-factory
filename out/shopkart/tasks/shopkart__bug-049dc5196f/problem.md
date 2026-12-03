## Bug in shipping: "shipping: weight fee started kg" fails

Something in `shopkart/shipping.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_weight_fee_started_kg(self):
    assert weight_fee(1001) == 1500
```

### Actual result

```
assert 1.5 == 1500
 +  where 1.5 = weight_fee(1001)
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- shipping: free but heavy
- shipping: weight fee multiple
