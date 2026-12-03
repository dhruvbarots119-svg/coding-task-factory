## Bug in parse: "parse: alone" fails

Something in `splitlite/parse.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_alone(self):
    assert parse_expense("40 auto", "asha")["people"] == ["asha"]
```

### Actual result

```
ValueError: empty line
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- parse: duplicate mentions
- parse: empty
- parse: expense
- parse: payer mentioned
