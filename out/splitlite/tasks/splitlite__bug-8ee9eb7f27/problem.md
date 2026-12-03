## Bug report: "parse: alone" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_alone(self):
    assert parse_expense("40 auto", "asha")["people"] == ["asha"]
```

### Actual result

```
AttributeError: 'NoneType' object has no attribute 'ljust'
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- parse: amounts
- parse: duplicate mentions
- parse: expense
- parse: missing description
- parse: payer mentioned
