---
name: plc-monitor-edits
description: "Use when editing PLC variables, polling behavior, API data shape, or mock/live read logic in the python_server Flask monitor."
---

# PLC Monitor Edits

## When To Use
Use this skill when a request changes any of the following:
- Signal definitions (`VARIABLES`) in `config.py`
- Polling or chart limits (`POLL_INTERVAL_MS`, `MAX_POINTS`) in `config.py`
- PLC read behavior in `plc.py`
- Dashboard polling/render behavior in `templates/index.html`
- API contract in `server.py` route `/api/data`

## Required Safety Rules
- Keep mock fallback available for local runs without PLC hardware.
- Preserve lock-based read flow in `PLCClient.read_variables()`.
- Keep `/api/data` returning a JSON object keyed by signal label unless user explicitly asks to change it.

## Workflow
1. Identify affected files:
   - API/entrypoint: `server.py`
   - PLC logic: `plc.py`
   - Config: `config.py`
   - Frontend: `templates/index.html`
2. Apply the smallest possible change.
3. If labels in `VARIABLES` change, verify frontend still maps datasets/cards correctly.
4. Run quick validation:
   - Start app: `python server.py`
   - Open `/` and confirm cards/chart update.
   - Check `/api/data` returns expected keys and 0/1 values.
5. If PLC is unavailable, verify mock mode still provides changing values.

## Notes
- There is no test suite in this repository yet.
- Dependencies are in `requirements.txt`.
