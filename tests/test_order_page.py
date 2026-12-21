"""Exercise the paged CRM query with an in-memory copy of the original schema."""
import json
import sqlite3
import sys
import unittest
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import server

class OrderPageTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(server.SCHEMA)
        for index in range(30):
            self.db.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                f"SH-{index:010X}", index, "2027-02-01", 2, "intro",
                "synthetic@example.invalid", "test-customer", "官网",
                "海口公司" if index > 0 else "待确认", int(index > 0), "新询单", "THB", None,
            ))
        self.db.execute("INSERT INTO payments VALUES(?,?,?,?,?,?,?,?)",
            ("p1", "SH-000000001D", "2027-01-01", "订金", 5000, "现金", "海口公司", "内部备注"))
        self.db.commit()

    def query(self, role, **filters):
        with self.db:
            code, response, _ = server.order_page(self.db, {"QUERY_STRING": urlencode(filters)}, role)
        self.assertEqual(code, 200)
        return json.loads(response)

    def test_pagination_and_search(self):
        first = self.query("admin")
        second = self.query("admin", page=2)
        self.assertEqual((first["total"], first["pages"], len(first["orders"])), (30, 2, 24))
        self.assertEqual(len(second["orders"]), 6)
        self.assertEqual(self.query("operator", q="SH-0000000000")["total"], 1)
        self.assertEqual(self.query("operator", month="2027-03")["total"], 0)

    def test_finance_masking_preserves_scope_and_payment_amount(self):
        data = self.query("finance")
        self.assertEqual(data["total"], 29)
        record = data["orders"][0]
        self.assertNotIn("contact", record)
        self.assertNotIn("client", record)
        self.assertNotIn("proof", record["payments"][0])
        self.assertEqual(record["payments"][0]["cents"], 5000)
        self.assertEqual(self.query("finance", q="test-customer")["total"], 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)

