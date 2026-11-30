import tempfile
import unittest
from pathlib import Path

from web import create_app


class TestWarehouseWebApp(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        database = Path(self.temporary_directory.name) / "warehouse.db"
        self.app = create_app(str(database))
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        self.temporary_directory.cleanup()

    def create_warehouse(self, name, capacity):
        return self.client.post(
            "/warehouses",
            data={"name": name, "capacity": capacity},
            follow_redirects=True,
        )

    def test_create_warehouses_and_list_by_capacity(self):
        self.create_warehouse("Large", "20")
        self.create_warehouse("Small", "5")

        response = self.client.get("/")
        self.assertLess(response.data.index(b"Small"), response.data.index(b"Large"))
        self.assertIn(b"Capacity: 5.0", response.data)
        self.assertIn(b"Capacity: 20.0", response.data)

    def test_add_item_within_capacity_and_remove_it(self):
        self.create_warehouse("Main", "10")

        response = self.client.post(
            "/warehouses/1/items",
            data={"name": "Box", "weight": "4"},
            follow_redirects=True,
        )
        self.assertIn(b"Box (4.0)", response.data)
        self.assertIn(b"remaining: 6.0", response.data)

        response = self.client.post("/items/1/delete", follow_redirects=True)
        self.assertNotIn(b"Box (4.0)", response.data)
        self.assertIn(b"remaining: 10.0", response.data)

    def test_item_over_capacity_is_rejected(self):
        self.create_warehouse("Small", "5")

        response = self.client.post(
            "/warehouses/1/items",
            data={"name": "Heavy box", "weight": "6"},
            follow_redirects=True,
        )
        self.assertIn(b"too heavy", response.data)
        self.assertNotIn(b"Heavy box", response.data)

    def test_invalid_warehouse_and_item_values_are_rejected(self):
        response = self.create_warehouse("", "-2")
        self.assertIn(b"valid non-negative capacity", response.data)
        self.create_warehouse("Main", "10")

        response = self.client.post(
            "/warehouses/1/items",
            data={"name": "Invalid", "weight": "nan"},
            follow_redirects=True,
        )
        self.assertIn(b"valid positive weight", response.data)
        self.assertNotIn(b"Invalid", response.data)

    def test_missing_warehouse_returns_not_found(self):
        response = self.client.post(
            "/warehouses/99/items", data={"name": "Box", "weight": "1"}
        )
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
