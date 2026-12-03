## Implement `Order.advance` in `shopkart.orders`

The following function is currently stubbed out in `shopkart/orders.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `advance(self, new_status)`  (method of `Order`)

> Move to `new_status` if the transition is allowed, else ValueError.
> Every successful transition is appended to `history` as
> (old_status, new_status).

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- order: cannot cancel after shipping
- order: happy path
- order: history records pairs
- order: illegal transition
- order: refund when cancelled
