import json
from pathlib import Path

import pytest

from stitch_ui_bridge.config import default_local_config_path, load_local_config
from stitch_ui_bridge.models import BridgeResult, new_task_id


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


def test_load_local_config_defaults_timeout_to_180_seconds(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "stitch_url": "https://stitch.withgoogle.com/",
            }
        ),
        encoding="utf-8",
    )

    loaded = load_local_config(config_file)

    assert loaded.default_timeout_seconds == 180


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


def test_bridge_result_json_escapes_unicode_for_terminal_safe_output():
    result = BridgeResult.success(
        task_id="task-002",
        prompt_final="Goal: unicode output",
        code="<div>\u2022</div>",
        code_format="stitch-export",
        preview_text="\u2022",
        mode="browser-automation",
        browser="chrome-existing-session",
        total_ms=34,
    )

    payload = result.to_json()

    assert "\\u2022" in payload
    assert json.loads(payload)["artifacts"]["code"] == "<div>\u2022</div>"


def test_load_local_config_rejects_invalid_selector_overrides(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "stitch_url": "https://stitch.withgoogle.com/",
                "selector_overrides": {"code_output": "not-a-list"},
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc:
        load_local_config(config_file)

    assert str(config_file) in str(exc.value)


def test_load_local_config_rejects_non_positive_timeout(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "stitch_url": "https://stitch.withgoogle.com/",
                "default_timeout_seconds": 0,
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc:
        load_local_config(config_file)

    assert str(config_file) in str(exc.value)


def test_load_local_config_rejects_bool_timeout(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "stitch_url": "https://stitch.withgoogle.com/",
                "default_timeout_seconds": True,
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc:
        load_local_config(config_file)

    assert str(config_file) in str(exc.value)


def test_load_local_config_rejects_non_mapping_root(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps(["not a mapping"]), encoding="utf-8")

    with pytest.raises(ValueError) as exc:
        load_local_config(config_file)

    assert str(config_file) in str(exc.value)


def test_load_local_config_rejects_missing_required_field(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "selector_overrides": {},
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc:
        load_local_config(config_file)

    assert str(config_file) in str(exc.value)


def test_new_task_id_generates_unique_values():
    seen = {new_task_id() for _ in range(100)}
    assert len(seen) == 100
    assert all(value.startswith("task-") for value in seen)
