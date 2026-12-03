## Implement `Ledger.search` in `splitlite.ledger`

The following function is currently stubbed out in `splitlite/ledger.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `search(self, text)`  (method of `Ledger`)

> Expenses whose description or tags contain `text`, case-insensitive,
> newest first.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- reports: search description
- reports: search newest first
- reports: search tags case insensitive
