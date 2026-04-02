import sys
import types
from io import BytesIO
from zipfile import ZipFile

from stitch_ui_bridge.browser import (
    PlaywrightStitchDriver,
    StitchGenerationError,
    detect_generation_stage,
    first_matching_locator,
    first_matching_text,
    probe_cdp_endpoint,
    select_stitch_page,
)
from stitch_ui_bridge.models import BridgeConfig


class FakePage:
    def __init__(self, values):
        self.values = values

    def text_for(self, selector):
        return self.values.get(selector, "")


class FakeLocator:
    def __init__(self, selector, exists):
        self.selector = selector
        self._exists = exists

    @property
    def first(self):
        return self

    def count(self):
        return 1 if self._exists else 0


class FakeLocatorPage:
    def __init__(self, present):
        self.present = present
        self.frames = []

    def locator(self, selector):
        return FakeLocator(selector, self.present.get(selector, False))


class FakeBrowserPage:
    def __init__(self, url, present=None):
        self.url = url
        self.present = present or {}
        self.frames = []

    def locator(self, selector):
        return FakeLocator(selector, self.present.get(selector, False))


class FakeContext:
    def __init__(self, pages):
        self.pages = list(pages)
        self.new_page_calls = 0

    def new_page(self):
        self.new_page_calls += 1
        page = FakeBrowserPage("about:blank")
        self.pages.append(page)
        return page


def test_first_matching_text_uses_fallback_selector_order():
    page = FakePage(
        {
            "[data-testid='primary']": "",
            "pre code": "export default function View() {}",
        }
    )

    text = first_matching_text(page, ["[data-testid='primary']", "pre code"])

    assert text == "export default function View() {}"


def test_first_matching_locator_returns_first_existing_selector():
    page = FakeLocatorPage({"textarea": False, "[contenteditable='true']": True})

    locator = first_matching_locator(page, ["textarea", "[contenteditable='true']"])

    assert locator is not None
    assert locator.selector == "[contenteditable='true']"


def test_first_matching_locator_searches_page_frames():
    page = FakeLocatorPage({"textarea": False, "[contenteditable='true']": False})
    frame = FakeLocatorPage({"textarea": False, "[contenteditable='true']": True})
    page.frames = [frame]

    locator = first_matching_locator(page, ["textarea", "[contenteditable='true']"])

    assert locator is not None
    assert locator.selector == "[contenteditable='true']"


def test_select_stitch_page_prefers_matching_usable_page():
    same_host_but_unusable = FakeBrowserPage(
        "https://stitch.withgoogle.com/docs",
        {"textarea": True, "button[type='submit']": False},
    )
    matching_usable = FakeBrowserPage(
        "https://stitch.withgoogle.com/workspace/abc",
        {"textarea": True, "button[type='submit']": True},
    )
    context = FakeContext([same_host_but_unusable, matching_usable])

    selected = select_stitch_page(
        context,
        "https://stitch.withgoogle.com/",
        ["textarea", "[contenteditable='true']"],
        ["button[type='submit']", "button:has-text('Generate')"],
    )

    assert selected is matching_usable
    assert context.new_page_calls == 0


def test_select_stitch_page_creates_new_page_when_only_same_host_non_generation_tab_exists():
    context = FakeContext(
        [FakeBrowserPage("https://stitch.withgoogle.com/help", {"textarea": False})]
    )

    selected = select_stitch_page(
        context,
        "https://stitch.withgoogle.com/",
        ["textarea", "[contenteditable='true']"],
        ["button[type='submit']", "button:has-text('Generate')"],
    )

    assert context.new_page_calls == 1
    assert selected is context.pages[-1]


def test_select_stitch_page_creates_new_page_when_same_host_page_has_prompt_but_no_submit_button():
    context = FakeContext(
        [
            FakeBrowserPage(
                "https://stitch.withgoogle.com/workspace/help",
                {"textarea": True, "button[type='submit']": False},
            )
        ]
    )

    selected = select_stitch_page(
        context,
        "https://stitch.withgoogle.com/",
        ["textarea", "[contenteditable='true']"],
        ["button[type='submit']", "button:has-text('Generate')"],
    )

    assert context.new_page_calls == 1
    assert selected is context.pages[-1]


