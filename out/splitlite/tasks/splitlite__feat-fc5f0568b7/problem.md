## Implement `split_equal` in `splitlite.split`

The following function is currently stubbed out in `splitlite/split.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `split_equal(amount, people)`

> Split evenly. Leftover paise go one each to the first people in order.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- equal always sums
- equal duplicates rejected
- equal even
- equal leftover goes to first
- equal negative rejected
- equal no people
- equal single person
- equal zero amount
- settle plan drops small amounts
