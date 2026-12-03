## Implement `line_tax` in `shopkart.tax`

The following function is currently stubbed out in `shopkart/tax.py` and raises `NotImplementedError`. Implement it so the module behaves as specified below. Keep the public signatures unchanged; you may add private helpers.

### `line_tax(line)`

> Tax for one cart line in paise.

### Acceptance criteria

Hidden tests will check (among existing regression tests) that:
- place order: inter state
- place order: place
- place order: shipping on discounted subtotal
- gst: cart tax
- gst: line tax apparel
- gst: line tax electronics
