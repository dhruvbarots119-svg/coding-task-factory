## Bug in budget: "budget: remaining" fails

Something in `splitlite/budget.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_remaining(self, ledger):
    b = Budget({"food": 2000, "travel": 500})
    assert b.remaining(ledger, "food", "2026-11") == 500
    assert b.remaining(ledger, "travel", "2026-11") == 0
```

_(`ledger` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert 3500 == 500
 +  where 3500 = remaining(<splitlite.ledger.Ledger object>, 'food', '2026-11')
 +    where remaining = <splitlite.budget.Budget object>.remaining
```

### Expected result

The scenario above passes, and nothing else regresses.
