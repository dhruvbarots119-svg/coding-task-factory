"""A group ledger of expenses and payments."""

from dataclasses import dataclass, field
from datetime import date


@dataclass
class Expense:
    description: str
    amount: int
    paid_by: str
    owed: dict                       # name -> paise this person consumed
    on: date = date(2026, 1, 1)
    category: str = "general"
    tags: tuple = field(default_factory=tuple)


class Ledger:
    def __init__(self, members=()):
        self.members = []
        self.expenses = []
        self.payments = []           # (from, to, amount)
        for m in members:
            self.add_member(m)

    def add_member(self, name):
        """Names are stored lowercase and must be unique."""
        name = name.strip().lower()
        if not name:
            raise ValueError("empty name")
        if name in self.members:
            raise ValueError(f"{name} already in group")
        self.members.append(name)

    def _require(self, name):
        if name not in self.members:
            raise KeyError(f"{name} is not a member")

    def add_expense(self, expense):
        """Record an expense. The payer and everyone owing must be members and
        the owed parts must sum to the amount."""
        self._require(expense.paid_by)
        for n in expense.owed:
            self._require(n)
        if sum(expense.owed.values()) != expense.amount:
            raise ValueError("owed parts do not add up to the amount")
        if expense.amount <= 0:
            raise ValueError("amount must be positive")
        self.expenses.append(expense)
        return expense

    def record_payment(self, payer, payee, amount):
        """`payer` pays `payee` back. Paying yourself is not allowed."""
        self._require(payer)
        self._require(payee)
        if payer == payee:
            raise ValueError("cannot pay yourself")
        if amount <= 0:
            raise ValueError("amount must be positive")
        self.payments.append((payer, payee, amount))

    def balances(self):
        """name -> net balance. Positive means the group owes this person."""
        bal = {m: 0 for m in self.members}
        for e in self.expenses:
            bal[e.paid_by] += e.amount
            for n, v in e.owed.items():
                bal[n] -= v
        for payer, payee, amt in self.payments:
            bal[payer] += amt
            bal[payee] -= amt
        return bal

    def total_spent(self, category=None, since=None, until=None):
        """Sum of expense amounts, optionally filtered by category and an
        inclusive date range."""
        total = 0
        for e in self.expenses:
            if category is not None and e.category != category:
                continue
            if since is not None and e.on < since:
                continue
            if until is not None and e.on > until:
                continue
            total += e.amount
        return total

    def spent_by_person(self):
        """name -> total paise this person consumed (their owed shares)."""
        out = {m: 0 for m in self.members}
        for e in self.expenses:
            for n, v in e.owed.items():
                out[n] += v
        return out

    def top_categories(self, k=3):
        """The k categories with the largest totals, as (category, total),
        sorted by total descending then name."""
        totals = {}
        for e in self.expenses:
            totals[e.category] = totals.get(e.category, 0) + e.amount
        return sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))[:k]

    def search(self, text):
        """Expenses whose description or tags contain `text`, case-insensitive,
        newest first."""
        t = text.lower()
        hits = [e for e in self.expenses
                if t in e.description.lower() or any(t in g.lower() for g in e.tags)]
        return sorted(hits, key=lambda e: e.on, reverse=True)
