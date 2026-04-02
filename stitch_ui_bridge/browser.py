from __future__ import annotations

import json
from time import monotonic
from urllib.error import URLError
from urllib.parse import urlparse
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


def first_matching_locator(page, selectors: list[str]):
    for selector in selectors:
        locator = page.locator(selector).first
        if locator.count():
            return locator
    return None


def _is_stitch_page_url(page_url: str, stitch_url: str) -> bool:
    if not page_url:
        return False
    if page_url.rstrip("/") == stitch_url.rstrip("/"):
        return True

    page_host = urlparse(page_url).hostname
    stitch_host = urlparse(stitch_url).hostname
    if not page_host or not stitch_host:
        return False
    return page_host.lower() == stitch_host.lower()


def _is_usable_generation_page(page, prompt_input_selectors: list[str]) -> bool:
    try:
        return first_matching_locator(page, prompt_input_selectors) is not None
    except Exception:
        return False


def select_stitch_page(context, stitch_url: str, prompt_input_selectors: list[str]):
    for page in context.pages:
        if _is_stitch_page_url(
            getattr(page, "url", ""), stitch_url
        ) and _is_usable_generation_page(page, prompt_input_selectors):
            return page
    return context.new_page()


def _first_non_empty_locator_text(page, selectors: list[str]) -> str:
    for selector in selectors:
        locator = page.locator(selector).first
        if locator.count():
            text = locator.inner_text().strip()
            if text:
                return text
    return ""


def _remaining_timeout_ms(deadline: float) -> int:
    return max(0, int((deadline - monotonic()) * 1000))


def _require_remaining_timeout_ms(deadline: float, stage: str) -> int:
    remaining = _remaining_timeout_ms(deadline)
    if remaining <= 0:
        raise RuntimeError(f"Timed out before {stage}")
    return remaining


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
            deadline = monotonic() + max(timeout_seconds, 0)
            page = select_stitch_page(
                context,
                config.stitch_url,
                selectors["prompt_input"],
            )
            if not _is_usable_generation_page(page, selectors["prompt_input"]):
                page.goto(
                    config.stitch_url,
                    wait_until="networkidle",
                    timeout=_require_remaining_timeout_ms(
                        deadline, "loading Stitch page"
                    ),
                )

            prompt_input = first_matching_locator(page, selectors["prompt_input"])
            if prompt_input is None:
                raise RuntimeError("Unable to locate Stitch prompt input")
            prompt_input.fill(
                prompt_final,
                timeout=_require_remaining_timeout_ms(deadline, "filling prompt"),
            )

            submit_button = first_matching_locator(page, selectors["submit_button"])
            if submit_button is None:
                raise RuntimeError("Unable to locate Stitch submit button")
            submit_button.click(
                timeout=_require_remaining_timeout_ms(
                    deadline, "submitting generation request"
                )
            )

            while True:
                text = _first_non_empty_locator_text(page, selectors["code_output"])
                if text:
                    return {
                        "code": text,
                        "code_format": "stitch-export",
                        "preview_text": text[:120],
                        "browser": "chrome-existing-session",
                }
                remaining_ms = _remaining_timeout_ms(deadline)
                if remaining_ms <= 0:
                    break
                page.wait_for_timeout(min(250, remaining_ms))

        raise RuntimeError("Unable to extract generated code from Stitch before timeout")
