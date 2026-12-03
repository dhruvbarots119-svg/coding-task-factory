## Implement `Budget.__init__` in `splitlite.budget`

The following function is currently stubbed out in `splitlite/budget.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `__init__(self, limits)`  (method of `Budget`)

> `limits` maps category -> monthly limit in paise (positive).

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- budget: alerts
- budget: invalid limit
- budget: remaining
- budget: status ok
- budget: status over
- budget: status warning at 80
- budget: status warning at limit
- budget: untracked
