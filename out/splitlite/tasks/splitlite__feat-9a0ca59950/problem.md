## Implement `simplify_debts` in `splitlite.settle`

The following function is currently stubbed out in `splitlite/settle.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `simplify_debts(balances)`

> Greedy settlement: repeatedly match the largest debtor with the largest
> creditor. Returns a list of (from, to, amount). Ties are broken by name so
> the result is deterministic. Balances must sum to zero.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- settle plan drops small amounts
- settle plan from ledger
- simplify chain
- simplify settled
- simplify three people
- simplify tie break by name
- simplify two people
- simplify unbalanced
