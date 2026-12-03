## Bug in ledger: "reports: total" fails

Something in `splitlite/ledger.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_total(self, ledger):
    assert ledger.total_spent() == 4800
```

_(`ledger` is a pytest fixture defined in the project's test suite)_

### Actual result

```
failed on setup with "ValueError: empty name"
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- balances: balances
- balances: balances sum zero
- balances: pay non positive
- balances: pay self
- balances: payment moves balance
- budget: alerts
- ... and 24 more checks
