## Implement `best_coupon` in `shopkart.discounts`

The following function is currently stubbed out in `shopkart/discounts.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `best_coupon(cart, coupons, today=None)`

> Return the code of the valid coupon with the largest discount, or None.
> Ties go to the alphabetically first code.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- best coupon: none valid
- best coupon: picks largest
- best coupon: tie alphabetical
