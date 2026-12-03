## Bug in orders: "order: total never negative" fails

Something in `shopkart/orders.py` produces the wrong result in the scenario below.

### Steps to reproduce

```python
def test_total_never_negative(self):
    assert _order(discount=99999).total == 0
```

### Actual result

```
AssertionError: assert 1 == 0
 +  where 1 = Order(order_id='O1', subtotal=10000, discount=99999, tax=1800, shipping=4000, pincode='560034', status=<OrderStatus.PLACED: 'placed'>, coupons=[], history=[]).total
 +    where Order(order_id='O1', subtotal=10000, discount=99999, tax=1800, shipping=4000, pincode='560034', status=<OrderStatus.PLACED: 'placed'>, coupons=[], history=[]) = _order(discount=99999)
```

### Expected result

The scenario above passes, and nothing else regresses.
