"""Loyalty points."""

TIERS = [(0, "bronze"), (500000, "silver"), (2000000, "gold"), (5000000, "platinum")]
MULTIPLIER = {"bronze": 1, "silver": 1.25, "gold": 1.5, "platinum": 2}
POINT_VALUE = 25            # 1 point = 25 paise
MAX_REDEEM_PERCENT = 20


def tier_for(lifetime_spend):
    """Tier for a lifetime spend in paise: the highest tier whose threshold is
    at or below the spend."""
    tier = TIERS[0][1]
    for threshold, name in TIERS:
        if lifetime_spend >= threshold:
            tier = name
    return tier


def points_for(order_total, lifetime_spend):
    """1 base point per full ₹100 spent, times the tier multiplier, rounded
    down to a whole number of points."""
    base = order_total // 10000
    return int(base * MULTIPLIER[tier_for(lifetime_spend)])


def redeem_points(points, order_total):
    """Redeem points against an order.

    At most MAX_REDEEM_PERCENT % of the order total can be paid with points.
    Returns (points_used, discount_paise).
    """
    cap = order_total * MAX_REDEEM_PERCENT // 100
    usable_value = min(points * POINT_VALUE, cap)
    used = usable_value // POINT_VALUE
    return used, used * POINT_VALUE
