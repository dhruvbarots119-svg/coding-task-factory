## Implement `Order.refund_amount` in `shopkart.orders`

The following function is currently stubbed out in `shopkart/orders.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `refund_amount(self)`  (method of `Order`)

> Cancelled before shipping: full total. Otherwise nothing.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- order: no refund when active
- order: refund when cancelled
