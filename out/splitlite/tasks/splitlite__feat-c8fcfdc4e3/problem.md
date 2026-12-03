## Implement `Ledger.balances` in `splitlite.ledger`

The following function is currently stubbed out in `splitlite/ledger.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `balances(self)`  (method of `Ledger`)

> name -> net balance. Positive means the group owes this person.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- balances: balances
- balances: balances sum zero
- balances: payment moves balance
- settle plan drops small amounts
- settle plan from ledger
