## Implement 3 missing pieces of `splitlite.split`: `split_exact`, `split_shares`, `split_percent`

The following functions are currently stubbed out in `splitlite/split.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `split_exact(amount, parts)`

> Use the given exact parts; they must add up to the amount.

### `split_shares(amount, shares)`

> Split by integer shares (e.g. {"a": 2, "b": 1}).

> Each person gets floor(amount * share / total); the leftover paise go to
> the people with the largest fractional remainder, ties broken by name.

### `split_percent(amount, percents)`

> Split by percentages that must sum to exactly 100.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- exact mismatch
- exact negative part
- exact ok
- percent
- percent must sum 100
- shares basic
- shares invalid total
- shares negative
- shares remainder to largest fraction
- shares zero share gets nothing
