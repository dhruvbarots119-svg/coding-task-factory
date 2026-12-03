"""Discounts and coupons."""

from dataclasses import dataclass
from datetime import date

from .money import percent_of


@dataclass(frozen=True)
class PercentOff:
    percent: int
    max_discount: int | None = None      # paise cap

    def amount(self, cart):
        """Percent of the cart subtotal, rounded half up, capped at max_discount."""
        d = percent_of(cart.subtotal(), self.percent)
        if self.max_discount is not None:
            d = min(d, self.max_discount)
        return d


@dataclass(frozen=True)
class FlatOff:
    amount_paise: int

    def amount(self, cart):
        """A flat amount, never more than the cart subtotal."""
        return min(self.amount_paise, cart.subtotal())


@dataclass(frozen=True)
class BuyXGetY:
    sku: str
    buy: int
    free: int

    def amount(self, cart):
        """For every `buy + free` units of `sku`, `free` units are free."""
        for line in cart.lines():
            if line.product.sku == self.sku:
                groups = line.qty // (self.buy + self.free)
                return groups * self.free * line.product.price
        return 0


@dataclass(frozen=True)
class Coupon:
    code: str
    rule: object
    min_subtotal: int = 0
    expires: date | None = None
    category: str | None = None

    def is_valid(self, cart, today=None):
        """A coupon is valid if it has not expired (it is still valid on the
        expiry date itself), the cart subtotal meets min_subtotal, and - when
        `category` is set - the cart contains at least one item of it."""
        today = today or date.today()
        if self.expires is not None and today > self.expires:
            return False
        if cart.subtotal() < self.min_subtotal:
            return False
        if self.category is not None:
            return any(l.product.category == self.category for l in cart.lines())
        return True

    def discount(self, cart, today=None):
        """Discount in paise, or 0 if the coupon is not valid."""
        if not self.is_valid(cart, today):
            return 0
        return self.rule.amount(cart)


def normalize_code(code):
    """Coupon codes are case-insensitive and ignore surrounding spaces and
    internal hyphens: ' diwali-50 ' -> 'DIWALI50'."""
    return code.strip().replace("-", "").upper()


def apply_coupons(cart, coupons, codes, today=None, stackable=False):
    """Apply coupons by code.

    Unknown codes are ignored. When `stackable` is False only the single best
    valid coupon is applied. The total discount never exceeds the subtotal.
    Returns (discount_paise, applied_codes).
    """
    by_code = {normalize_code(c.code): c for c in coupons}
    chosen = []
    for code in codes:
        c = by_code.get(normalize_code(code))
        if c is not None and c.is_valid(cart, today) and c not in chosen:
            chosen.append(c)
    if not chosen:
        return 0, []
    if not stackable:
        best = max(chosen, key=lambda c: (c.discount(cart, today), c.code))
        chosen = [best]
    total = sum(c.discount(cart, today) for c in chosen)
    total = min(total, cart.subtotal())
    return total, [c.code for c in chosen]


def best_coupon(cart, coupons, today=None):
    """Return the code of the valid coupon with the largest discount, or None.
    Ties go to the alphabetically first code."""
    best_code, best_amount = None, 0
    for c in sorted(coupons, key=lambda c: c.code):
        amt = c.discount(cart, today)
        if amt > best_amount:
            best_code, best_amount = c.code, amt
    return best_code
