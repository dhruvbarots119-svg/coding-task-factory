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
assert 0 == 4800
 +  where 0 = total_spent()
 +    where total_spent = <splitlite.ledger.Ledger object>.total_spent
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- reports: total category
- reports: total date range inclusive
- reports: total since
