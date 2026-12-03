"""Turn balances into the payments that settle the group."""


def simplify_debts(balances):
    """Greedy settlement: repeatedly match the largest debtor with the largest
    creditor. Returns a list of (from, to, amount). Ties are broken by name so
    the result is deterministic. Balances must sum to zero."""
    if sum(balances.values()) != 0:
        raise ValueError("balances do not sum to zero")
    debtors = {n: -b for n, b in balances.items() if b < 0}
    creditors = {n: b for n, b in balances.items() if b > 0}
    plan = []
    while debtors and creditors:
        d = max(debtors, key=lambda n: (debtors[n], [-ord(c) for c in n]))
        c = max(creditors, key=lambda n: (creditors[n], [-ord(ch) for ch in n]))
        amt = min(debtors[d], creditors[c])
        plan.append((d, c, amt))
        debtors[d] -= amt
        creditors[c] -= amt
        if debtors[d] == 0:
            del debtors[d]
        if creditors[c] == 0:
            del creditors[c]
    return plan


def settle_plan(ledger, min_amount=0):
    """Settlement plan for a ledger, dropping transfers below `min_amount`
    paise (those are considered rounding noise)."""
    return [p for p in simplify_debts(ledger.balances()) if p[2] >= min_amount]


def describe(plan, fmt=lambda p: f"₹{p // 100}.{p % 100:02d}"):
    """Human readable lines like 'bob pays alice ₹12.50'."""
    return [f"{a} pays {b} {fmt(amt)}" for a, b, amt in plan]
