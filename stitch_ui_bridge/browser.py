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
        browser = payload.get("Browser")
        ws_url = payload.get("webSocketDebuggerUrl")
        if not isinstance(browser, str) or not browser:
            return _unavailable_probe()
        if not isinstance(ws_url, str) or not ws_url:
            return _unavailable_probe()
        return {
            "available": True,
            "browser": browser,
            "web_socket_debugger_url": ws_url,
        }
    except (URLError, TimeoutError, ValueError, OSError):
        return _unavailable_probe()
