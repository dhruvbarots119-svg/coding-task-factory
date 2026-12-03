## Implement 2 missing pieces of `Budget`: `Budget.status`, `Budget.alerts`

The following functions are currently stubbed out in `splitlite/budget.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `status(self, ledger, category, month)`  (method of `Budget`)

> 'ok' below WARN_AT % of the limit, 'warning' from WARN_AT % up to
> and including 100 %, 'over' above the limit, 'untracked' if the
> category has no limit.

### `alerts(self, ledger, month)`  (method of `Budget`)

> Sorted list of (category, status) for categories not 'ok'.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- budget: alerts
- budget: status ok
- budget: status over
- budget: status warning at 80
- budget: status warning at limit
- budget: untracked
