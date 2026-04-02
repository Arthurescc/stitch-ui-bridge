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
    assert (skill_dir / "assets" / "icon-small.svg").exists()
    assert (skill_dir / "assets" / "icon-large.svg").exists()

    readme_text = (repo / "README.md").read_text(encoding="utf-8")
    assert "Stitch UI Bridge" in readme_text
    assert "Thinking with 3.1 Pro" in readme_text
    assert "MIT" in readme_text

    readme_zh_text = (repo / "README.zh-CN.md").read_text(encoding="utf-8")
    assert "Stitch UI Bridge" in readme_zh_text
    assert "Gemini membership" in readme_zh_text

    license_text = (repo / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in license_text

    config_text = (skill_dir / "assets" / "config.example.json").read_text(encoding="utf-8")
    example = json.loads(config_text)

    assert example["cdp_url"] == "http://127.0.0.1:9222"
    assert example["chrome_profile_dir"] == ""
    assert "C:\\\\Users\\\\" not in config_text
    assert "cookie" not in config_text.lower()

    skill_text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    assert "Thinking with 3.1 Pro" in skill_text
    assert "Gemini membership" in skill_text

    openai_yaml = (skill_dir / "agents" / "openai.yaml").read_text(encoding="utf-8")
    assert "icon_small" in openai_yaml
    assert "icon_large" in openai_yaml
    assert "brand_color" in openai_yaml

    prompt_text = (skill_dir / "references" / "prompt-shaping.md").read_text(
        encoding="utf-8"
    )
    assert "Thinking with 3.1 Pro" in prompt_text
    assert "Gemini membership" in prompt_text

    install_guide_text = (skill_dir / "assets" / "install-guide.txt").read_text(encoding="utf-8")
    assert "E:\\Open_skill" not in install_guide_text
    assert "Thinking with 3.1 Pro" in install_guide_text
    assert "Gemini membership" in install_guide_text

    assert importlib.util.find_spec("stitch_ui_bridge.cli") is not None
    assert importlib.util.find_spec("stitch_ui_bridge.__main__") is not None
