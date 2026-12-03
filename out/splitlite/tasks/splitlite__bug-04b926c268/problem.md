## Bug report: "reports: total" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_total(self, ledger):
    assert ledger.total_spent() == 4800
```

_(`ledger` is a pytest fixture defined in the project's test suite)_

### Actual result

```
failed on setup with "KeyError: 'asha is not a member'"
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