def test_probe_cdp_endpoint_returns_false_for_unreachable_port():
    probe = probe_cdp_endpoint("http://127.0.0.1:65530")
    assert probe["available"] is False


def test_probe_cdp_endpoint_returns_false_when_json_payload_is_not_object(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return b"[]"

    def fake_urlopen(_url: str, timeout: int = 2):
        return FakeResponse()

    monkeypatch.setattr("stitch_ui_bridge.browser.urlopen", fake_urlopen)
    probe = probe_cdp_endpoint("http://127.0.0.1:9222")
    assert probe == {
        "available": False,
        "browser": "",
        "web_socket_debugger_url": "",
    }


def test_probe_cdp_endpoint_returns_false_when_json_payload_is_not_cdp_shape(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return b"{}"

    def fake_urlopen(_url: str, timeout: int = 2):
        return FakeResponse()

    monkeypatch.setattr("stitch_ui_bridge.browser.urlopen", fake_urlopen)
    probe = probe_cdp_endpoint("http://127.0.0.1:9222")
    assert probe == {
        "available": False,
        "browser": "",
        "web_socket_debugger_url": "",
    }


class FakeInteractiveLocator:
    def __init__(self, scope, selector):
        self.scope = scope
        self.selector = selector

    @property
    def first(self):
        return self

    def count(self):
        return 1 if self.scope.present.get(self.selector, False) else 0

    def fill(self, value, timeout=None):
        self.scope.fill_calls.append((self.selector, value, timeout))

    def click(self, timeout=None, force=False):
        self.scope.click_calls.append((self.selector, timeout, force))
        if self.selector in self.scope.submit_selectors:
            self.scope.submitted = True
        if self.scope.click_handler is not None:
            self.scope.click_handler(self.scope, self.selector)

    def inner_text(self):
        return self.scope.text_values.get(self.selector, "")


class FakeInteractiveScope:
    def __init__(
        self,
        *,
        present,
        text_values=None,
        submit_selectors=None,
        output_after_wait=None,
        present_after_wait=None,
        click_handler=None,
        wait_handler=None,
    ):
        self.present = dict(present)
        self.text_values = dict(text_values or {})
        self.submit_selectors = set(submit_selectors or [])
        self.output_after_wait = dict(output_after_wait or {})
        self.present_after_wait = dict(present_after_wait or {})
        self.fill_calls = []
        self.click_calls = []
        self.submitted = False
        self.click_handler = click_handler
        self.wait_handler = wait_handler

    def locator(self, selector):
        return FakeInteractiveLocator(self, selector)


class FakeInteractivePage(FakeInteractiveScope):
    def __init__(
        self,
        *,
        url,
        present,
        text_values=None,
        submit_selectors=None,
        output_after_wait=None,
        present_after_wait=None,
        frames=None,
        url_after_wait=None,
        download_bytes=None,
        wait_handler=None,
    ):
        super().__init__(
            present=present,
            text_values=text_values,
            submit_selectors=submit_selectors,
            output_after_wait=output_after_wait,
            present_after_wait=present_after_wait,
            wait_handler=wait_handler,
        )
        self.url = url
        self.frames = list(frames or [])
        self.wait_calls = []
        self.goto_calls = []
        self.url_after_wait = url_after_wait
        self.download_bytes = download_bytes
        self.pending_download = None

    def goto(self, url, wait_until=None, timeout=None):
        self.goto_calls.append((url, wait_until, timeout))
        self.url = url

    def wait_for_timeout(self, milliseconds):
        self.wait_calls.append(milliseconds)
        for scope in [self, *self.frames]:
            if scope.present_after_wait:
                scope.present.update(scope.present_after_wait)
            if scope.submitted:
                for selector, value in scope.output_after_wait.items():
                    scope.text_values[selector] = value
            if scope.wait_handler is not None:
                scope.wait_handler(scope, len(self.wait_calls))
        if self.url_after_wait:
            self.url = self.url_after_wait

    def expect_download(self, timeout=None):
        return FakeDownloadWaiter(self)


class FakeDownload:
    def __init__(self, payload):
        self.payload = payload

    def save_as(self, destination):
        with open(destination, "wb") as stream:
            stream.write(self.payload)


class FakeDownloadWaiter:
    def __init__(self, page):
        self.page = page
        self.value = None

    def __enter__(self):
        self.page.pending_download = self
        return self

    def __exit__(self, exc_type, exc, tb):
        self.page.pending_download = None
        return False


class FakePlaywrightBrowser:
    def __init__(self, context):
        self.contexts = [context]


class FakeChromium:
    def __init__(self, browser):
        self.browser = browser
        self.cdp_urls = []

    def connect_over_cdp(self, cdp_url):
        self.cdp_urls.append(cdp_url)
        return self.browser


class FakePlaywrightManager:
    def __init__(self, browser):
        self.chromium = FakeChromium(browser)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def make_stitch_zip_bytes(code_html: str) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w") as zip_file:
        zip_file.writestr("code.html", code_html)
        zip_file.writestr("DESIGN.md", "# Design")
    return buffer.getvalue()


def test_detect_generation_stage_prefers_latest_phrase_from_agent_log():
    frame = FakeInteractiveScope(
        present={"main": True},
        text_values={
            "main": "Crafting the prompt Imagining concepts Building the design system"
        },
    )
    page = FakeInteractivePage(
        url="https://stitch.withgoogle.com/projects/123",
        present={},
        frames=[frame],
    )

    stage = detect_generation_stage(
        page,
        {
            "stage_text": ["main"],
            "project_menu_button": ["button[aria-haspopup='menu']"],
            "download_project": ["[role='menuitem']:has-text('Download Project')"],
        },
    )

    assert stage["key"] == "building-design-system"
    assert stage["label"] == "Building the design system"


def test_generate_waits_for_new_code_when_reusing_page_with_existing_output(monkeypatch):
    page = FakeInteractivePage(
        url="https://stitch.withgoogle.com/workspace/abc",
        present={
            "textarea": True,
            "button[type='submit']": True,
            "[data-testid='generated-code']": True,
        },
        text_values={"[data-testid='generated-code']": "<div>old code</div>"},
        submit_selectors={"button[type='submit']"},
        output_after_wait={"[data-testid='generated-code']": "<div>new code</div>"},
    )
    context = FakeContext([page])
    manager = FakePlaywrightManager(FakePlaywrightBrowser(context))
    fake_sync_api = types.SimpleNamespace(
        sync_playwright=lambda: manager,
        TimeoutError=TimeoutError,
    )

    monkeypatch.setitem(sys.modules, "playwright", types.SimpleNamespace(sync_api=fake_sync_api))
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync_api)

    driver = PlaywrightStitchDriver()
    result = driver.generate(
        prompt_final="Create a settings screen",
        config=BridgeConfig(
            cdp_url="http://127.0.0.1:9222",
            stitch_url="https://stitch.withgoogle.com/",
        ),
        timeout_seconds=5,
    )

    assert result["code"] == "<div>new code</div>"
    assert page.fill_calls[0][1] == "Create a settings screen"
    assert page.wait_calls


def test_generate_uses_frame_scoped_stitch_controls(monkeypatch):
    frame = FakeInteractiveScope(
        present={
            "[contenteditable='true']": True,
            "button[type='submit']": True,
            "[data-testid='generated-code']": True,
        },
        text_values={"[data-testid='generated-code']": ""},
        submit_selectors={"button[type='submit']"},
        output_after_wait={"[data-testid='generated-code']": "<main>frame code</main>"},
    )
    page = FakeInteractivePage(
        url="https://stitch.withgoogle.com/",
        present={},
        frames=[frame],
    )
    context = FakeContext([page])
    manager = FakePlaywrightManager(FakePlaywrightBrowser(context))
    fake_sync_api = types.SimpleNamespace(
        sync_playwright=lambda: manager,
        TimeoutError=TimeoutError,
    )

    monkeypatch.setitem(
        sys.modules, "playwright", types.SimpleNamespace(sync_api=fake_sync_api)
    )
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync_api)

    driver = PlaywrightStitchDriver()
    result = driver.generate(
        prompt_final="Create a frame-based settings screen",
        config=BridgeConfig(
            cdp_url="http://127.0.0.1:9222",
            stitch_url="https://stitch.withgoogle.com/",
        ),
        timeout_seconds=5,
    )

    assert result["code"] == "<main>frame code</main>"
    assert frame.fill_calls[0][1] == "Create a frame-based settings screen"


