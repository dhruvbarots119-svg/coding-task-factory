"""Monthly category budgets with alerts."""


def month_key(d):
    """'YYYY-MM' for a date."""
    return f"{d.year:04d}-{d.month:02d}"


class Budget:
    WARN_AT = 80          # percent

    def __init__(self, limits):
        """`limits` maps category -> monthly limit in paise (positive)."""
        for cat, lim in limits.items():
            if lim <= 0:
                raise ValueError(f"limit for {cat} must be positive")
        self.limits = dict(limits)

    def spent(self, ledger, category, month):
        return sum(e.amount for e in ledger.expenses
                   if e.category == category and month_key(e.on) == month)

    def status(self, ledger, category, month):
        """'ok' below WARN_AT % of the limit, 'warning' from WARN_AT % up to
        and including 100 %, 'over' above the limit, 'untracked' if the
        category has no limit."""
        if category not in self.limits:
            return "untracked"
        pct = self.spent(ledger, category, month) * 100 / self.limits[category]
        if pct > 100:
            return "over"
        if pct >= self.WARN_AT:
            return "warning"
        return "ok"

    def remaining(self, ledger, category, month):
        """Limit minus spent, never below zero."""
        return max(0, self.limits[category] - self.spent(ledger, category, month))

    def alerts(self, ledger, month):
        """Sorted list of (category, status) for categories not 'ok'."""
        out = []
        for cat in sorted(self.limits):
            st = self.status(ledger, cat, month)
            if st != "ok":
                out.append((cat, st))
        return out
