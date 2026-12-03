## Bug report: "reports: search newest first" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_search_newest_first(self, ledger):
    assert [e.amount for e in ledger.search("e")] == [2400, 900, 1500]
```

_(`ledger` is a pytest fixture defined in the project's test suite)_

### Actual result

```
assert [2400, 1500] == [2400, 900, 1500]
  At index 1 diff: 1500 != 900
  Right contains one more item: 1500
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- reports: search description
- reports: search tags case insensitive
