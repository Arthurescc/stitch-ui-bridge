from stitch_ui_bridge.browser import probe_cdp_endpoint


def test_probe_cdp_endpoint_returns_false_for_unreachable_port():
    probe = probe_cdp_endpoint("http://127.0.0.1:65530")
    assert probe["available"] is False
