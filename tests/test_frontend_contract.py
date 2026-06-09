import importlib
import unittest
from unittest.mock import patch

import config


class FrontendContractTests(unittest.TestCase):
    def _load_server_module(self):
        # Avoid real PLC connect attempts during module import.
        with patch("plc.PLCClient._connect", lambda self: None):
            import server

            return importlib.reload(server)

    def test_index_contains_all_tank_sections(self):
        server = self._load_server_module()

        fake_status = {
            "mode": "mock",
            "message": "Simulation mode active",
            "last_error": "",
            "updated_at": 123.0,
        }

        with patch.object(server.plc, "get_status", return_value=fake_status):
            response = server.app.test_client().get("/")

        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)

        for i, tank in enumerate(config.TANKS):
            self.assertIn(tank["name"], html)
            self.assertIn(f"chart-{i}", html)
            self.assertIn(f"tank-fill-{i}", html)
            self.assertIn(f"percent-value-{i}", html)
            self.assertIn(f"volume-value-{i}", html)

    def test_api_tank_count_matches_config(self):
        server = self._load_server_module()

        fake_status = {
            "mode": "live",
            "message": "Connected",
            "last_error": "",
            "updated_at": 456.0,
        }
        fake_tanks = [
            {
                "name": tank["name"],
                "percent": 50.0,
                "volume_liters": float(tank["capacity_liters"]) / 2.0,
                "capacity_liters": float(tank["capacity_liters"]),
            }
            for tank in config.TANKS
        ]

        with patch.object(server.plc, "get_status", return_value=fake_status), patch.object(
            server.plc, "read_levels", return_value=fake_tanks
        ):
            response = server.app.test_client().get("/api/data")

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(len(payload["tanks"]), len(config.TANKS))


if __name__ == "__main__":
    unittest.main()
