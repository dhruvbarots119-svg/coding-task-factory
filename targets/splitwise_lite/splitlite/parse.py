"""Parse quick-add expense strings like  "250.50 dinner @asha @ravi #food"."""

import re

AMOUNT_RE = re.compile(r"^(?:₹|rs\.?|inr)?\s*(\d{1,7}(?:,\d{3})*|\d+)(?:\.(\d{1,2}))?$", re.I)


def parse_amount(text):
    """Parse a rupee amount into paise.

    Accepts an optional ₹ / Rs / Rs. / INR prefix, thousands commas and up to
    two decimals: "₹1,250.5" -> 125050. Raises ValueError otherwise.
    """
    m = AMOUNT_RE.match(text.strip())
    if not m:
        raise ValueError(f"not an amount: {text!r}")
    rupees = int(m.group(1).replace(",", ""))
    frac = (m.group(2) or "0").ljust(2, "0")
    return rupees * 100 + int(frac)


def parse_expense(line, payer):
    """Parse '<amount> <description words> [@person ...] [#tag ...]'.

    Mentions become the people sharing the expense (lowercased, de-duplicated,
    in order). If nobody is mentioned the payer shares it alone. The payer is
    always included in the split. Returns a dict with keys amount,
    description, people, tags.
    """
    tokens = line.split()
    if not tokens:
        raise ValueError("empty line")
    amount = parse_amount(tokens[0])
    words, people, tags = [], [], []
    for tok in tokens[1:]:
        if tok.startswith("@") and len(tok) > 1:
            name = tok[1:].lower()
            if name not in people:
                people.append(name)
        elif tok.startswith("#") and len(tok) > 1:
            tags.append(tok[1:].lower())
        else:
            words.append(tok)
    payer = payer.lower()
    if payer not in people:
        people.insert(0, payer)
    if not words:
        raise ValueError("missing description")
    return {"amount": amount, "description": " ".join(words), "people": people,
            "tags": tags}
