## Implement `OutOfStock.__init__` in `shopkart.inventory`

The following function is currently stubbed out in `shopkart/inventory.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `__init__(self, sku, requested, available)`  (method of `OutOfStock`)

> _No docstring; see the acceptance criteria and how the rest of the codebase uses this function._

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- inventory: reserve cart atomic
- inventory: reserve too many
