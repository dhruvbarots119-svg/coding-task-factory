## Implement 2 missing pieces of `shopkart.discounts`: `apply_coupons`, `best_coupon`

The following functions are currently stubbed out in `shopkart/discounts.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `apply_coupons(cart, coupons, codes, today=None, stackable=False)`

> Apply coupons by code.

> Unknown codes are ignored. When `stackable` is False only the single best
> valid coupon is applied. The total discount never exceeds the subtotal.
> Returns (discount_paise, applied_codes).

### `best_coupon(cart, coupons, today=None)`

> Return the code of the valid coupon with the largest discount, or None.
> Ties go to the alphabetically first code.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- apply coupons: best single
- apply coupons: duplicates counted once
- apply coupons: invalid ignored
- apply coupons: never exceeds subtotal
- apply coupons: stackable
- apply coupons: unknown ignored
- best coupon: none valid
- best coupon: picks largest
- best coupon: tie alphabetical
- place order: inter state
- place order: place
- place order: shipping on discounted subtotal
