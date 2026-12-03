"""ShopKart: a small e-commerce core used as the demo target codebase for the
Coding Task Factory. Money is handled in integer paise to avoid float errors."""

from .money import format_inr, to_paise, from_paise, round_half_up
from .catalog import Product, Catalog
from .cart import Cart, CartLine
from .discounts import (PercentOff, FlatOff, BuyXGetY, Coupon, apply_coupons,
                        best_coupon)
from .tax import gst_for_category, split_gst, cart_tax
from .shipping import shipping_cost, delivery_days, is_serviceable
from .inventory import Inventory, OutOfStock
from .orders import Order, OrderStatus, place_order
from .loyalty import points_for, redeem_points, tier_for

__all__ = [
    "format_inr", "to_paise", "from_paise", "round_half_up",
    "Product", "Catalog", "Cart", "CartLine",
    "PercentOff", "FlatOff", "BuyXGetY", "Coupon", "apply_coupons", "best_coupon",
    "gst_for_category", "split_gst", "cart_tax",
    "shipping_cost", "delivery_days", "is_serviceable",
    "Inventory", "OutOfStock", "Order", "OrderStatus", "place_order",
    "points_for", "redeem_points", "tier_for",
]
