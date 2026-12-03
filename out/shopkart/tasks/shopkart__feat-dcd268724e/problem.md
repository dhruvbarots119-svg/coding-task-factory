## Implement `Inventory.commit` in `shopkart.inventory`

The following function is currently stubbed out in `shopkart/inventory.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `commit(self, sku, qty)`  (method of `Inventory`)

> Ship reserved units: reduce both reservation and stock.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- inventory: commit
- inventory: commit unreserved
