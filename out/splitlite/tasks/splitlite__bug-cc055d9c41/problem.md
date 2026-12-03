## Bug in parse: "parse: alone" fails

`parse_expense` in `splitlite/parse.py` does not behave as documented.

Documented contract:

> Parse '<amount> <description words> [@person ...] [#tag ...]'.

> Mentions become the people sharing the expense (lowercased, de-duplicated,
> in order). If nobody is mentioned the payer shares it alone. The payer is
> always included in the split. Returns a dict with keys amount,
> description, people, tags.

### Steps to reproduce

```python
def test_alone(self):
    assert parse_expense("40 auto", "asha")["people"] == ["asha"]
```

### Actual result

```
AssertionError: assert [] == ['asha']
  Right contains one more item: 'asha'
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- parse: duplicate mentions
- parse: expense
- parse: payer mentioned
