## Implement `place_order` in `shopkart.orders`

The following function is currently stubbed out in `shopkart/orders.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `place_order(order_id, cart, inventory, pincode, coupons=(), codes=(), express=False, intra_state=True, today=None)`

> Validate and place an order.

> Steps: reject an empty cart (ValueError), check the pincode is serviceable
> (delivery_days raises), reserve stock atomically, apply coupons, compute tax
> on the full subtotal and shipping on the subtotal after discount.
> Returns (order, eta_days, gst_split).

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- place order: bad pincode reserves nothing
- place order: empty cart
- place order: inter state
- place order: place
- place order: shipping on discounted subtotal
