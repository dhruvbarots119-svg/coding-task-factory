## Bug in settle: "describe" fails

Something in `splitlite/settle.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_describe():
    assert describe([("bob", "alice", 1250)]) == ["bob pays alice ₹12.50"]
```

### Actual result

```
AssertionError: assert ['bob pays alice ₹12.5.50'] == ['bob pays alice ₹12.50']
  At index 0 diff: 'bob pays alice ₹12.5.50' != 'bob pays alice ₹12.50'
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.
