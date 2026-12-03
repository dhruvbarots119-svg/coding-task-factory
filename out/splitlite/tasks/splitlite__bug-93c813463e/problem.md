## Bug in split: "equal single person" fails

Something in `splitlite/split.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_equal_single_person():
    assert split_equal(77, ["a"]) == {"a": 77}
```

### Actual result

```
ValueError: need at least one person
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- equal always sums
- equal even
- equal leftover goes to first
- equal no people
- equal zero amount
- settle plan drops small amounts
