## Implement 2 missing pieces of `shopkart.money`: `format_inr`, `allocate`

The following functions are currently stubbed out in `shopkart/money.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `format_inr(paise)`

> Format paise as Indian rupees with Indian digit grouping.

> format_inr(12345678) == "₹1,23,456.78"; negative values get a leading minus.

### `allocate(total, weights)`

> Split `total` paise across `weights` proportionally.

> The parts always sum exactly to `total`; leftover paise go to the
> largest remainders first (ties to the earlier index).

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- allocate: empty
- allocate: even
- allocate: largest remainder wins
- allocate: sums to total
- allocate: zero weights
- format inr: crores
- format inr: hundreds
- format inr: lakhs
- format inr: negative
- format inr: small
- format inr: thousands