def test_generate_uses_aria_label_submit_button_fallback(monkeypatch):
    frame = FakeInteractiveScope(
        present={
            "[contenteditable='true']": True,
            "button[aria-label*='\u751f\u6210']": True,
            "[data-testid='generated-code']": True,
        },
        text_values={"[data-testid='generated-code']": ""},
        submit_selectors={"button[aria-label*='\u751f\u6210']"},
        output_after_wait={"[data-testid='generated-code']": "<main>aria code</main>"},
    )
    page = FakeInteractivePage(
        url="https://stitch.withgoogle.com/",
        present={},
        frames=[frame],
    )
    context = FakeContext([page])
    manager = FakePlaywrightManager(FakePlaywrightBrowser(context))
    fake_sync_api = types.SimpleNamespace(
        sync_playwright=lambda: manager,
        TimeoutError=TimeoutError,
    )

    monkeypatch.setitem(
        sys.modules, "playwright", types.SimpleNamespace(sync_api=fake_sync_api)
    )
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync_api)

    driver = PlaywrightStitchDriver()
    result = driver.generate(
        prompt_final="Create a localized settings screen",
        config=BridgeConfig(
            cdp_url="http://127.0.0.1:9222",
            stitch_url="https://stitch.withgoogle.com/",
        ),
        timeout_seconds=5,
    )

    assert result["code"] == "<main>aria code</main>"


