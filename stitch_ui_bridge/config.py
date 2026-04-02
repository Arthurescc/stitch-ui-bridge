from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Mapping

from stitch_ui_bridge.models import BridgeConfig


def default_local_config_path() -> Path:
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        return Path(local_appdata) / "stitch-ui-bridge" / "config.json"
    xdg_config_home = os.environ.get("XDG_CONFIG_HOME")
    if xdg_config_home:
        return Path(xdg_config_home) / "stitch-ui-bridge" / "config.json"
    return Path.home() / ".config" / "stitch-ui-bridge" / "config.json"


def _validate_selector_overrides(
    selector_overrides: Any, config_path: Path
) -> dict[str, list[str]]:
    if selector_overrides is None:
        return {}
    if not isinstance(selector_overrides, dict):
        raise ValueError(
            f"{config_path}: selector_overrides must be a dict[str, list[str]], got {type(selector_overrides).__name__}"
        )
    validated: dict[str, list[str]] = {}
    for key, value in selector_overrides.items():
        if not isinstance(key, str):
            raise ValueError(
                f"{config_path}: selector_overrides keys must be strings, got {type(key).__name__}"
            )
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ValueError(
                f"{config_path}: selector_overrides values must be lists of strings, got {type(value).__name__} for {key!r}"
            )
        validated[key] = value
    return validated


def _ensure_mapping(data: Any, config_path: Path) -> Mapping[str, Any]:
    if not isinstance(data, dict):
        raise ValueError(
            f"{config_path}: expected JSON object at top level, got {type(data).__name__}"
        )
    return data


def _validate_required_string(
    data: Mapping[str, Any], key: str, config_path: Path
) -> str:
    value = data.get(key)
    if value is None:
        raise ValueError(f"{config_path}: {key} is required")
    if not isinstance(value, str):
        raise ValueError(
            f"{config_path}: {key} must be a string; got {type(value).__name__}"
        )
    return value


def _validate_default_timeout(seconds: Any, config_path: Path) -> int:
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise ValueError(
            f"{config_path}: default_timeout_seconds must be an integer greater than 0, got {seconds!r}"
        )
    if seconds <= 0:
        raise ValueError(
            f"{config_path}: default_timeout_seconds must be greater than 0, got {seconds}"
        )
    return seconds


def load_local_config(path: Path | None = None) -> BridgeConfig:
    config_path = path or default_local_config_path()
    raw_data = json.loads(config_path.read_text(encoding="utf-8"))
    data = _ensure_mapping(raw_data, config_path)
    cdp_url = _validate_required_string(data, "cdp_url", config_path)
    stitch_url = _validate_required_string(data, "stitch_url", config_path)
    selector_overrides = _validate_selector_overrides(
        data.get("selector_overrides"), config_path
    )
    timeout_seconds = _validate_default_timeout(
        data.get("default_timeout_seconds", 180), config_path
    )
    return BridgeConfig(
        cdp_url=cdp_url,
        stitch_url=stitch_url,
        chrome_executable=data.get("chrome_executable", ""),
        chrome_profile_dir=data.get("chrome_profile_dir", ""),
        default_timeout_seconds=timeout_seconds,
        prompt_prefix=data.get("prompt_prefix", "Return code only. Do not add commentary."),
        selector_overrides=selector_overrides,
    )


def write_local_config(config: BridgeConfig, path: Path | None = None) -> Path:
    config_path = path or default_local_config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(
            {
                "cdp_url": config.cdp_url,
                "stitch_url": config.stitch_url,
                "chrome_executable": config.chrome_executable,
                "chrome_profile_dir": config.chrome_profile_dir,
                "default_timeout_seconds": config.default_timeout_seconds,
                "prompt_prefix": config.prompt_prefix,
                "selector_overrides": config.selector_overrides,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return config_path
