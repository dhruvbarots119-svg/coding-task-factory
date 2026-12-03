## Implement 2 missing pieces of `Order`: `Order.advance`, `Order.refund_amount`

The following functions are currently stubbed out in `shopkart/orders.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `advance(self, new_status)`  (method of `Order`)

> Move to `new_status` if the transition is allowed, else ValueError.
> Every successful transition is appended to `history` as
> (old_status, new_status).

### `refund_amount(self)`  (method of `Order`)

> Cancelled before shipping: full total. Otherwise nothing.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- order: cannot cancel after shipping
- order: happy path
- order: history records pairs
- order: illegal transition
- order: no refund when active
- order: refund when cancelled
