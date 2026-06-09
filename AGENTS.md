# AGENTS

## Project Overview
- Flask app that monitors Siemens S7-1214C signals and renders a live dashboard.
- If python-snap7 is missing or PLC is unreachable, reads automatically fall back to mock data.

## Key Files
- `server.py`: Flask routes and app entrypoint.
- `plc.py`: PLC client, real/mock read behavior, thread-safe read path.
- `config.py`: PLC address, polling rate, variable definitions.
- `templates/index.html`: Dashboard UI and polling logic.
- `requirements.txt`: Python dependencies.

## Setup And Run
1. Install dependencies: `pip install -r requirements.txt`
2. Set PLC target in `config.py` (`PLC_IP`, `PLC_RACK`, `PLC_SLOT`).
3. Start server: `python server.py`
4. Open `http://localhost:5000`

## Architecture Notes
- `GET /` renders `templates/index.html` with variables, polling interval, point limit, mock/live flag, and PLC IP.
- `GET /api/data` returns `{label: 0|1}` from `PLCClient.read_variables()`.
- `PLCClient` read behavior:
  - Real mode when snap7 is available and connect succeeds.
  - Mock mode when connect fails, snap7 is unavailable, or a read error occurs.

## Common Change Workflows
- Add/remove monitored signals: edit `config.py` -> `VARIABLES`.
- Change dashboard refresh cadence: edit `config.py` -> `POLL_INTERVAL_MS`.
- Change chart history length: edit `config.py` -> `MAX_POINTS`.
- Keep labels in `VARIABLES` stable if frontend history continuity matters.

## Guardrails For Agents
- Do not remove mock fallback logic in `plc.py`; it is required for local development without PLC hardware.
- Keep `/api/data` response shape as `{label: int(0|1)}` unless explicitly requested.
- Preserve thread lock usage around PLC reads.
- Avoid introducing heavy new dependencies for small changes.

## Validation Checklist
- Start app with `python server.py`.
- Verify `/` loads and cards/chart update.
- Verify `/api/data` returns JSON with configured labels.
- If hardware is absent, confirm mock mode indicator is shown and values still change.

## Current Tooling Gaps
- No test suite configured.
- No linter/formatter config found.
- No README/docs in repository.

##  Test
py -m unittest discover -s tests -p "test_*.py" -v
