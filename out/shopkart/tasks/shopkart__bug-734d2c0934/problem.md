## Bug in catalog: "ranges and categories: categories" fails

`Catalog.categories` in `shopkart/catalog.py` does not behave as documented.

Documented contract:

> Sorted list of distinct categories with their product counts.

### Steps to reproduce

```python
def test_categories(self, catalog):
    assert catalog.categories() == [("apparel", 2), ("books", 1), ("electronics", 1),
                                    ("general", 1), ("grocery", 1), ("luxury", 1)]
```

_(`catalog` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert [('apparel', ...'luxury', -1)] == [('apparel', ...('luxury', 1)]
  At index 0 diff: ('apparel', -2) != ('apparel', 2)
  Use -v to get more diff
```

### Expected result

The scenario above passes, and nothing else regresses.
