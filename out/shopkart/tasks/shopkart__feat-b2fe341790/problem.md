## Implement `PercentOff.amount` in `shopkart.discounts`

The following function is currently stubbed out in `shopkart/discounts.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `amount(self, cart)`  (method of `PercentOff`)

> Percent of the cart subtotal, rounded half up, capped at max_discount.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- apply coupons: best single
- apply coupons: duplicates counted once
- apply coupons: stackable
- best coupon: picks largest
- rules: percent
- rules: percent cap
- rules: percent rounding
- rules: percent under cap
- place order: place
