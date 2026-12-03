## Implement 2 missing pieces of `Ledger`: `Ledger.add_expense`, `Ledger.record_payment`

The following functions are currently stubbed out in `splitlite/ledger.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `add_expense(self, expense)`  (method of `Ledger`)

> Record an expense. The payer and everyone owing must be members and
> the owed parts must sum to the amount.

### `record_payment(self, payer, payee, amount)`  (method of `Ledger`)

> `payer` pays `payee` back. Paying yourself is not allowed.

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
