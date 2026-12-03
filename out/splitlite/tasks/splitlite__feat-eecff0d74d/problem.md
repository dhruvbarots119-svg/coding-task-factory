## Implement `add_months` in `splitlite.recurring`

The following function is currently stubbed out in `splitlite/recurring.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `add_months(d, n)`

> Add n months, clamping the day to the end of the target month:
> add_months(date(2026, 1, 31), 1) == date(2026, 2, 28).

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- add months backwards
- add months clamps
- add months leap year
- add months simple
- add months year rollover
- add twelve months
- monthly keeps day
