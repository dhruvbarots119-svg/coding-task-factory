"""Shipping rules."""

FREE_SHIPPING_THRESHOLD = 49900          # ₹499
BASE_FEE = 4000                          # ₹40
PER_KG_FEE = 1500                        # ₹15 for each started kg above 1 kg
EXPRESS_SURCHARGE = 9900
SERVICEABLE_PREFIXES = ("11", "38", "40", "56", "60", "70")
METRO_PREFIXES = ("11", "40", "56", "60", "70")


def is_serviceable(pincode):
    """A pincode is serviceable when it is exactly 6 digits, does not start
    with 0 and starts with one of SERVICEABLE_PREFIXES."""
    if len(pincode) != 6 or not pincode.isdigit() or pincode[0] == "0":
        return False
    return pincode.startswith(SERVICEABLE_PREFIXES)


def weight_fee(weight_g):
    """₹15 for every started kilogram above the first one."""
    if weight_g <= 1000:
        return 0
    extra_kg = -(-(weight_g - 1000) // 1000)
    return extra_kg * PER_KG_FEE


def shipping_cost(subtotal, weight_g, express=False):
    """Standard shipping is free at or above FREE_SHIPPING_THRESHOLD (the
    weight fee still applies). Express always pays the base fee plus surcharge."""
    if express:
        return BASE_FEE + EXPRESS_SURCHARGE + weight_fee(weight_g)
    base = 0 if subtotal >= FREE_SHIPPING_THRESHOLD else BASE_FEE
    return base + weight_fee(weight_g)


def delivery_days(pincode, express=False):
    """Metro pincodes: 2 days (1 with express). Other serviceable: 5 days
    (3 with express). Raises ValueError if not serviceable."""
    if not is_serviceable(pincode):
        raise ValueError(f"pincode {pincode} not serviceable")
    metro = pincode.startswith(METRO_PREFIXES)
    if express:
        return 1 if metro else 3
    return 2 if metro else 5