def test_generate_downloads_project_code_when_dom_output_is_unavailable(monkeypatch):
    zip_bytes = make_stitch_zip_bytes("<main>downloaded code</main>")

    page = FakeInteractivePage(
        url="https://stitch.withgoogle.com/",
        present={},
        url_after_wait="https://stitch.withgoogle.com/projects/123",
        download_bytes=zip_bytes,
    )

    def handle_click(_scope, selector):
        if (
            selector == "[role='menuitem']:has-text('Download Project')"
            and page.pending_download is not None
        ):
            page.pending_download.value = FakeDownload(page.download_bytes)

    frame = FakeInteractiveScope(
        present={
            "[contenteditable='true']": True,
            "button[aria-label*='Generate']": True,
        },
        text_values={},
        submit_selectors={"button[aria-label*='Generate']"},
        present_after_wait={
            "button[aria-haspopup='menu']": True,
            "[role='menuitem']:has-text('Download Project')": True,
        },
        click_handler=handle_click,
    )
    page.frames = [frame]

    context = FakeContext([page])
    manager = FakePlaywrightManager(FakePlaywrightBrowser(context))
    fake_sync_api = types.SimpleNamespace(
        sync_playwright=lambda: manager,
        TimeoutError=TimeoutError,
    )

    monkeypatch.setitem(
        sys.modules, "playwright", types.SimpleNamespace(sync_api=fake_sync_api)
    )
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync_api)

    driver = PlaywrightStitchDriver()
    result = driver.generate(
        prompt_final="Create a downloadable settings screen",
        config=BridgeConfig(
            cdp_url="http://127.0.0.1:9222",
            stitch_url="https://stitch.withgoogle.com/",
        ),
        timeout_seconds=5,
    )

    assert result["code"] == "<main>downloaded code</main>"


def test_generate_waits_for_ready_stage_before_attempting_project_download(monkeypatch):
    zip_bytes = make_stitch_zip_bytes("<main>stage-aware download</main>")
    page = FakeInteractivePage(
        url="https://stitch.withgoogle.com/",
        present={},
        download_bytes=zip_bytes,
    )

    def handle_wait(scope, wait_count):
        page.url = "https://stitch.withgoogle.com/projects/123"
        scope.present["main"] = True
        scope.present["button[aria-haspopup='menu']"] = True
        if wait_count == 1:
            scope.text_values["main"] = "Crafting"
        elif wait_count == 2:
            scope.text_values["main"] = "Crafting Imagining"
        elif wait_count == 3:
            scope.text_values["main"] = "Crafting Imagining Building the design system"
        else:
            scope.text_values["main"] = ""
            scope.present["[role='menuitem']:has-text('Download Project')"] = True

    def handle_click(_scope, selector):
        if (
            selector == "[role='menuitem']:has-text('Download Project')"
            and page.pending_download is not None
        ):
            page.pending_download.value = FakeDownload(page.download_bytes)

    frame = FakeInteractiveScope(
        present={
            "[contenteditable='true']": True,
            "button[aria-label*='Generate']": True,
        },
        text_values={},
        submit_selectors={"button[aria-label*='Generate']"},
        click_handler=handle_click,
        wait_handler=handle_wait,
    )
    page.frames = [frame]

    context = FakeContext([page])
    manager = FakePlaywrightManager(FakePlaywrightBrowser(context))
    fake_sync_api = types.SimpleNamespace(
        sync_playwright=lambda: manager,
        TimeoutError=TimeoutError,
    )

    monkeypatch.setitem(
        sys.modules, "playwright", types.SimpleNamespace(sync_api=fake_sync_api)
    )
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync_api)

    driver = PlaywrightStitchDriver()
    result = driver.generate(
        prompt_final="Create a staged settings screen",
        config=BridgeConfig(
            cdp_url="http://127.0.0.1:9222",
            stitch_url="https://stitch.withgoogle.com/",
        ),
        timeout_seconds=5,
    )

    assert result["code"] == "<main>stage-aware download</main>"
    assert result["stage_key"] == "ready-to-export"
    menu_clicks = [call for call in frame.click_calls if call[0] == "button[aria-haspopup='menu']"]
    assert menu_clicks == []


