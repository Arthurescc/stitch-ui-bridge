from __future__ import annotations

import json
from urllib.error import URLError
from urllib.request import urlopen


def _unavailable_probe() -> dict[str, object]:
    return {
        "available": False,
        "browser": "",
        "web_socket_debugger_url": "",
    }


def probe_cdp_endpoint(cdp_url: str) -> dict[str, object]:
    try:
        with urlopen(f"{cdp_url}/json/version", timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            return _unavailable_probe()
        return {
            "available": True,
            "browser": payload.get("Browser", ""),
            "web_socket_debugger_url": payload.get("webSocketDebuggerUrl", ""),
        }
    except (URLError, TimeoutError, ValueError, OSError):
        return _unavailable_probe()
