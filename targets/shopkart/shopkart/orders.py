"""Orders and their lifecycle."""

from dataclasses import dataclass, field
from enum import Enum

from .discounts import apply_coupons
from .shipping import delivery_days, shipping_cost
from .tax import cart_tax, split_gst


class OrderStatus(Enum):
    PLACED = "placed"
    PACKED = "packed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


ALLOWED = {
    OrderStatus.PLACED: {OrderStatus.PACKED, OrderStatus.CANCELLED},
    OrderStatus.PACKED: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
    OrderStatus.SHIPPED: {OrderStatus.DELIVERED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}


@dataclass
class Order:
    order_id: str
    subtotal: int
    discount: int
    tax: int
    shipping: int
    pincode: str
    status: OrderStatus = OrderStatus.PLACED
    coupons: list = field(default_factory=list)
    history: list = field(default_factory=list)

    @property
    def total(self):
        """subtotal - discount + tax + shipping, never negative."""
        return max(0, self.subtotal - self.discount + self.tax + self.shipping)

    def advance(self, new_status):
        """Move to `new_status` if the transition is allowed, else ValueError.
        Every successful transition is appended to `history` as
        (old_status, new_status)."""
        if new_status not in ALLOWED[self.status]:
            raise ValueError(f"cannot go from {self.status.value} to {new_status.value}")
        self.history.append((self.status, new_status))
        self.status = new_status

    def can_cancel(self):
        return OrderStatus.CANCELLED in ALLOWED[self.status]

    def refund_amount(self):
        """Cancelled before shipping: full total. Otherwise nothing."""
        if self.status is OrderStatus.CANCELLED:
            shipped = any(new is OrderStatus.SHIPPED for _, new in self.history)
            return 0 if shipped else self.total
        return 0


def place_order(order_id, cart, inventory, pincode, coupons=(), codes=(),
                express=False, intra_state=True, today=None):
    """Validate and place an order.

    Steps: reject an empty cart (ValueError), check the pincode is serviceable
    (delivery_days raises), reserve stock atomically, apply coupons, compute tax
    on the full subtotal and shipping on the subtotal after discount.
    Returns (order, eta_days, gst_split).
    """
    if cart.is_empty():
        raise ValueError("cart is empty")
    eta = delivery_days(pincode, express)
    inventory.reserve_cart(cart)
    discount, applied = apply_coupons(cart, coupons, codes, today)
    subtotal = cart.subtotal()
    tax = cart_tax(cart)
    ship = shipping_cost(subtotal - discount, cart.total_weight(), express)
    order = Order(order_id, subtotal, discount, tax, ship, pincode, coupons=applied)
    return order, eta, split_gst(tax, intra_state)
