## Bug report: "apply coupons: best single" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_best_single(self, full_cart, coupons):
    assert apply_coupons(full_cart, coupons, ["flat50", "ten"], TODAY) == (8990, ["TEN"])
```

_(`full_cart`, `coupons` are pytest fixtures defined in the project's test suite)_

### Actual result

```
AssertionError: assert (13990, ['FLAT50', 'TEN']) == (8990, ['TEN'])
  At index 0 diff: 13990 != 8990
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- apply coupons: never exceeds subtotal
- apply coupons: stackable
