## Implement `Catalog.add` in `shopkart.catalog`

The following function is currently stubbed out in `shopkart/catalog.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `add(self, product)`  (method of `Catalog`)

> Add a product. Raises ValueError if the SKU already exists or the
> price is not a positive integer.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- catalog add: duplicate sku
- catalog add: float price rejected
- catalog add: get
- catalog add: get unknown
- catalog add: len
- catalog add: zero price rejected
- ranges and categories: categories
- ranges and categories: price range all
- ranges and categories: price range category
- ranges and categories: price range empty
- search: all words must match
- search: by name
- ... and 5 more checks
