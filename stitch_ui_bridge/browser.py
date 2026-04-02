from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile


DEFAULT_SELECTORS = {
    "prompt_input": [
        "textarea",
        "[contenteditable='true']",
    ],
    "submit_button": [
        "button[type='submit']",
        "button:has-text('Generate')",
        "button[aria-label*='Generate']",
        "button[aria-label*='\u751f\u6210']",
        "button:has-text('Start designing')",
    ],
    "code_output": [
        "[data-testid='generated-code']",
        "pre code",
        "pre",
    ],
    "project_menu_button": [
        "button[aria-haspopup='menu']",
    ],
    "download_project": [
        "[role='menuitem']:has-text('Download Project')",
        "button:has-text('Download Project')",
    ],
    "stage_text": [
        "[role='status']",
        "[aria-live='polite']",
        "[aria-live='assertive']",
        "[data-testid*='agent']",
        "[data-testid*='status']",
        "[data-testid*='progress']",
        "[data-testid*='timeline']",
        "main",
        "body",
    ],
    "model_button": [
        "button:has-text('3.0 Flash')",
        "button:has-text('3 Flash')",
        "button:has-text('Thinking with 3.1 Pro')",
        "button:has-text('3.1 Pro')",
    ],
    "model_menu_item_flash": [
        "[role='menuitem']:has-text('3.0 Flash')",
        "[role='menuitem']:has-text('3 Flash')",
    ],
    "model_menu_item_thinking": [
        "[role='menuitem']:has-text('Thinking with 3.1 Pro')",
        "[role='menuitem']:has-text('3.1 Pro')",
    ],
}

STITCH_STAGE_PATTERNS = (
    {
        "key": "crafting",
        "label": "Crafting",
        "phrases": ("crafting",),
    },
    {
        "key": "imagining",
        "label": "Imagining",
        "phrases": ("imagining",),
    },
    {
        "key": "building-design-system",
        "label": "Building the design system",
        "phrases": ("building the design system",),
    },
    {
        "key": "writing-code",
        "label": "Writing code",
        "phrases": ("writing code", "generating code"),
    },
    {
        "key": "failed",
        "label": "Generation failed",
        "phrases": (
            "something went wrong",
            "generation failed",
            "failed to generate",
        ),
    },
)

ACTIVE_STAGE_KEYS = {
    "crafting",
    "imagining",
    "building-design-system",
    "writing-code",
}

MODEL_OPTIONS = {
    "flash-3.0": {
        "label": "3.0 Flash",
        "button_phrases": ("3.0 flash", "3 flash"),
        "menu_selector_key": "model_menu_item_flash",
    },
    "thinking-3.1-pro": {
        "label": "Thinking with 3.1 Pro",
        "button_phrases": ("thinking with 3.1 pro", "3.1 pro"),
        "menu_selector_key": "model_menu_item_thinking",
    },
}

DOWNLOAD_RETRY_INTERVAL_SECONDS = 1.0


class StitchGenerationError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        stage_key: str = "",
        stage_label: str = "",
    ):
        super().__init__(message)
        self.stage_key = stage_key
        self.stage_label = stage_label


def _iter_locator_scopes(page):
    yield page
    for frame in getattr(page, "frames", []):
        yield frame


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
    for scope in _iter_locator_scopes(page):
        for selector in selectors:
            if hasattr(scope, "text_for"):
                text = scope.text_for(selector).strip()
            else:
                locator = scope.locator(selector).first
                if not locator.count():
                    continue
                text = locator.inner_text().strip()
            if text:
                return text
    return ""


def first_matching_locator(page, selectors: list[str]):
    for scope in _iter_locator_scopes(page):
        for selector in selectors:
            locator = scope.locator(selector).first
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


def _is_usable_generation_page(
    page,
    prompt_input_selectors: list[str],
    submit_button_selectors: list[str],
) -> bool:
    try:
        return (
            first_matching_locator(page, prompt_input_selectors) is not None
            and first_matching_locator(page, submit_button_selectors) is not None
        )
    except Exception:
        return False


def select_stitch_page(
    context,
    stitch_url: str,
    prompt_input_selectors: list[str],
    submit_button_selectors: list[str],
):
    for page in context.pages:
        if _is_stitch_page_url(
            getattr(page, "url", ""), stitch_url
        ) and _is_usable_generation_page(
            page, prompt_input_selectors, submit_button_selectors
        ):
            return page
    return context.new_page()


def _first_non_empty_locator_text(page, selectors: list[str]) -> str:
    for scope in _iter_locator_scopes(page):
        for selector in selectors:
            locator = scope.locator(selector).first
            if locator.count():
                text = locator.inner_text().strip()
                if text:
                    return text
    return ""


def _normalize_visible_text(value: str) -> str:
    return " ".join(value.split())


