## Implement `delivery_days` in `shopkart.shipping`

The following function is currently stubbed out in `shopkart/shipping.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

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
