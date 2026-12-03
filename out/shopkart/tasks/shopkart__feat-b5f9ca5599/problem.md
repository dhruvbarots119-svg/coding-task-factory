## Implement `Cart.merge` in `shopkart.cart`

The following function is currently stubbed out in `shopkart/cart.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `merge(self, other)`  (method of `Cart`)

> Add every line of `other` into this cart, respecting the per-line cap.
> Lines that would exceed the cap are clamped to MAX_QTY_PER_LINE.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- merge carts: merge
- merge carts: merge clamps
