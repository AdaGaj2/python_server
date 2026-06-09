from flask import Flask, jsonify, render_template
import ctypes
import logging
import os
import shutil
import subprocess
import threading
import webbrowser
from logging.handlers import RotatingFileHandler
from pathlib import Path
from ctypes import wintypes

import config
from plc import PLCClient


def _configure_logging() -> None:
    log_level = getattr(logging, str(getattr(config, "LOG_LEVEL", "INFO")).upper(), logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")

    root = logging.getLogger()
    root.setLevel(log_level)
    for handler in list(root.handlers):
        root.removeHandler(handler)
        try:
            handler.close()
        except Exception:
            pass

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    root.addHandler(stream_handler)

    log_dir = Path(getattr(config, "LOG_DIR", "logs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / getattr(config, "LOG_FILE", "app.log")
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=int(getattr(config, "LOG_MAX_BYTES", 2_000_000)),
        backupCount=int(getattr(config, "LOG_BACKUP_COUNT", 3)),
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)


_configure_logging()

app = Flask(__name__)
plc = PLCClient()
_browser_process: subprocess.Popen | None = None
_browser_profile_dir: str = ""
_browser_exe_name: str = ""


def _list_monitors() -> list[tuple[int, int, int, int, bool]]:
    """Return [(x, y, width, height, is_primary), ...] for Windows displays."""
    if not hasattr(ctypes, "windll"):
        return []

    user32 = ctypes.windll.user32
    primary_flag = 1

    class MONITORINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", wintypes.RECT),
            ("rcWork", wintypes.RECT),
            ("dwFlags", wintypes.DWORD),
        ]

    monitor_list = []

    monitor_enum_proc = ctypes.WINFUNCTYPE(
        ctypes.c_int,
        wintypes.HMONITOR,
        wintypes.HDC,
        ctypes.POINTER(wintypes.RECT),
        wintypes.LPARAM,
    )

    def _callback(hmonitor, _hdc, _rect, _lparam):
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetMonitorInfoW(hmonitor, ctypes.byref(info)):
            monitor_list.append(info)
        return 1

    user32.EnumDisplayMonitors(0, 0, monitor_enum_proc(_callback), 0)

    result = []
    for monitor in monitor_list:
        left = monitor.rcMonitor.left
        top = monitor.rcMonitor.top
        width = monitor.rcMonitor.right - monitor.rcMonitor.left
        height = monitor.rcMonitor.bottom - monitor.rcMonitor.top
        is_primary = (monitor.dwFlags & primary_flag) != 0
        result.append((left, top, width, height, is_primary))
    return result


def _get_target_monitor_geometry() -> tuple[int, int, int, int] | None:
    monitors = _list_monitors()
    if not monitors:
        return None

    for i, (x, y, width, height, is_primary) in enumerate(monitors, start=1):
        logging.info(
            "Detected monitor %s: (%s,%s) %sx%s primary=%s",
            i,
            x,
            y,
            width,
            height,
            is_primary,
        )

    target_index = int(getattr(config, "TARGET_MONITOR_INDEX", 2))
    if target_index < 1:
        target_index = 1

    if target_index <= len(monitors):
        x, y, width, height, _is_primary = monitors[target_index - 1]
        logging.info("Targeting monitor index %s at (%s,%s) %sx%s", target_index, x, y, width, height)
        return (x, y, width, height)

    # Fallback to primary if requested index does not exist.
    for x, y, width, height, is_primary in monitors:
        if is_primary:
            logging.warning("Requested monitor index %s not found; falling back to primary", target_index)
            return (x, y, width, height)

    x, y, width, height, _is_primary = monitors[0]
    return (x, y, width, height)


def _find_chromium_browser() -> tuple[str | None, str | None]:
    """Return (executable_path, display_name) for a Chromium-family browser."""
    if config.BROWSER_EXECUTABLE and os.path.isfile(config.BROWSER_EXECUTABLE):
        return config.BROWSER_EXECUTABLE, "configured"

    # First try PATH.
    for browser_name in ("msedge", "chrome", "brave", "chromium"):
        browser_path = shutil.which(browser_name)
        if browser_path:
            return browser_path, browser_name

    # Then try common install locations on Windows.
    candidates = [
        (r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", "msedge"),
        (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "msedge"),
        (r"C:\Program Files\Google\Chrome\Application\chrome.exe", "chrome"),
        (r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe", "chrome"),
        (r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe", "brave"),
        (r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe", "brave"),
    ]
    for candidate_path, name in candidates:
        if os.path.isfile(candidate_path):
            return candidate_path, name

    return None, None


def _open_dashboard_window(url: str) -> None:
    """Open dashboard on the configured monitor when available."""
    if not config.AUTO_OPEN_DASHBOARD:
        return

    geometry = _get_target_monitor_geometry()
    browser_path, browser_name = _find_chromium_browser()

    if browser_path:
        global _browser_process, _browser_profile_dir, _browser_exe_name
        args = [browser_path, "--new-window"]
        if config.AUTO_OPEN_FULLSCREEN:
            if getattr(config, "FULLSCREEN_MODE", "fullscreen") == "kiosk":
                args.append("--kiosk")
                # Edge-specific kiosk hint to force fullscreen experience.
                if (browser_name or "").lower() in {"msedge", "configured"}:
                    args.append("--edge-kiosk-type=fullscreen")
            else:
                args.append("--start-fullscreen")

            profile_dir = getattr(config, "KIOSK_PROFILE_DIR", "").strip()
            if not profile_dir:
                local_appdata = os.environ.get("LOCALAPPDATA", str(Path.home()))
                profile_dir = str(Path(local_appdata) / "python_server_kiosk_profile")
            Path(profile_dir).mkdir(parents=True, exist_ok=True)
            _browser_profile_dir = profile_dir
            _browser_exe_name = Path(browser_path).name
            args.extend([
                f"--user-data-dir={profile_dir}",
                "--no-first-run",
                "--no-default-browser-check",
            ])

        if geometry:
            x, y, width, height = geometry
            args.extend([
                f"--window-position={x},{y}",
                f"--window-size={width},{height}",
            ])
        args.append(url)

        logging.info("Browser launch command: %s", " ".join(args))
        _browser_process = subprocess.Popen(args)
        if geometry:
            logging.info("Opened dashboard on configured display via %s", browser_name)
        else:
            logging.warning("No monitor geometry detected; opened dashboard via %s", browser_name)
        return

    # Final fallback to the default browser without monitor placement.
    webbrowser.open(url)
    logging.warning("Chromium browser not found; opened dashboard in default browser without monitor placement")


def _close_dashboard_window() -> None:
    """Close browser process launched by this app."""
    if not getattr(config, "CLOSE_BROWSER_ON_SERVER_EXIT", True):
        return

    global _browser_process
    if _browser_process is None:
        # Browser parent PID may be gone already; still try profile-based cleanup.
        if os.name == "nt" and _browser_profile_dir and _browser_exe_name:
            _close_browser_by_profile(_browser_exe_name, _browser_profile_dir)
        return

    if _browser_process.poll() is not None:
        _browser_process = None
        return

    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(_browser_process.pid), "/T", "/F"],
                check=False,
                capture_output=True,
                text=True,
            )
            # Also kill any remaining child browser processes tied to this kiosk profile.
            if _browser_profile_dir and _browser_exe_name:
                _close_browser_by_profile(_browser_exe_name, _browser_profile_dir)
        else:
            _browser_process.terminate()
        logging.info("Closed dashboard browser window")
    except Exception as exc:
        logging.warning("Could not close dashboard browser process: %s", exc)
    finally:
        _browser_process = None


def _close_browser_by_profile(exe_name: str, profile_dir: str) -> None:
    """Terminate browser processes that use the given --user-data-dir profile."""
    if os.name != "nt":
        return

    profile = str(Path(profile_dir))
    # PowerShell script: find only matching processes by executable name and command line profile argument.
    ps_script = (
        "$exe=$args[0]; $profile=$args[1]; "
        "Get-CimInstance Win32_Process "
        "| Where-Object { $_.Name -ieq $exe -and $_.CommandLine -like \"*--user-data-dir=$profile*\" } "
        "| ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
    )
    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            ps_script,
            exe_name,
            profile,
        ],
        check=False,
        capture_output=True,
        text=True,
    )


@app.route("/", methods=["GET"])
def index():
    return render_template(
        "index.html",
        tanks=config.TANKS,
        initial_status=plc.get_status(),
        poll_interval=config.POLL_INTERVAL_MS,
        max_points=config.MAX_POINTS,
        plc_ip=config.PLC_IP,
    )


@app.route("/api/data", methods=["GET"])
def api_data():
    levels = plc.read_levels()
    return jsonify({"status": plc.get_status(), "tanks": levels})


@app.route("/health", methods=["GET"])
def health():
    plc_status = plc.get_status()
    mode = plc_status.get("mode", "unknown")
    app_status = "ok" if mode in {"live", "mock"} else "degraded"
    return jsonify(
        {
            "app_status": app_status,
            "mode": mode,
            "last_read_time": plc_status.get("updated_at", 0.0),
            "plc_status": plc_status,
            "server": {
                "host": config.SERVER_HOST,
                "port": config.SERVER_PORT,
                "runtime": "waitress" if getattr(config, "USE_WAITRESS", True) else "flask-dev",
            },
        }
    )


def _run_http_server() -> None:
    if getattr(config, "USE_WAITRESS", True):
        try:
            from waitress import serve

            logging.info("Starting Waitress server on %s:%s", config.SERVER_HOST, config.SERVER_PORT)
            serve(app, host=config.SERVER_HOST, port=config.SERVER_PORT, threads=int(getattr(config, "WAITRESS_THREADS", 8)))
            return
        except Exception as exc:
            logging.warning("Waitress unavailable (%s), falling back to Flask dev server", exc)

    logging.info("Starting Flask development server on %s:%s", config.SERVER_HOST, config.SERVER_PORT)
    app.run(host=config.SERVER_HOST, port=config.SERVER_PORT, debug=False)


if __name__ == "__main__":
    dashboard_url = f"http://127.0.0.1:{config.SERVER_PORT}/"
    threading.Timer(config.BROWSER_OPEN_DELAY_S, _open_dashboard_window, args=(dashboard_url,)).start()
    try:
        _run_http_server()
    except KeyboardInterrupt:
        logging.info("Shutdown requested by user (Ctrl+C)")
    finally:
        _close_dashboard_window()
