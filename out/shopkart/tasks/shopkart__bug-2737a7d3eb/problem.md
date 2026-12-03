## Bug report: "remove: remove whole line" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_remove_whole_line(self, cart, products):
    cart.add(products["pen"], 2)
    cart.remove("PEN")
    assert cart.is_empty()
```

_(`cart`, `products` are pytest fixtures defined in the project's test suite)_

### Actual result

```
KeyError: 'PEN'
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- remove: remove all units deletes line
- remove: remove some
