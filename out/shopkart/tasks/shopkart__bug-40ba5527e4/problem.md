## Bug report: "product: just below threshold" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_just_below_threshold(self):
    assert not Product("X", "x", 100, weight_g=4999).is_heavy()
```

### Actual result

```
AssertionError: assert not True
 +  where True = is_heavy()
 +    where is_heavy = Product(sku='X', name='x', price=100, category='general', weight_g=4999, tags=()).is_heavy
 +      where Product(sku='X', name='x', price=100, category='general', weight_g=4999, tags=()) = Product('X', 'x', 100, weight_g=4999)
```

### Expected result

The scenario above passes, and nothing else regresses.
