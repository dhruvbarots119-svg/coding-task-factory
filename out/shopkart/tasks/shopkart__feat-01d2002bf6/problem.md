## Implement 2 missing pieces of `Inventory`: `Inventory.release`, `Inventory.commit`

The following functions are currently stubbed out in `shopkart/inventory.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `release(self, sku, qty)`  (method of `Inventory`)

> Release a reservation; releasing more than reserved releases all.

### `commit(self, sku, qty)`  (method of `Inventory`)

> Ship reserved units: reduce both reservation and stock.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- inventory: commit
- inventory: commit unreserved
- inventory: release
- inventory: release too much
