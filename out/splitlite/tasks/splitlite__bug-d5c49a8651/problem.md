## Bug report: "reports: top categories k" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_top_categories_k(self, ledger):
    assert ledger.top_categories(k=1) == [("food", 3900)]
```

_(`ledger` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert [('travel', -900)] == [('food', 3900)]
  At index 0 diff: ('travel', -900) != ('food', 3900)
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- reports: top categories
