## Bug report: "coupon validity: valid" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_valid(self, full_cart):
    assert Coupon("SAVE", FlatOff(100)).is_valid(full_cart, TODAY)
```

_(`full_cart` is a pytest fixture defined in the project's test suite)_

### Actual result

```
TypeError: '>' not supported between instances of 'datetime.date' and 'NoneType'
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- apply coupons: best single
- apply coupons: duplicates counted once
- apply coupons: invalid ignored
- apply coupons: never exceeds subtotal
- apply coupons: stackable
- best coupon: none valid
- ... and 10 more checks
