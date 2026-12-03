## Implement 3 missing pieces of `shopkart.shipping`: `weight_fee`, `shipping_cost`, `delivery_days`

The following functions are currently stubbed out in `shopkart/shipping.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `weight_fee(weight_g)`

> ₹15 for every started kilogram above the first one.

### `shipping_cost(subtotal, weight_g, express=False)`

> Standard shipping is free at or above FREE_SHIPPING_THRESHOLD (the
> weight fee still applies). Express always pays the base fee plus surcharge.

### `delivery_days(pincode, express=False)`

> Metro pincodes: 2 days (1 with express). Other serviceable: 5 days
> (3 with express). Raises ValueError if not serviceable.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- place order: bad pincode reserves nothing
- place order: inter state
- place order: place
- place order: shipping on discounted subtotal
- delivery: metro
- delivery: metro express
- delivery: non metro
- delivery: non metro express
- delivery: unserviceable
- shipping: at threshold free
- shipping: below threshold
- shipping: express
- ... and 4 more checks
