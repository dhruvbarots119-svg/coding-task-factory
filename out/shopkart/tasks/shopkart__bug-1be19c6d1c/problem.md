## Bug in shipping: "serviceable: ok (700091)" fails

`is_serviceable` in `shopkart/shipping.py` does not behave as documented.

Documented contract:

> A pincode is serviceable when it is exactly 6 digits, does not start
> with 0 and starts with one of SERVICEABLE_PREFIXES.

### Steps to reproduce

```python
@pytest.mark.parametrize("pin", ["110001", "380015", "560034", "700091"])
def test_ok(self, pin):
    assert is_serviceable(pin)
```

_(`pin` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert False
 +  where False = is_serviceable('700091')
```

### Expected result

The scenario above passes, and nothing else regresses.
