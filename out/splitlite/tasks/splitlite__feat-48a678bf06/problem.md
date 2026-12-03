## Implement 2 missing pieces of `Ledger`: `Ledger.spent_by_person`, `Ledger.top_categories`

The following functions are currently stubbed out in `splitlite/ledger.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `spent_by_person(self)`  (method of `Ledger`)

> name -> total paise this person consumed (their owed shares).

### `top_categories(self, k=3)`  (method of `Ledger`)

> The k categories with the largest totals, as (category, total),
> sorted by total descending then name.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- reports: spent by person
- reports: top categories
- reports: top categories k
