"""Ways to split an amount between people. Every function returns a dict
name -> paise whose values sum exactly to the amount."""


def _check_people(people):
    if not people:
        raise ValueError("need at least one person")
    if len(set(people)) != len(people):
        raise ValueError("duplicate person")


def split_equal(amount, people):
    """Split evenly. Leftover paise go one each to the first people in order."""
    _check_people(people)
    if amount < 0:
        raise ValueError("amount must be non-negative")
    base, extra = divmod(amount, len(people))
    return {p: base + (1 if i < extra else 0) for i, p in enumerate(people)}


def split_exact(amount, parts):
    """Use the given exact parts; they must add up to the amount."""
    if sum(parts.values()) != amount:
        raise ValueError(f"parts add up to {sum(parts.values())}, expected {amount}")
    if any(v < 0 for v in parts.values()):
        raise ValueError("parts must be non-negative")
    return dict(parts)


def split_shares(amount, shares):
    """Split by integer shares (e.g. {"a": 2, "b": 1}).

    Each person gets floor(amount * share / total); the leftover paise go to
    the people with the largest fractional remainder, ties broken by name.
    """
    total = sum(shares.values())
    if total <= 0:
        raise ValueError("total shares must be positive")
    if any(s < 0 for s in shares.values()):
        raise ValueError("shares must be non-negative")
    out, rema = {}, []
    for name, s in shares.items():
        q, r = divmod(amount * s, total)
        out[name] = q
        rema.append((-r, name))
    leftover = amount - sum(out.values())
    for _, name in sorted(rema)[:leftover]:
        out[name] += 1
    return out


def split_percent(amount, percents):
    """Split by percentages that must sum to exactly 100."""
    if sum(percents.values()) != 100:
        raise ValueError("percentages must add up to 100")
    return split_shares(amount, percents)
