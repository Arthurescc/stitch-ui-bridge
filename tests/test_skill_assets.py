from pathlib import Path
import json
import importlib.util


def test_public_skill_files_exist_and_example_config_is_privacy_safe():
    repo = Path(__file__).resolve().parents[1]
    skill_dir = repo / "stitch-ui-bridge"

    assert (skill_dir / "SKILL.md").exists()
    assert (skill_dir / "agents" / "openai.yaml").exists()
    assert (skill_dir / "references" / "prompt-shaping.md").exists()
    assert (skill_dir / "assets" / "config.example.json").exists()
    assert (skill_dir / "assets" / "install-guide.txt").exists()

    config_text = (skill_dir / "assets" / "config.example.json").read_text(encoding="utf-8")
    example = json.loads(config_text)

    assert example["cdp_url"] == "http://127.0.0.1:9222"
    assert example["chrome_profile_dir"] == ""
    assert "C:\\\\Users\\\\" not in config_text
    assert "cookie" not in config_text.lower()

    install_guide_text = (skill_dir / "assets" / "install-guide.txt").read_text(encoding="utf-8")
    assert "E:\\Open_skill" not in install_guide_text

    assert importlib.util.find_spec("stitch_ui_bridge.cli") is not None
