## Implement `redeem_points` in `shopkart.loyalty`

The following function is currently stubbed out in `shopkart/loyalty.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `redeem_points(points, order_total)`

> Redeem points against an order.

> At most MAX_REDEEM_PERCENT % of the order total can be paid with points.
> Returns (points_used, discount_paise).

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- loyalty: redeem capped
- loyalty: redeem under cap
- loyalty: redeem zero
