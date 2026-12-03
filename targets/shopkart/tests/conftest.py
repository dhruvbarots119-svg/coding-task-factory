import pytest

from shopkart import Cart, Catalog, Inventory, Product


@pytest.fixture
def products():
    return {
        "pen": Product("PEN", "Blue Gel Pen", 2500, "general", 20, ("stationery", "ink")),
        "book": Product("BOOK", "Python Basics", 49900, "books", 400, ("programming",)),
        "tee": Product("TEE", "Cotton T-Shirt", 79900, "apparel", 250, ("cotton", "summer")),
        "jacket": Product("JKT", "Leather Jacket", 549900, "apparel", 1800, ("winter",)),
        "phone": Product("PHN", "Smart Phone", 1599900, "electronics", 300, ("mobile",)),
        "rice": Product("RICE", "Basmati Rice 5kg", 89900, "grocery", 5000, ("food",)),
        "watch": Product("WTC", "Gold Watch", 2499900, "luxury", 150, ("gift",)),
    }


@pytest.fixture
def catalog(products):
    return Catalog(products.values())


@pytest.fixture
def cart():
    return Cart()


@pytest.fixture
def inventory():
    return Inventory({"PEN": 100, "BOOK": 10, "TEE": 5, "JKT": 2, "PHN": 3, "RICE": 20, "WTC": 1})
