## Implement 2 missing pieces of `splitlite.recurring`: `next_occurrences`, `prorate`

The following functions are currently stubbed out in `splitlite/recurring.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `next_occurrences(start, every, count, after=None)`

> The next `count` dates of a schedule starting at `start`.

> `every` is "daily", "weekly" or "monthly". Monthly schedules keep the
> original day where possible (Jan 31 -> Feb 28 -> Mar 31). If `after` is
> given, only dates strictly after it are returned.

### `prorate(amount, start, end, period_days=30)`

> Charge for a partial period: amount * days / period_days, where days
> counts both start and end, rounded down to whole paise, capped at amount.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- after is exclusive
- daily
- monthly keeps day
- negative count
- prorate bad range
- prorate capped
- prorate partial
- prorate rounds down
- prorate single day
- unknown schedule
- weekly
- zero count