def _collect_matching_texts(page, selectors: list[str]) -> list[str]:
    texts: list[str] = []
    seen: set[str] = set()
    for scope in _iter_locator_scopes(page):
        for selector in selectors:
            if hasattr(scope, "text_for"):
                candidates = [scope.text_for(selector)]
            else:
                locator = scope.locator(selector)
                if not locator.count():
                    continue
                try:
                    candidates = locator.all_inner_texts()
                except Exception:
                    candidates = [locator.first.inner_text()]
            for candidate in candidates:
                normalized = _normalize_visible_text(candidate)
                if normalized and normalized not in seen:
                    texts.append(normalized)
                    seen.add(normalized)
    return texts


def detect_generation_stage(page, selectors: dict[str, list[str]]) -> dict[str, str]:
    combined_text = "\n".join(_collect_matching_texts(page, selectors["stage_text"]))
    lowered = combined_text.lower()
    best_match: dict[str, str] | None = None
    best_index = -1
    for stage in STITCH_STAGE_PATTERNS:
        for phrase in stage["phrases"]:
            index = lowered.rfind(phrase)
            if index >= 0 and index >= best_index:
                best_index = index
                best_match = {
                    "key": stage["key"],
                    "label": stage["label"],
                    "summary": combined_text[:200],
                }
    if best_match is not None:
        return best_match

    if first_matching_locator(page, selectors["download_project"]) is not None:
        return {
            "key": "ready-to-export",
            "label": "Ready to export",
            "summary": combined_text[:200],
        }

    if "/projects/" in getattr(page, "url", "") and (
        first_matching_locator(page, selectors["project_menu_button"]) is not None
    ):
        return {
            "key": "ready-to-export",
            "label": "Ready to export",
            "summary": combined_text[:200],
        }

    return {
        "key": "unknown",
        "label": "",
        "summary": combined_text[:200],
    }


def _extract_code_from_download(download) -> str:
    with TemporaryDirectory(prefix="stitch-ui-bridge-") as temp_dir:
        zip_path = Path(temp_dir) / "stitch.zip"
        download.save_as(str(zip_path))
        try:
            with ZipFile(zip_path) as archive:
                names = archive.namelist()
                for preferred_name in ("code.html", "index.html"):
                    if preferred_name in names:
                        return archive.read(preferred_name).decode(
                            "utf-8", errors="replace"
                        )
                for name in names:
                    if name.endswith((".html", ".tsx", ".ts", ".jsx", ".js", ".css")):
                        return archive.read(name).decode("utf-8", errors="replace")
        except BadZipFile:
            return ""
    return ""


def _try_download_project_code(page, selectors: dict[str, list[str]], deadline: float) -> str:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

    if "/projects/" not in getattr(page, "url", ""):
        return ""
    download_item = first_matching_locator(page, selectors["download_project"])
    try:
        if download_item is None:
            menu_button = first_matching_locator(page, selectors["project_menu_button"])
            if menu_button is None:
                return ""
            menu_button.click(
                force=True,
                timeout=min(
                    1000,
                    _require_remaining_timeout_ms(deadline, "opening project menu"),
                ),
            )
            page.wait_for_timeout(
                min(
                    100,
                    _require_remaining_timeout_ms(deadline, "waiting for project menu"),
                )
            )
            download_item = first_matching_locator(page, selectors["download_project"])
            if download_item is None:
                return ""
        download_timeout_ms = min(
            2000,
            _require_remaining_timeout_ms(deadline, "downloading project export"),
        )
        with page.expect_download(timeout=download_timeout_ms) as download_info:
            download_item.click(
                force=True,
                timeout=_require_remaining_timeout_ms(
                    deadline, "starting project export download"
                ),
            )
        return _extract_code_from_download(download_info.value)
    except PlaywrightTimeoutError:
        return ""


def _remaining_timeout_ms(deadline: float) -> int:
    return max(0, int((deadline - monotonic()) * 1000))


def _require_remaining_timeout_ms(deadline: float, stage: str) -> int:
    remaining = _remaining_timeout_ms(deadline)
    if remaining <= 0:
        raise StitchGenerationError(f"Timed out before {stage}")
    return remaining


def _locator_text(locator) -> str:
    try:
        return _normalize_visible_text(locator.inner_text())
    except Exception:
        return ""


