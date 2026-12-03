## Implement 2 missing pieces of `Cart`: `Cart.add`, `Cart.remove`

The following functions are currently stubbed out in `shopkart/cart.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `add(self, product, qty=1)`  (method of `Cart`)

> Add `qty` of `product`. Quantities for the same SKU are merged.

> Raises ValueError if qty < 1 or the merged quantity would exceed
> MAX_QTY_PER_LINE.

### `remove(self, sku, qty=None)`  (method of `Cart`)

> Remove `qty` units of `sku`, or the whole line if qty is None.
> Removing the last unit deletes the line. Unknown SKUs raise KeyError.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- add: add one
- add: cap exact
- add: cap exceeded
- add: merge same sku
- add: order preserved
- add: zero qty rejected
- merge carts: merge
- merge carts: merge clamps
- most expensive: picks highest subtotal
- most expensive: tie keeps first
- remove: remove all units deletes line
- remove: remove some
- ... and 40 more checks
