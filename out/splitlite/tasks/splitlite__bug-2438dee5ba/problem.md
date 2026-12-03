## Bug in parse: "parse: expense" fails

`parse_amount` in `splitlite/parse.py` does not behave as documented.

Documented contract:

> Parse a rupee amount into paise.

> Accepts an optional ₹ / Rs / Rs. / INR prefix, thousands commas and up to
> two decimals: "₹1,250.5" -> 125050. Raises ValueError otherwise.

### Steps to reproduce

```python
def test_expense(self):
    got = parse_expense("250.50 dinner at swati @Ravi @meera #food", "asha")
    assert got == {"amount": 25050, "description": "dinner at swati",
                   "people": ["asha", "ravi", "meera"], "tags": ["food"]}
```

### Actual result

```
AssertionError: assert {'amount': 52...gs': ['food']} == {'amount': 25...gs': ['food']}
  Omitting 3 identical items, use -vv to show
  Differing items:
  {'amount': 52} != {'amount': 25050}
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- parse: amounts
