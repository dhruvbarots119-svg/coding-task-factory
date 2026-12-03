## Bug in money: "percent of: rounding" fails

`percent_of` in `shopkart/money.py` does not behave as documented.

Documented contract:

> Return `percent` % of `paise`, rounded half up to whole paise.

### Steps to reproduce

```python
def test_rounding(self):
    assert percent_of(333, 5) == 17
```

### Actual result

```
assert 1 == 17
 +  where 1 = percent_of(333, 5)
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- apply coupons: best single
- apply coupons: duplicates counted once
- apply coupons: stackable
- best coupon: picks largest
- rules: percent
- rules: percent cap
- ... and 10 more checks
