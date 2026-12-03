## Implement 3 missing pieces of `Ledger`: `Ledger.balances`, `Ledger.total_spent`, `Ledger.spent_by_person`

The following functions are currently stubbed out in `splitlite/ledger.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `balances(self)`  (method of `Ledger`)

> name -> net balance. Positive means the group owes this person.

### `total_spent(self, category=None, since=None, until=None)`  (method of `Ledger`)

> Sum of expense amounts, optionally filtered by category and an
> inclusive date range.

### `spent_by_person(self)`  (method of `Ledger`)

> name -> total paise this person consumed (their owed shares).

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- balances: balances
- balances: balances sum zero
- balances: payment moves balance
- reports: spent by person
- reports: total
- reports: total category
- reports: total date range inclusive
- reports: total since
- settle plan drops small amounts
- settle plan from ledger
