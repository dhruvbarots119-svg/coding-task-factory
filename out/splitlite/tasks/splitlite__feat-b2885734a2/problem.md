## Implement 2 missing pieces of `Ledger`: `Ledger.__init__`, `Ledger.add_member`

The following functions are currently stubbed out in `splitlite/ledger.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `__init__(self, members=())`  (method of `Ledger`)

> _No docstring; see the acceptance criteria and how the rest of the codebase uses this function._

### `add_member(self, name)`  (method of `Ledger`)

> Names are stored lowercase and must be unique.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- balances: balances
- balances: balances sum zero
- balances: pay non positive
- balances: pay self
- balances: payment moves balance
- budget: alerts
- budget: remaining
- budget: status ok
- budget: status over
- budget: status warning at 80
- budget: status warning at limit
- budget: untracked
- ... and 19 more checks
