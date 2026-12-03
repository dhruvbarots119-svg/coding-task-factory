## Implement 2 missing pieces of `splitlite.split`: `_check_people`, `split_equal`

The following functions are currently stubbed out in `splitlite/split.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `_check_people(people)`

> _No docstring; see the acceptance criteria and how the rest of the codebase uses this function._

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
