## Bug in budget: "budget: status over" fails

`Budget.spent` in `splitlite/budget.py` does not behave as documented.

### Steps to reproduce

```python
def test_status_over(self, ledger):
    assert Budget({"food": 1499}).status(ledger, "food", "2026-11") == "over"
```

_(`ledger` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert 'ok' == 'over'
  - over
  + ok
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- budget: alerts
- budget: remaining
- budget: status warning at 80
- budget: status warning at limit
