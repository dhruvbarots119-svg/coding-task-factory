## Bug in tax: "gst: apparel cheap" fails

`apparel_rate` in `shopkart/tax.py` does not behave as documented.

Documented contract:

> Apparel up to ₹1,000 per unit is taxed at 5%, above that at 12%.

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
