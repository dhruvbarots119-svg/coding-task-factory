## Implement 2 missing pieces of `Inventory`: `Inventory.reserve_cart`, `Inventory.release`

The following functions are currently stubbed out in `shopkart/inventory.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `reserve_cart(self, cart)`  (method of `Inventory`)

> Reserve every line of the cart atomically: if any line is short,
> nothing is reserved and OutOfStock is raised for the first short line.

### `release(self, sku, qty)`  (method of `Inventory`)

> Release a reservation; releasing more than reserved releases all.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- inventory: commit
- inventory: release
- inventory: release too much
- inventory: reserve cart atomic
- inventory: reserve cart ok
- place order: inter state
- place order: place
- place order: shipping on discounted subtotal