def _select_requested_model(page, selectors: dict[str, list[str]], requested_model: str, deadline: float) -> str:
    if not requested_model:
        return ""
    option = MODEL_OPTIONS.get(requested_model)
    if option is None:
        raise StitchGenerationError(
            f"Unsupported Stitch model selection: {requested_model}",
            stage_key="model-selection",
            stage_label=requested_model,
        )

    button = first_matching_locator(page, selectors["model_button"])
    if button is None:
        raise StitchGenerationError(
            f"Unable to locate the Stitch model selector for {option['label']}",
            stage_key="model-selection",
            stage_label=option["label"],
        )

    current_button_text = _locator_text(button).lower()
    if any(phrase in current_button_text for phrase in option["button_phrases"]):
        return option["label"]

    button.click(
        force=True,
        timeout=_require_remaining_timeout_ms(deadline, "opening the Stitch model menu"),
    )
    page.wait_for_timeout(
        min(
            100,
            _require_remaining_timeout_ms(deadline, "waiting for the Stitch model menu"),
        )
    )

    menu_item = first_matching_locator(page, selectors[option["menu_selector_key"]])
    if menu_item is None:
        raise StitchGenerationError(
            f"Requested model {option['label']} is not available in the current Stitch session. Confirm Gemini membership and model access.",
            stage_key="model-selection",
            stage_label=option["label"],
        )

    menu_item.click(
        force=True,
        timeout=_require_remaining_timeout_ms(deadline, "selecting the Stitch model"),
    )
    page.wait_for_timeout(
        min(
            100,
            _require_remaining_timeout_ms(deadline, "waiting for the Stitch model to apply"),
        )
    )
    return option["label"]


class PlaywrightStitchDriver:
    def generate(self, *, prompt_final, config, timeout_seconds, requested_model=""):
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
                selectors["submit_button"],
            )
            if requested_model and "/projects/" in getattr(page, "url", ""):
                page.goto(
                    config.stitch_url,
                    wait_until="domcontentloaded",
                    timeout=_require_remaining_timeout_ms(
                        deadline, "opening Stitch root page for model selection"
                    ),
                )
            if not _is_usable_generation_page(
                page,
                selectors["prompt_input"],
                selectors["submit_button"],
            ):
                page.goto(
                    config.stitch_url,
                    wait_until="domcontentloaded",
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
            selected_model = _select_requested_model(
                page,
                selectors,
                requested_model,
                deadline,
            )

            submit_button = first_matching_locator(page, selectors["submit_button"])
            if submit_button is None:
                raise RuntimeError("Unable to locate Stitch submit button")
            previous_code_output = _first_non_empty_locator_text(
                page, selectors["code_output"]
            )
            submit_button.click(
                timeout=_require_remaining_timeout_ms(
                    deadline, "submitting generation request"
                )
            )

            output_cleared_after_submit = False
            last_stage = {
                "key": "submitted",
                "label": "Submitted",
                "summary": "",
            }
            last_download_attempt_at = 0.0
            while True:
                stage = detect_generation_stage(page, selectors)
                if stage["key"] != "unknown" or stage["summary"]:
                    last_stage = stage
                if stage["key"] == "failed":
                    raise StitchGenerationError(
                        f"Stitch reported a generation failure ({stage['label']}).",
                        stage_key=stage["key"],
                        stage_label=stage["label"],
                    )
                text = _first_non_empty_locator_text(page, selectors["code_output"])
                if text:
                    if (
                        not previous_code_output
                        or text != previous_code_output
                        or output_cleared_after_submit
                    ):
                        return {
                            "code": text,
                            "code_format": "stitch-export",
                            "preview_text": text[:120],
                            "browser": "chrome-existing-session",
                            "stage_key": stage["key"] if stage["key"] != "unknown" else "completed",
                            "stage_label": stage["label"] if stage["label"] else "Completed",
                            "selected_model": selected_model,
                        }
                else:
                    output_cleared_after_submit = True
                should_try_download = (
                    stage["key"] == "ready-to-export"
                    or (
                        "/projects/" in getattr(page, "url", "")
                        and stage["key"] not in ACTIVE_STAGE_KEYS
                        and monotonic() - last_download_attempt_at
                        >= DOWNLOAD_RETRY_INTERVAL_SECONDS
                    )
                )
                if should_try_download:
                    last_download_attempt_at = monotonic()
                    downloaded_code = _try_download_project_code(page, selectors, deadline)
                    if downloaded_code:
                        return {
                            "code": downloaded_code,
                            "code_format": "stitch-export",
                            "preview_text": downloaded_code[:120],
                            "browser": "chrome-existing-session",
                            "stage_key": stage["key"] if stage["key"] != "unknown" else "ready-to-export",
                            "stage_label": stage["label"] if stage["label"] else "Ready to export",
                            "selected_model": selected_model,
                        }
                remaining_ms = _remaining_timeout_ms(deadline)
                if remaining_ms <= 0:
                    break
                page.wait_for_timeout(min(250, remaining_ms))

        stage_suffix = ""
        if last_stage["label"]:
            stage_suffix = f" (last stage: {last_stage['label']})"
        raise StitchGenerationError(
            f"Unable to extract generated code from Stitch before timeout{stage_suffix}",
            stage_key=last_stage["key"],
            stage_label=last_stage["label"],
        )
