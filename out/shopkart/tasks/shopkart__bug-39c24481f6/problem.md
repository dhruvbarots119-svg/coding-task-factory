## Bug in catalog: "product: heavy at five kg" fails

Something in `shopkart/catalog.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_heavy_at_five_kg(self, products):
    assert products["rice"].is_heavy()
```

_(`products` is a pytest fixture defined in the project's test suite)_

### Actual result

```
AssertionError: assert False
 +  where False = is_heavy()
 +    where is_heavy = Product(sku='RICE', name='Basmati Rice 5kg', price=89900, category='grocery', weight_g=5000, tags=('food',)).is_heavy
```

### Expected result

The scenario above passes, and nothing else regresses.
