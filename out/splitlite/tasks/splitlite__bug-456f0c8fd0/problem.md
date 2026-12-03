## Bug in settle: "describe" fails

`describe` in `splitlite/settle.py` does not behave as documented.

Documented contract:

> Human readable lines like 'bob pays alice ₹12.50'.

### Steps to reproduce

```python
def test_describe():
    assert describe([("bob", "alice", 1250)]) == ["bob pays alice ₹12.50"]
```

### Actual result

```
AssertionError: assert ['bob pays alice ₹12.38'] == ['bob pays alice ₹12.50']
  At index 0 diff: 'bob pays alice ₹12.38' != 'bob pays alice ₹12.50'
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.