def test_generate_selects_requested_model_before_submit(monkeypatch):
    frame = FakeInteractiveScope(
        present={
            "[contenteditable='true']": True,
            "button[type='submit']": True,
            "button:has-text('3.0 Flash')": True,
            "[data-testid='generated-code']": True,
        },
        text_values={
            "[data-testid='generated-code']": "",
            "button:has-text('3.0 Flash')": "3.0 Flash",
        },
        submit_selectors={"button[type='submit']"},
        output_after_wait={"[data-testid='generated-code']": "<main>pro model code</main>"},
    )

    def handle_click(scope, selector):
        if selector == "button:has-text('3.0 Flash')":
            scope.present["[role='menuitem']:has-text('Thinking with 3.1 Pro')"] = True
        elif selector == "[role='menuitem']:has-text('Thinking with 3.1 Pro')":
            scope.text_values["button:has-text('3.0 Flash')"] = "Thinking with 3.1 Pro"

    frame.click_handler = handle_click
    page = FakeInteractivePage(
        url="https://stitch.withgoogle.com/",
        present={},
        frames=[frame],
    )
    context = FakeContext([page])
    manager = FakePlaywrightManager(FakePlaywrightBrowser(context))
    fake_sync_api = types.SimpleNamespace(
        sync_playwright=lambda: manager,
        TimeoutError=TimeoutError,
    )

    monkeypatch.setitem(
        sys.modules, "playwright", types.SimpleNamespace(sync_api=fake_sync_api)
    )
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync_api)

    driver = PlaywrightStitchDriver()
    result = driver.generate(
        prompt_final="Create a pro-model settings screen",
        config=BridgeConfig(
            cdp_url="http://127.0.0.1:9222",
            stitch_url="https://stitch.withgoogle.com/",
        ),
        timeout_seconds=5,
        requested_model="thinking-3.1-pro",
    )

    assert result["code"] == "<main>pro model code</main>"
    assert frame.click_calls[0][0] == "button:has-text('3.0 Flash')"
    assert frame.click_calls[1][0] == "[role='menuitem']:has-text('Thinking with 3.1 Pro')"
    assert frame.click_calls[2][0] == "button[type='submit']"


def test_generate_raises_stage_aware_error_when_requested_model_is_unavailable(monkeypatch):
    frame = FakeInteractiveScope(
        present={
            "[contenteditable='true']": True,
            "button[type='submit']": True,
            "button:has-text('3.0 Flash')": True,
        },
        text_values={"button:has-text('3.0 Flash')": "3.0 Flash"},
        submit_selectors={"button[type='submit']"},
    )
    page = FakeInteractivePage(
        url="https://stitch.withgoogle.com/",
        present={},
        frames=[frame],
    )
    context = FakeContext([page])
    manager = FakePlaywrightManager(FakePlaywrightBrowser(context))
    fake_sync_api = types.SimpleNamespace(
        sync_playwright=lambda: manager,
        TimeoutError=TimeoutError,
    )

    monkeypatch.setitem(
        sys.modules, "playwright", types.SimpleNamespace(sync_api=fake_sync_api)
    )
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync_api)

    driver = PlaywrightStitchDriver()
    try:
        driver.generate(
            prompt_final="Create a pro-model settings screen",
            config=BridgeConfig(
                cdp_url="http://127.0.0.1:9222",
                stitch_url="https://stitch.withgoogle.com/",
            ),
            timeout_seconds=5,
            requested_model="thinking-3.1-pro",
        )
        raise AssertionError("Expected StitchGenerationError")
    except StitchGenerationError as exc:
        assert exc.stage_key == "model-selection"
        assert "Thinking with 3.1 Pro" in str(exc)


