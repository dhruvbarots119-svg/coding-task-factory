## Bug in discounts: "rules: percent cap" fails

Something in `shopkart/discounts.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_percent_cap(self, full_cart):
    assert PercentOff(50, max_discount=20000).amount(full_cart) == 20000
```

_(`full_cart` is a pytest fixture defined in the project's test suite)_

### Actual result

```
assert 44950 == 20000
 +  where 44950 = amount(<shopkart.cart.Cart object>)
 +    where amount = PercentOff(percent=50, max_discount=20000).amount
 +      where PercentOff(percent=50, max_discount=20000) = PercentOff(50, max_discount=20000)
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- rules: percent under cap
