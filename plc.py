"""
PLC communication wrapper for Siemens S7-1214C using python-snap7.
Falls back to mock/simulation mode when the PLC is unreachable.
"""
import math
import time
import threading
import logging

try:
    import snap7
    from snap7.util import get_bool
    SNAP7_AVAILABLE = True
except ImportError:
    SNAP7_AVAILABLE = False

import config

logger = logging.getLogger(__name__)

_AREA_MAP = {
    "I": snap7.Area.PE if SNAP7_AVAILABLE else None,
    "Q": snap7.Area.PA if SNAP7_AVAILABLE else None,
    "M": snap7.Area.MK if SNAP7_AVAILABLE else None,
}


class PLCClient:
    def __init__(self):
        self._client = None
        self._connected = False
        self._lock = threading.Lock()
        self._mock_start = time.time()
        self._status = {
            "mode": "starting",
            "message": "Initializing PLC client",
            "last_error": "",
            "updated_at": 0.0,
        }
        self._connect()

    def _set_status(self, mode: str, message: str, last_error: str = "") -> None:
        self._status = {
            "mode": mode,
            "message": message,
            "last_error": last_error,
            "updated_at": time.time(),
        }

    def _connect(self):
        if not SNAP7_AVAILABLE:
            self._set_status("mock", "python-snap7 not installed; using simulation mode")
            logger.warning("python-snap7 not available — running in mock mode.")
            return
        try:
            client = snap7.client.Client()
            client.connect(config.PLC_IP, config.PLC_RACK, config.PLC_SLOT)
            self._client = client
            self._connected = True
            self._set_status("live", f"Connected to PLC at {config.PLC_IP}")
            logger.info("Connected to PLC at %s", config.PLC_IP)
        except Exception as exc:
            self._set_status("mock", "PLC unreachable; using simulation mode", str(exc))
            logger.warning("Could not connect to PLC (%s) — running in mock mode.", exc)

    def read_levels(self) -> list[dict]:
        """Return liquid level payload for all configured tanks."""
        with self._lock:
            if self._connected and self._client:
                return self._read_levels_real()
            return self._read_levels_mock()

    def _build_level_payload(self, tank_name: str, capacity_liters: float, percent: float) -> dict:
        percent = max(0.0, min(100.0, percent))
        volume_liters = (percent / 100.0) * capacity_liters
        return {
            "name": tank_name,
            "percent": round(percent, 2),
            "volume_liters": round(volume_liters, 2),
            "capacity_liters": round(capacity_liters, 2),
        }

    def _read_single_level_real(self, tank: dict) -> dict:
        sig = tank["level_signal"]
        tank_name = tank["name"]
        capacity_liters = float(tank["capacity_liters"])
        try:
            area = _AREA_MAP[sig["area"]]
            byte_index = sig["byte"]
            signal_type = sig.get("type", "word")

            if signal_type == "bit":
                data = self._client.read_area(area, 0, byte_index, 1)
                bit_value = get_bool(data, 0, sig["bit"])
                return self._build_level_payload(tank_name, capacity_liters, 100.0 if bit_value else 0.0)

            # Default to 16-bit analog word.
            data = self._client.read_area(area, 0, byte_index, 2)
            raw_value = int.from_bytes(data, byteorder="big", signed=sig.get("signed", False))
            raw_min = float(sig.get("raw_min", 0))
            raw_max = float(sig.get("raw_max", 27648))
            span = raw_max - raw_min
            if span <= 0:
                percent = 0.0
            else:
                percent = ((raw_value - raw_min) / span) * 100.0
            return self._build_level_payload(tank_name, capacity_liters, percent)
        except Exception:
            logger.exception("Read error for level signal (%s)", tank_name)
            raise

    def _read_levels_real(self) -> list[dict]:
        try:
            levels = [self._read_single_level_real(tank) for tank in config.TANKS]
            self._set_status("live", f"Live PLC data from {config.PLC_IP}")
            return levels
        except Exception as exc:
            self._connected = False
            self._set_status("error", "PLC read failed; switched to simulation mode", str(exc))
            return self._read_levels_mock()

    def _read_levels_mock(self) -> list[dict]:
        """Generate fake level data between 0% and 100% for simulation mode."""
        t = time.time() - self._mock_start
        payload = []
        for i, tank in enumerate(config.TANKS):
            phase = i * (math.pi / 3)
            percent = (math.sin((0.2 + i * 0.04) * t + phase) + 1.0) * 50.0
            payload.append(
                self._build_level_payload(
                    tank_name=tank["name"],
                    capacity_liters=float(tank["capacity_liters"]),
                    percent=percent,
                )
            )
        if self._status["mode"] == "starting":
            self._set_status("mock", "Simulation mode active")
        return payload

    def get_status(self) -> dict:
        return dict(self._status)

    @property
    def is_mock(self) -> bool:
        return not self._connected
