## Bug report: "percent" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_percent():
    assert split_percent(1000, {"a": 70, "b": 30}) == {"a": 700, "b": 300}
```

### Actual result

```
AssertionError: assert {'a': 1, 'b': 1} == {'a': 700, 'b': 300}
  Differing items:
  {'a': 1} != {'a': 700}
  {'b': 1} != {'b': 300}
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- shares basic
- shares remainder to largest fraction
- shares zero share gets nothing
