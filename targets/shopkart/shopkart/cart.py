"""Shopping cart."""

from dataclasses import dataclass

MAX_QTY_PER_LINE = 10


@dataclass
class CartLine:
    product: object
    qty: int

    @property
    def subtotal(self):
        return self.product.price * self.qty


class Cart:
    def __init__(self):
        self._lines = {}

    def add(self, product, qty=1):
        """Add `qty` of `product`. Quantities for the same SKU are merged.

        Raises ValueError if qty < 1 or the merged quantity would exceed
        MAX_QTY_PER_LINE.
        """
        if qty < 1:
            raise ValueError("qty must be at least 1")
        line = self._lines.get(product.sku)
        new_qty = qty + (line.qty if line else 0)
        if new_qty > MAX_QTY_PER_LINE:
            raise ValueError(f"max {MAX_QTY_PER_LINE} per item")
        self._lines[product.sku] = CartLine(product, new_qty)
        return self._lines[product.sku]

    def remove(self, sku, qty=None):
        """Remove `qty` units of `sku`, or the whole line if qty is None.
        Removing the last unit deletes the line. Unknown SKUs raise KeyError."""
        if sku not in self._lines:
            raise KeyError(sku)
        line = self._lines[sku]
        if qty is None or qty >= line.qty:
            del self._lines[sku]
        else:
            line.qty -= qty

    def lines(self):
        """Cart lines in the order they were first added."""
        return list(self._lines.values())

    def item_count(self):
        """Total number of units in the cart."""
        return sum(l.qty for l in self._lines.values())

    def subtotal(self):
        """Sum of line subtotals in paise."""
        return sum(l.subtotal for l in self._lines.values())

    def total_weight(self):
        """Total weight in grams."""
        return sum(l.product.weight_g * l.qty for l in self._lines.values())

    def is_empty(self):
        return not self._lines

    def most_expensive_line(self):
        """Return the line with the highest subtotal (first one on ties) or None."""
        best = None
        for line in self._lines.values():
            if best is None or line.subtotal > best.subtotal:
                best = line
        return best

    def merge(self, other):
        """Add every line of `other` into this cart, respecting the per-line cap.
        Lines that would exceed the cap are clamped to MAX_QTY_PER_LINE."""
        for line in other.lines():
            current = self._lines.get(line.product.sku)
            qty = line.qty + (current.qty if current else 0)
            qty = min(qty, MAX_QTY_PER_LINE)
            self._lines[line.product.sku] = CartLine(line.product, qty)
        return self
