from stitch_ui_bridge.browser import (
    first_matching_locator,
    first_matching_text,
    probe_cdp_endpoint,
    select_stitch_page,
)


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

    def locator(self, selector):
        return FakeLocator(selector, self.present.get(selector, False))


class FakeBrowserPage:
    def __init__(self, url, present=None):
        self.url = url
        self.present = present or {}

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


def test_select_stitch_page_prefers_matching_usable_page():
    same_host_but_unusable = FakeBrowserPage(
        "https://stitch.withgoogle.com/docs",
        {"textarea": False},
    )
    matching_usable = FakeBrowserPage(
        "https://stitch.withgoogle.com/workspace/abc",
        {"textarea": True},
    )
    context = FakeContext([same_host_but_unusable, matching_usable])

    selected = select_stitch_page(
        context,
        "https://stitch.withgoogle.com/",
        ["textarea", "[contenteditable='true']"],
    )

    assert selected is matching_usable
    assert context.new_page_calls == 0


def test_select_stitch_page_creates_new_page_when_only_same_host_non_generation_tab_exists():
    context = FakeContext([FakeBrowserPage("https://stitch.withgoogle.com/help", {"textarea": False})])

    selected = select_stitch_page(
        context,
        "https://stitch.withgoogle.com/",
        ["textarea", "[contenteditable='true']"],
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
