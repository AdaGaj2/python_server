import importlib
import unittest
from unittest.mock import patch


class ServerApiTests(unittest.TestCase):
    def _load_server_module(self):
        # Avoid real PLC connect attempts during module import.
        with patch("plc.PLCClient._connect", lambda self: None):
            import server

            return importlib.reload(server)

    def test_api_data_contains_status_and_tanks(self):
        server = self._load_server_module()

        fake_status = {
            "mode": "live",
            "message": "Connected",
            "last_error": "",
            "updated_at": 123.0,
        }
        fake_tanks = [
            {
                "name": "Tank 1",
                "percent": 55.0,
                "volume_liters": 1100.0,
                "capacity_liters": 2000.0,
            }
        ]

        with patch.object(server.plc, "get_status", return_value=fake_status), patch.object(
            server.plc, "read_levels", return_value=fake_tanks
        ):
            response = server.app.test_client().get("/api/data")

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn("status", payload)
        self.assertIn("tanks", payload)
        self.assertEqual(payload["status"]["mode"], "live")
        self.assertEqual(payload["tanks"][0]["name"], "Tank 1")

    def test_health_endpoint_contains_runtime_and_status(self):
        server = self._load_server_module()

        fake_status = {
            "mode": "mock",
            "message": "Simulation mode active",
            "last_error": "",
            "updated_at": 321.0,
        }

        with patch.object(server.plc, "get_status", return_value=fake_status):
            response = server.app.test_client().get("/health")

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn("app_status", payload)
        self.assertIn("plc_status", payload)
        self.assertIn("server", payload)
        self.assertEqual(payload["plc_status"]["mode"], "mock")
        self.assertEqual(payload["mode"], "mock")


if __name__ == "__main__":
    unittest.main()
