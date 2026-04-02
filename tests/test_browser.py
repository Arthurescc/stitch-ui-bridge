from stitch_ui_bridge.browser import first_matching_text, probe_cdp_endpoint


class FakePage:
    def __init__(self, values):
        self.values = values

    def text_for(self, selector):
        return self.values.get(selector, "")


def test_first_matching_text_uses_fallback_selector_order():
    page = FakePage(
        {
            "[data-testid='primary']": "",
            "pre code": "export default function View() {}",
        }
    )

    text = first_matching_text(page, ["[data-testid='primary']", "pre code"])

    assert text == "export default function View() {}"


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
