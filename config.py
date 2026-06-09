PLC_IP = "192.168.0.1"   # <-- set your PLC IP here
PLC_RACK = 0
PLC_SLOT = 1

SERVER_HOST = "0.0.0.0"
SERVER_PORT = 5000

# Prefer Waitress for client deployments; falls back to Flask dev server if unavailable.
USE_WAITRESS = True
WAITRESS_THREADS = 8

# File logging for client diagnostics.
LOG_DIR = "logs"
LOG_FILE = "app.log"
LOG_LEVEL = "INFO"
LOG_MAX_BYTES = 2_000_000
LOG_BACKUP_COUNT = 3

# Automatically open the dashboard when the server starts.
AUTO_OPEN_DASHBOARD = True
BROWSER_OPEN_DELAY_S = 1.5

# Optional absolute path to a Chromium-based browser executable.
# Example: r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
BROWSER_EXECUTABLE = ""

# Open dashboard in fullscreen kiosk mode.
AUTO_OPEN_FULLSCREEN = True

# 1-based monitor index to use for auto-open (2 means second display).
TARGET_MONITOR_INDEX = 2

# Fullscreen mode:
# - "fullscreen": uses --start-fullscreen (usually honors window position better)
# - "kiosk": uses --kiosk
FULLSCREEN_MODE = "kiosk"

# Use a dedicated browser profile directory when launching kiosk/fullscreen.
# This helps prevent existing browser session state from overriding fullscreen flags.
# Empty value uses a default folder under LOCALAPPDATA.
KIOSK_PROFILE_DIR = ""

# Close the browser window started by this app when server exits (Ctrl+C).
CLOSE_BROWSER_ON_SERVER_EXIT = True

POLL_INTERVAL_MS = 1000  # frontend polling interval in milliseconds

# Tank settings shown on the dashboard.
# Each tank has its own capacity and PLC level signal.
# Level signal type:
# - "word": reads a 16-bit value and maps raw_min..raw_max to 0..100%
# - "bit": reads one bit and maps to 0% or 100%
TANKS = [
    {
        "name": "Tank 1",
        "capacity_liters": 2000.0,
        "level_signal": {
            "area": "I",
            "byte": 0,
            "type": "word",
            "raw_min": 0,
            "raw_max": 27648,
            "signed": False,
        },
    },
    {
        "name": "Tank 2",
        "capacity_liters": 1500.0,
        "level_signal": {
            "area": "I",
            "byte": 2,
            "type": "word",
            "raw_min": 0,
            "raw_max": 27648,
            "signed": False,
        },
    },
    {
        "name": "Tank 3",
        "capacity_liters": 1800.0,
        "level_signal": {
            "area": "I",
            "byte": 4,
            "type": "word",
            "raw_min": 0,
            "raw_max": 27648,
            "signed": False,
        },
    },
    {
        "name": "Tank 4",
        "capacity_liters": 2200.0,
        "level_signal": {
            "area": "I",
            "byte": 6,
            "type": "word",
            "raw_min": 0,
            "raw_max": 27648,
            "signed": False,
        },
    },
    {
        "name": "Tank 5",
        "capacity_liters": 1300.0,
        "level_signal": {
            "area": "I",
            "byte": 8,
            "type": "word",
            "raw_min": 0,
            "raw_max": 27648,
            "signed": False,
        },
    },
    {
        "name": "Tank 6",
        "capacity_liters": 2600.0,
        "level_signal": {
            "area": "I",
            "byte": 10,
            "type": "word",
            "raw_min": 0,
            "raw_max": 27648,
            "signed": False,
        },
    },
]

MAX_POINTS = 60  # number of data points to show on chart
