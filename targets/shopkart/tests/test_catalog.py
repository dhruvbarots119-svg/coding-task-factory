import pytest

from shopkart import Catalog, Product


class TestProduct:
    def test_heavy_at_five_kg(self, products):
        assert products["rice"].is_heavy()

    def test_not_heavy(self, products):
        assert not products["pen"].is_heavy()

    def test_just_below_threshold(self):
        assert not Product("X", "x", 100, weight_g=4999).is_heavy()


class TestCatalogAdd:
    def test_len(self, catalog):
        assert len(catalog) == 7

    def test_duplicate_sku(self, catalog, products):
        with pytest.raises(ValueError):
            catalog.add(products["pen"])

    def test_zero_price_rejected(self):
        with pytest.raises(ValueError):
            Catalog().add(Product("Z", "Zero", 0))

    def test_float_price_rejected(self):
        with pytest.raises(ValueError):
            Catalog().add(Product("F", "Float", 10.5))

    def test_get(self, catalog):
        assert catalog.get("PEN").name == "Blue Gel Pen"

    def test_get_unknown(self, catalog):
        with pytest.raises(KeyError):
            catalog.get("NOPE")


class TestSearch:
    def test_by_name(self, catalog):
        assert [p.sku for p in catalog.search("pen")] == ["PEN"]

    def test_case_insensitive(self, catalog):
        assert [p.sku for p in catalog.search("PYTHON")] == ["BOOK"]

    def test_by_tag(self, catalog):
        assert [p.sku for p in catalog.search("winter")] == ["JKT"]

    def test_all_words_must_match(self, catalog):
        assert catalog.search("cotton winter") == []

    def test_sorted_by_price(self, catalog):
        skus = [p.sku for p in catalog.search("")]
        assert skus == ["PEN", "BOOK", "TEE", "RICE", "JKT", "PHN", "WTC"]

    def test_category_filter(self, catalog):
        assert [p.sku for p in catalog.search("", category="apparel")] == ["TEE", "JKT"]

    def test_tie_broken_by_name(self):
        c = Catalog([Product("B", "Bravo", 100), Product("A", "Alpha", 100)])
        assert [p.sku for p in c.search("")] == ["A", "B"]


class TestRangesAndCategories:
    def test_price_range_all(self, catalog):
        assert catalog.price_range() == (2500, 2499900)

    def test_price_range_category(self, catalog):
        assert catalog.price_range("apparel") == (79900, 549900)

    def test_price_range_empty(self, catalog):
        assert catalog.price_range("toys") is None

    def test_categories(self, catalog):
        assert catalog.categories() == [("apparel", 2), ("books", 1), ("electronics", 1),
                                        ("general", 1), ("grocery", 1), ("luxury", 1)]
