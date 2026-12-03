"""Money helpers. All amounts are integers in paise (1 rupee = 100 paise)."""

from decimal import Decimal, ROUND_HALF_UP


def to_paise(rupees):
    """Convert a rupee amount (int, float, str or Decimal) to integer paise.

    Rounds half up to the nearest paisa: to_paise("10.005") == 1001.
    Raises ValueError for negative amounts.
    """
    value = Decimal(str(rupees))
    if value < 0:
        raise ValueError("amount cannot be negative")
    return int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def from_paise(paise):
    """Convert integer paise to a Decimal rupee amount with two places."""
    return (Decimal(paise) / 100).quantize(Decimal("0.01"))


def round_half_up(paise_float):
    """Round a fractional paise value to an int, halves away from zero."""
    return int(Decimal(str(paise_float)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def format_inr(paise):
    """Format paise as Indian rupees with Indian digit grouping.

    format_inr(12345678) == "₹1,23,456.78"; negative values get a leading minus.
    """
    sign = "-" if paise < 0 else ""
    paise = abs(paise)
    rupees, rem = divmod(paise, 100)
    digits = str(rupees)
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        digits = ",".join(groups) + "," + tail
    return f"{sign}₹{digits}.{rem:02d}"


def percent_of(paise, percent):
    """Return `percent` % of `paise`, rounded half up to whole paise."""
    return round_half_up(paise * percent / 100)


def allocate(total, weights):
    """Split `total` paise across `weights` proportionally.

    The parts always sum exactly to `total`; leftover paise go to the
    largest remainders first (ties to the earlier index).
    """
    if not weights:
        return []
    weight_sum = sum(weights)
    if weight_sum == 0:
        raise ValueError("weights must not all be zero")
    raw = [total * w / weight_sum for w in weights]
    parts = [int(r) for r in raw]
    leftover = total - sum(parts)
    order = sorted(range(len(weights)), key=lambda i: (-(raw[i] - parts[i]), i))
    for i in order[:leftover]:
        parts[i] += 1
    return parts
