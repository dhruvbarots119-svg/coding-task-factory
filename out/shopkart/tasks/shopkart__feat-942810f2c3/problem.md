## Implement 3 missing pieces of `Inventory`: `Inventory.restock`, `Inventory.reserve`, `Inventory.reserve_cart`

The following functions are currently stubbed out in `shopkart/inventory.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `restock(self, sku, qty)`  (method of `Inventory`)

> Add stock. qty must be positive.

### `reserve(self, sku, qty)`  (method of `Inventory`)

> Reserve units for a pending order or raise OutOfStock.

### `reserve_cart(self, cart)`  (method of `Inventory`)

> Reserve every line of the cart atomically: if any line is short,
> nothing is reserved and OutOfStock is raised for the first short line.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- inventory: commit
- inventory: release
- inventory: release too much
- inventory: reserve cart atomic
- inventory: reserve cart ok
- inventory: reserve exact
- inventory: reserve reduces available
- inventory: reserve too many
- inventory: restock
- inventory: restock invalid
- place order: inter state
- place order: place
- ... and 1 more checks
