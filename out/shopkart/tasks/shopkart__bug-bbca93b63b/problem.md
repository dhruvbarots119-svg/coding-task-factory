## Bug report: "order: total" no longer works

A customer-facing check started failing after a recent change. We have not located the cause yet.

### Steps to reproduce

```python
def test_total(self):
    assert _order().total == 14800
```

### Actual result

```
AssertionError: assert 0 == 14800
 +  where 0 = Order(order_id='O1', subtotal=10000, discount=1000, tax=1800, shipping=4000, pincode='560034', status=<OrderStatus.PLACED: 'placed'>, coupons=[], history=[]).total
 +    where Order(order_id='O1', subtotal=10000, discount=1000, tax=1800, shipping=4000, pincode='560034', status=<OrderStatus.PLACED: 'placed'>, coupons=[], history=[]) = _order()
```

### Expected result

The scenario above passes, and nothing else regresses.

### Other scenarios reported as failing

- order: refund when cancelled
- order: total never negative