def test_generate_uses_domcontentloaded_when_opening_fresh_stitch_page(monkeypatch):
    class InteractiveNewPageContext(FakeContext):
        def __init__(self, pages, new_page_instance):
            super().__init__(pages)
            self._new_page_instance = new_page_instance

        def new_page(self):
            self.new_page_calls += 1
            self.pages.append(self._new_page_instance)
            return self._new_page_instance

    class GotoPrimedInteractivePage(FakeInteractivePage):
        def goto(self, url, wait_until=None, timeout=None):
            super().goto(url, wait_until=wait_until, timeout=timeout)
            self.present.update(
                {
                    "textarea": True,
                    "button[type='submit']": True,
                    "[data-testid='generated-code']": True,
                }
            )

    new_page = GotoPrimedInteractivePage(
        url="about:blank",
        present={},
        text_values={"[data-testid='generated-code']": ""},
        submit_selectors={"button[type='submit']"},
        output_after_wait={"[data-testid='generated-code']": "<main>fresh page code</main>"},
    )
    context = InteractiveNewPageContext(
        [FakeBrowserPage("https://stitch.withgoogle.com/help", {"textarea": False})],
        new_page,
    )
    manager = FakePlaywrightManager(FakePlaywrightBrowser(context))
    fake_sync_api = types.SimpleNamespace(
        sync_playwright=lambda: manager,
        TimeoutError=TimeoutError,
    )

    monkeypatch.setitem(
        sys.modules, "playwright", types.SimpleNamespace(sync_api=fake_sync_api)
    )
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync_api)

    driver = PlaywrightStitchDriver()
    result = driver.generate(
        prompt_final="Create a fresh-page login screen",
        config=BridgeConfig(
            cdp_url="http://127.0.0.1:9222",
            stitch_url="https://stitch.withgoogle.com/",
        ),
        timeout_seconds=5,
    )

    assert result["code"] == "<main>fresh page code</main>"
    assert new_page.goto_calls[0][1] == "domcontentloaded"


def test_generate_reopens_root_page_before_requested_model_selection(monkeypatch):
    frame = FakeInteractiveScope(
        present={
            "[contenteditable='true']": True,
            "button[type='submit']": True,
            "button:has-text('3.0 Flash')": True,
            "[data-testid='generated-code']": True,
        },
        text_values={
            "[data-testid='generated-code']": "",
            "button:has-text('3.0 Flash')": "3.0 Flash",
        },
        submit_selectors={"button[type='submit']"},
        output_after_wait={"[data-testid='generated-code']": "<main>root model code</main>"},
    )

    def handle_click(scope, selector):
        if selector == "button:has-text('3.0 Flash')":
            scope.present["[role='menuitem']:has-text('Thinking with 3.1 Pro')"] = True

    frame.click_handler = handle_click
    page = FakeInteractivePage(
        url="https://stitch.withgoogle.com/projects/999",
        present={},
        frames=[frame],
    )
    context = FakeContext([page])
    manager = FakePlaywrightManager(FakePlaywrightBrowser(context))
    fake_sync_api = types.SimpleNamespace(
        sync_playwright=lambda: manager,
        TimeoutError=TimeoutError,
    )

    monkeypatch.setitem(
        sys.modules, "playwright", types.SimpleNamespace(sync_api=fake_sync_api)
    )
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync_api)

    driver = PlaywrightStitchDriver()
    driver.generate(
        prompt_final="Create a root-model settings screen",
        config=BridgeConfig(
            cdp_url="http://127.0.0.1:9222",
            stitch_url="https://stitch.withgoogle.com/",
        ),
        timeout_seconds=5,
        requested_model="thinking-3.1-pro",
    )

    assert page.goto_calls[0][0] == "https://stitch.withgoogle.com/"
