## Bug in ledger: "balances: pay non positive" fails

Something in `splitlite/ledger.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_pay_non_positive(self, ledger):
    with pytest.raises(ValueError):
        ledger.record_payment("ravi", "asha", 0)
```

_(`ledger` is a pytest fixture defined in the project's test suite)_

### Actual result

```
Failed: DID NOT RAISE ValueError
```

### Expected result

The scenario above passes, and nothing else regresses.
