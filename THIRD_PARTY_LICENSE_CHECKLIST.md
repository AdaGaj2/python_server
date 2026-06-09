# Third-Party License Checklist

This project can usually be deployed to client computers without runtime license fees, but you should keep a record of third-party components and their licenses.

## Direct Dependencies

| Component | Source In Project | Typical License | Action |
|---|---|---|---|
| Flask | requirements.txt | BSD-3-Clause | Include in third-party notices list |
| python-snap7 | requirements.txt | LGPL-3.0-or-later | Include in notices; verify distribution obligations if bundling binaries |
| Chart.js (CDN) | templates/index.html | MIT | Include in third-party notices list |

## Runtime / Platform Dependencies

| Component | Notes | Action |
|---|---|---|
| Python (CPython) | Required runtime on client machine | Keep Python version documented |
| Windows / browser (Edge/Chrome) | Used to open kiosk window | No redistribution in this app, typically no extra action |

## Recommended Compliance Steps

1. Pin exact versions in requirements.txt when preparing a client release.
2. Generate a dependency list from the release environment:
   - `py -m pip freeze > release-requirements-lock.txt`
3. Confirm licenses for the exact versions used:
   - `py -m pip show Flask python-snap7`
4. Keep a NOTICE file in distribution package with:
   - package name
   - version
   - license
   - project homepage
5. If distributing as an executable or installer, include this notice file in the installer content.

## Notes For This Project

- The app uses your own source code plus open-source libraries.
- The current dependency set is commonly used in commercial/internal deployments.
- This checklist is practical guidance, not legal advice.

## Suggested Files To Keep In Releases

- `requirements.txt`
- `release-requirements-lock.txt`
- `THIRD_PARTY_LICENSE_CHECKLIST.md`
- `THIRD_PARTY_NOTICES.txt` (to be created for each release)
