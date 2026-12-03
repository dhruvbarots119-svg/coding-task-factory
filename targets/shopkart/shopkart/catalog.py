"""Product catalog."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    price: int                 # paise, inclusive of nothing (pre-tax)
    category: str = "general"
    weight_g: int = 500
    tags: tuple = field(default_factory=tuple)

    def is_heavy(self):
        """A product is heavy when it weighs 5 kg or more."""
        return self.weight_g >= 5000


class Catalog:
    def __init__(self, products=()):
        self._items = {}
        for p in products:
            self.add(p)

    def add(self, product):
        """Add a product. Raises ValueError if the SKU already exists or the
        price is not a positive integer."""
        if product.sku in self._items:
            raise ValueError(f"duplicate sku {product.sku}")
        if not isinstance(product.price, int) or product.price <= 0:
            raise ValueError("price must be a positive integer number of paise")
        self._items[product.sku] = product

    def get(self, sku):
        """Return the product for `sku` or raise KeyError."""
        try:
            return self._items[sku]
        except KeyError:
            raise KeyError(f"unknown sku {sku}") from None

    def __len__(self):
        return len(self._items)

    def search(self, query, category=None):
        """Case-insensitive search on name and tags.

        Every word in `query` must appear in the name or in a tag. Results are
        sorted by price ascending, then by name.
        """
        words = [w.lower() for w in query.split() if w]
        out = []
        for p in self._items.values():
            if category and p.category != category:
                continue
            hay = [p.name.lower(), *[t.lower() for t in p.tags]]
            if all(any(w in h for h in hay) for w in words):
                out.append(p)
        return sorted(out, key=lambda p: (p.price, p.name))

    def price_range(self, category=None):
        """Return (min_price, max_price) for the category, or None if empty."""
        prices = [p.price for p in self._items.values()
                  if category is None or p.category == category]
        if not prices:
            return None
        return min(prices), max(prices)

    def categories(self):
        """Sorted list of distinct categories with their product counts."""
        counts = {}
        for p in self._items.values():
            counts[p.category] = counts.get(p.category, 0) + 1
        return sorted(counts.items())
