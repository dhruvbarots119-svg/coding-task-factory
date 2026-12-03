"""GST calculation (simplified Indian GST)."""

from .money import percent_of

GST_RATES = {
    "books": 0,
    "grocery": 5,
    "apparel": 12,
    "electronics": 18,
    "general": 18,
    "luxury": 28,
}


def gst_for_category(category):
    """GST percent for a category. Unknown categories use the general rate."""
    return GST_RATES.get(category, GST_RATES["general"])


def apparel_rate(unit_price):
    """Apparel up to ₹1,000 per unit is taxed at 5%, above that at 12%."""
    return 5 if unit_price <= 100000 else 12


def line_tax(line):
    """Tax for one cart line in paise."""
    if line.product.category == "apparel":
        rate = apparel_rate(line.product.price)
    else:
        rate = gst_for_category(line.product.category)
    return percent_of(line.subtotal, rate)


def cart_tax(cart):
    """Total GST for the cart, summed line by line."""
    return sum(line_tax(l) for l in cart.lines())


def split_gst(tax_paise, intra_state):
    """Split tax into components.

    Intra-state sales split equally into CGST and SGST (any odd paisa goes to
    CGST). Inter-state sales are all IGST.
    Returns a dict with keys 'cgst', 'sgst', 'igst'.
    """
    if intra_state:
        sgst = tax_paise // 2
        cgst = tax_paise - sgst
        return {"cgst": cgst, "sgst": sgst, "igst": 0}
    return {"cgst": 0, "sgst": 0, "igst": tax_paise}
