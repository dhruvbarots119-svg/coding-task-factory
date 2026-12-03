## Implement 2 missing pieces of `Catalog`: `Catalog.get`, `Catalog.search`

The following functions are currently stubbed out in `shopkart/catalog.py` and raise `NotImplementedError`. Implement them so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `get(self, sku)`  (method of `Catalog`)

> Return the product for `sku` or raise KeyError.

### `search(self, query, category=None)`  (method of `Catalog`)

> Case-insensitive search on name and tags.

> Every word in `query` must appear in the name or in a tag. Results are
> sorted by price ascending, then by name.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- catalog add: get
- catalog add: get unknown
- search: all words must match
- search: by name
- search: by tag
- search: case insensitive
- search: category filter
- search: sorted by price
- search: tie broken by name
