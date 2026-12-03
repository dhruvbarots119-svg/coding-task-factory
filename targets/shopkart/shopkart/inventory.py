"""Stock and reservations."""


class OutOfStock(Exception):
    def __init__(self, sku, requested, available):
        super().__init__(f"{sku}: requested {requested}, available {available}")
        self.sku = sku
        self.requested = requested
        self.available = available


class Inventory:
    def __init__(self, stock=None):
        self._stock = dict(stock or {})
        self._reserved = {}

    def on_hand(self, sku):
        return self._stock.get(sku, 0)

    def available(self, sku):
        """Units on hand minus units reserved, never below zero."""
        return max(0, self.on_hand(sku) - self._reserved.get(sku, 0))

    def restock(self, sku, qty):
        """Add stock. qty must be positive."""
        if qty <= 0:
            raise ValueError("qty must be positive")
        self._stock[sku] = self.on_hand(sku) + qty

    def reserve(self, sku, qty):
        """Reserve units for a pending order or raise OutOfStock."""
        avail = self.available(sku)
        if qty > avail:
            raise OutOfStock(sku, qty, avail)
        self._reserved[sku] = self._reserved.get(sku, 0) + qty

    def reserve_cart(self, cart):
        """Reserve every line of the cart atomically: if any line is short,
        nothing is reserved and OutOfStock is raised for the first short line."""
        for line in cart.lines():
            avail = self.available(line.product.sku)
            if line.qty > avail:
                raise OutOfStock(line.product.sku, line.qty, avail)
        for line in cart.lines():
            self.reserve(line.product.sku, line.qty)

    def release(self, sku, qty):
        """Release a reservation; releasing more than reserved releases all."""
        current = self._reserved.get(sku, 0)
        remaining = max(0, current - qty)
        if remaining:
            self._reserved[sku] = remaining
        else:
            self._reserved.pop(sku, None)

    def commit(self, sku, qty):
        """Ship reserved units: reduce both reservation and stock."""
        if qty > self._reserved.get(sku, 0):
            raise ValueError("cannot commit more than reserved")
        self.release(sku, qty)
        self._stock[sku] = self.on_hand(sku) - qty

    def low_stock(self, threshold=5):
        """SKUs whose available quantity is below `threshold`, sorted."""
        return sorted(s for s in self._stock if self.available(s) < threshold)
