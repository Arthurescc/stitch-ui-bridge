from __future__ import annotations

import json
import os
from pathlib import Path

from stitch_ui_bridge.models import BridgeConfig


def default_local_config_path() -> Path:
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        return Path(local_appdata) / "stitch-ui-bridge" / "config.json"
    xdg_config_home = os.environ.get("XDG_CONFIG_HOME")
    if xdg_config_home:
        return Path(xdg_config_home) / "stitch-ui-bridge" / "config.json"
    return Path.home() / ".config" / "stitch-ui-bridge" / "config.json"


def load_local_config(path: Path | None = None) -> BridgeConfig:
    config_path = path or default_local_config_path()
    data = json.loads(config_path.read_text(encoding="utf-8"))
    return BridgeConfig(
        cdp_url=data["cdp_url"],
        stitch_url=data["stitch_url"],
        chrome_executable=data.get("chrome_executable", ""),
        chrome_profile_dir=data.get("chrome_profile_dir", ""),
        default_timeout_seconds=int(data.get("default_timeout_seconds", 90)),
        prompt_prefix=data.get("prompt_prefix", "Return code only. Do not add commentary."),
        selector_overrides=data.get("selector_overrides", {}),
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
