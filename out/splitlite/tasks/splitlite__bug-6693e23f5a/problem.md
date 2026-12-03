## Bug in settle: "simplify settled" fails

`simplify_debts` in `splitlite/settle.py` does not behave as documented.

Documented contract:

> Greedy settlement: repeatedly match the largest debtor with the largest
> creditor. Returns a list of (from, to, amount). Ties are broken by name so
> the result is deterministic. Balances must sum to zero.

### Steps to reproduce

```python
def test_simplify_settled():
    assert simplify_debts({"a": 0, "b": 0}) == []
```

### Actual result

```
ValueError: balances do not sum to zero
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- settle plan drops small amounts
- settle plan from ledger
- simplify chain
- simplify three people
- simplify tie break by name
- simplify two people
- ... and 1 more checks
