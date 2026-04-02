from __future__ import annotations

import json
from urllib.error import URLError
from urllib.request import urlopen


DEFAULT_SELECTORS = {
    "prompt_input": [
        "textarea",
        "[contenteditable='true']",
    ],
    "submit_button": [
        "button[type='submit']",
        "button:has-text('Generate')",
    ],
    "code_output": [
        "[data-testid='generated-code']",
        "pre code",
        "pre",
    ],
}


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


def first_matching_text(page, selectors: list[str]) -> str:
    for selector in selectors:
        text = page.text_for(selector).strip()
        if text:
            return text
    return ""


class PlaywrightStitchDriver:
    def generate(self, *, prompt_final, config, timeout_seconds):
        from playwright.sync_api import sync_playwright

        selectors = {
            key: list(value) for key, value in DEFAULT_SELECTORS.items()
        }
        selectors.update(config.selector_overrides)

        with sync_playwright() as playwright:
            browser = playwright.chromium.connect_over_cdp(config.cdp_url)
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(config.stitch_url, wait_until="networkidle")

            prompt_input = page.locator(selectors["prompt_input"][0]).first
            prompt_input.fill(prompt_final)
            page.locator(selectors["submit_button"][0]).first.click()
            page.wait_for_timeout(min(timeout_seconds, 90) * 1000)

            for selector in selectors["code_output"]:
                locator = page.locator(selector).first
                if locator.count():
                    text = locator.inner_text().strip()
                    if text:
                        return {
                            "code": text,
                            "code_format": "stitch-export",
                            "preview_text": text[:120],
                            "browser": "chrome-existing-session",
                        }

        raise RuntimeError("Unable to extract generated code from Stitch")
