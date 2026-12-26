import unittest

from src.config import load_config
from src.entities import ENTITIES
from src.silver import validate_rows


class TestPipeline(unittest.TestCase):
    def test_dev_and_prod_config_are_different(self):
        dev = load_config("dev")
        prod = load_config("prod")
        self.assertNotEqual(dev["incoming_path"], prod["incoming_path"])
        self.assertNotEqual(dev["database_path"], prod["database_path"])

    def test_eight_entities_configured(self):
        self.assertEqual(len(ENTITIES), 8)

    def test_missing_and_duplicate_rows_go_to_error(self):
        entity_config = {
            "entity": "sales",
            "business_key": "sale_id",
            "required_fields": ["sale_id", "vin"],
        }
        rows = [
            {"sale_id": "S1", "vin": "VIN1", "sale_date": "2026-01-01"},
            {"sale_id": "S1", "vin": "VIN1", "sale_date": "2026-01-01"},
            {"sale_id": "S2", "vin": "", "sale_date": "2026-01-01"},
        ]

        clean_rows, error_rows = validate_rows(rows, entity_config)

        self.assertEqual(len(clean_rows), 1)
        self.assertEqual(len(error_rows), 2)


if __name__ == "__main__":
    unittest.main()