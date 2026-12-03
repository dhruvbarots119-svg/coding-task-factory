## Implement `to_paise` in `shopkart.money`

The following function is currently stubbed out in `shopkart/money.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `to_paise(rupees)`

> Convert a rupee amount (int, float, str or Decimal) to integer paise.

> Rounds half up to the nearest paisa: to_paise("10.005") == 1001.
> Raises ValueError for negative amounts.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- to paise: float input
- to paise: integer rupees
- to paise: negative raises
- to paise: rounds down below half
- to paise: rounds half up
- to paise: string with decimals
- to paise: zero
