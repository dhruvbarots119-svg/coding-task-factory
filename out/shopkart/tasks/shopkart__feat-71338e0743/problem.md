## Implement 3 missing pieces of `shopkart.money`: `to_paise`, `format_inr`, `allocate`

The following functions are currently stubbed out in `shopkart/money.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `to_paise(rupees)`

> Convert a rupee amount (int, float, str or Decimal) to integer paise.

> Rounds half up to the nearest paisa: to_paise("10.005") == 1001.
> Raises ValueError for negative amounts.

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
- to paise: float input
- ... and 6 more checks
