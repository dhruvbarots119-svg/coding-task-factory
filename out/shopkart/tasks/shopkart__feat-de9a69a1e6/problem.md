## Implement 3 missing pieces of `shopkart.loyalty`: `tier_for`, `points_for`, `redeem_points`

The following functions are currently stubbed out in `shopkart/loyalty.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `tier_for(lifetime_spend)`

> Tier for a lifetime spend in paise: the highest tier whose threshold is
> at or below the spend.

### `points_for(order_total, lifetime_spend)`

> 1 base point per full ₹100 spent, times the tier multiplier, rounded
> down to a whole number of points.

### `redeem_points(points, order_total)`

> Redeem points against an order.

> At most MAX_REDEEM_PERCENT % of the order total can be paid with points.
> Returns (points_used, discount_paise).

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- loyalty: points bronze
- loyalty: points gold
- loyalty: points silver rounds down
- loyalty: redeem capped
- loyalty: redeem under cap
- loyalty: redeem zero
- loyalty: tiers
