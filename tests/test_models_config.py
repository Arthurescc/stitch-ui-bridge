import json
from pathlib import Path

from stitch_ui_bridge.config import default_local_config_path, load_local_config
from stitch_ui_bridge.models import BridgeResult


def test_default_local_config_path_prefers_localappdata(monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", r"C:\Users\Test\AppData\Local")
    config_path = default_local_config_path()
    assert config_path == Path(r"C:\Users\Test\AppData\Local\stitch-ui-bridge\config.json")


def test_load_local_config_reads_private_file(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "stitch_url": "https://stitch.withgoogle.com/",
                "chrome_executable": "C:/Program Files/Google/Chrome/Application/chrome.exe",
                "chrome_profile_dir": "D:/Profiles/Stitch",
                "default_timeout_seconds": 60,
                "prompt_prefix": "Return code only.",
                "selector_overrides": {"code_output": ["pre code"]},
            }
        ),
        encoding="utf-8",
    )

    loaded = load_local_config(config_file)

    assert loaded.chrome_profile_dir == "D:/Profiles/Stitch"
    assert loaded.selector_overrides["code_output"] == ["pre code"]


def test_bridge_result_serializes_to_cli_json():
    result = BridgeResult.success(
        task_id="task-001",
        prompt_final="Goal: login page",
        code="const view = '<div />';",
        code_format="stitch-export",
        preview_text="login page",
        mode="dry-run",
        browser="none",
        total_ms=12,
    )

    payload = json.loads(result.to_json())

    assert payload["ok"] is True
    assert payload["artifacts"]["code_format"] == "stitch-export"
    assert payload["meta"]["mode"] == "dry-run"
