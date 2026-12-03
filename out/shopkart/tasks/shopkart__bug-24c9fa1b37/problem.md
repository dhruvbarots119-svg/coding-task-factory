## Bug in orders: "order: cannot cancel after shipping" fails

`Order.can_cancel` in `shopkart/orders.py` does not behave as documented.

### Steps to reproduce

```python
def test_cannot_cancel_after_shipping(self):
    o = _order()
    o.advance(OrderStatus.PACKED)
    o.advance(OrderStatus.SHIPPED)
    assert not o.can_cancel()
    with pytest.raises(ValueError):
        o.advance(OrderStatus.CANCELLED)
```

### Actual result

```
AssertionError: assert not True
 +  where True = can_cancel()
 +    where can_cancel = Order(order_id='O1', subtotal=10000, discount=1000, tax=1800, shipping=4000, pincode='560034', status=<OrderStatus.SHI...LACED: 'placed'>, <OrderStatus.PACKED: 'packed'>), (<OrderStatus.PACKED: 'packed'>, <OrderStatus.SHIPPED: 'shipped'>)]).can_cancel
```

### Expected result

The scenario above passes, and nothing else regresses.
