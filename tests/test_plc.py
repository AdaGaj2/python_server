import unittest
from unittest.mock import patch

import config
import plc


class PLCClientTests(unittest.TestCase):
    def test_build_level_payload_clamps_values(self):
        with patch.object(plc, "SNAP7_AVAILABLE", False):
            client = plc.PLCClient()

        low = client._build_level_payload("Tank A", 1000.0, -20.0)
        high = client._build_level_payload("Tank A", 1000.0, 140.0)

        self.assertEqual(low["percent"], 0.0)
        self.assertEqual(low["volume_liters"], 0.0)
        self.assertEqual(high["percent"], 100.0)
        self.assertEqual(high["volume_liters"], 1000.0)

    def test_read_levels_mock_returns_expected_shape(self):
        with patch.object(plc, "SNAP7_AVAILABLE", False):
            client = plc.PLCClient()

        payload = client.read_levels()

        self.assertEqual(len(payload), len(config.TANKS))
        for item in payload:
            self.assertIn("name", item)
            self.assertIn("percent", item)
            self.assertIn("volume_liters", item)
            self.assertIn("capacity_liters", item)
            self.assertGreaterEqual(item["percent"], 0.0)
            self.assertLessEqual(item["percent"], 100.0)
            self.assertGreaterEqual(item["volume_liters"], 0.0)
            self.assertLessEqual(item["volume_liters"], item["capacity_liters"])

    def test_status_is_mock_when_snap7_missing(self):
        with patch.object(plc, "SNAP7_AVAILABLE", False):
            client = plc.PLCClient()

        status = client.get_status()
        self.assertEqual(status["mode"], "mock")
        self.assertIn("simulation mode", status["message"].lower())

    def test_read_levels_real_failure_sets_error_and_falls_back(self):
        with patch.object(plc, "SNAP7_AVAILABLE", False):
            client = plc.PLCClient()

        client._connected = True
        with patch.object(client, "_read_single_level_real", side_effect=RuntimeError("forced failure")):
            payload = client._read_levels_real()

        status = client.get_status()
        self.assertEqual(status["mode"], "error")
        self.assertIn("forced failure", status["last_error"])
        self.assertEqual(len(payload), len(config.TANKS))


if __name__ == "__main__":
    unittest.main()
