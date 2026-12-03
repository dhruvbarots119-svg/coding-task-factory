## Bug in shipping: "shipping: at threshold free" fails

`shipping_cost` in `shopkart/shipping.py` does not behave as documented.

Documented contract:

> Standard shipping is free at or above FREE_SHIPPING_THRESHOLD (the
> weight fee still applies). Express always pays the base fee plus surcharge.

### Steps to reproduce

```python
def test_at_threshold_free(self):
    assert shipping_cost(49900, 500) == 0
```

### Actual result

```
assert 4000 == 0
 +  where 4000 = shipping_cost(49900, 500)
```

### Expected result

The scenario above passes, and nothing else regresses.
