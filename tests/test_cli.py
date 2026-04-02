import json
from time import sleep

from stitch_ui_bridge.browser import StitchGenerationError
from stitch_ui_bridge.cli import main


class FakeDriver:
    def generate(self, *, prompt_final, config, timeout_seconds, requested_model=""):
        return {
            "code": "<section>live output</section>",
            "code_format": "stitch-export",
            "preview_text": "live output",
            "browser": "chrome-existing-session",
        }


class CapturingDriver:
    def __init__(self, delay_seconds=0.0):
        self.delay_seconds = delay_seconds
        self.prompt_final = ""
        self.timeout_seconds = None
        self.requested_model = ""

    def generate(self, *, prompt_final, config, timeout_seconds, requested_model=""):
        self.prompt_final = prompt_final
        self.timeout_seconds = timeout_seconds
        self.requested_model = requested_model
        if self.delay_seconds > 0:
            sleep(self.delay_seconds)
        return {
            "code": "<section>live output</section>",
            "code_format": "stitch-export",
            "preview_text": "live output",
            "browser": "chrome-existing-session",
        }


def test_generate_dry_run_prints_contract_json(capsys, tmp_path):
    exit_code = main(
        [
            "generate",
            "--prompt",
            "Create a login page",
            "--style",
            "minimal",
            "--constraint",
            "mobile first",
            "--dry-run",
            "--json",
            "--config-path",
            str(tmp_path / "missing.json"),
        ]
    )

    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["artifacts"]["code_format"] == "stitch-export"
    assert payload["meta"]["mode"] == "dry-run"


def test_generate_live_mode_uses_driver_result(tmp_path, capsys):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "stitch_url": "https://stitch.withgoogle.com/",
                "chrome_executable": "",
                "chrome_profile_dir": "",
                "default_timeout_seconds": 90,
                "prompt_prefix": "Return code only. Do not add commentary.",
                "selector_overrides": {},
            }
        ),
        encoding="utf-8",
    )

    exit_code = main(
        [
            "generate",
            "--prompt",
            "Create a settings screen",
            "--json",
            "--config-path",
            str(config_file),
        ],
        driver_factory=lambda: FakeDriver(),
    )

    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["artifacts"]["code"] == "<section>live output</section>"
    assert payload["meta"]["mode"] == "browser-automation"


def test_generate_live_mode_uses_config_timeout_and_prompt_prefix(tmp_path, capsys):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "stitch_url": "https://stitch.withgoogle.com/",
                "chrome_executable": "",
                "chrome_profile_dir": "",
                "default_timeout_seconds": 47,
                "prompt_prefix": "Use semantic HTML only.",
                "selector_overrides": {},
            }
        ),
        encoding="utf-8",
    )
    driver = CapturingDriver()

    exit_code = main(
        [
            "generate",
            "--prompt",
            "Create a settings screen",
            "--json",
            "--config-path",
            str(config_file),
        ],
        driver_factory=lambda: driver,
    )

    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["ok"] is True
    assert driver.timeout_seconds == 47
    assert "Output: Use semantic HTML only." in driver.prompt_final


def test_generate_live_mode_reports_nonzero_total_ms_for_driver_work(tmp_path, capsys):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "stitch_url": "https://stitch.withgoogle.com/",
                "chrome_executable": "",
                "chrome_profile_dir": "",
                "default_timeout_seconds": 90,
                "prompt_prefix": "Return code only. Do not add commentary.",
                "selector_overrides": {},
            }
        ),
        encoding="utf-8",
    )
    driver = CapturingDriver(delay_seconds=0.02)

    exit_code = main(
        [
            "generate",
            "--prompt",
            "Create a settings screen",
            "--json",
            "--config-path",
            str(config_file),
        ],
        driver_factory=lambda: driver,
    )

    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["timing"]["total_ms"] > 0


def test_generate_passes_requested_model_to_driver(tmp_path, capsys):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "stitch_url": "https://stitch.withgoogle.com/",
                "chrome_executable": "",
                "chrome_profile_dir": "",
                "default_timeout_seconds": 90,
                "prompt_prefix": "Return code only. Do not add commentary.",
                "selector_overrides": {},
            }
        ),
        encoding="utf-8",
    )
    driver = CapturingDriver()

    exit_code = main(
        [
            "generate",
            "--prompt",
            "Create a settings screen",
            "--model",
            "thinking-3.1-pro",
            "--json",
            "--config-path",
            str(config_file),
        ],
        driver_factory=lambda: driver,
    )

    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["ok"] is True
    assert driver.requested_model == "thinking-3.1-pro"


def test_generate_failure_includes_stage_metadata_when_available(tmp_path, capsys):
    config_file = tmp_path / "config.json"
    config_file.write_text(
        json.dumps(
            {
                "cdp_url": "http://127.0.0.1:9222",
                "stitch_url": "https://stitch.withgoogle.com/",
                "chrome_executable": "",
                "chrome_profile_dir": "",
                "default_timeout_seconds": 90,
                "prompt_prefix": "Return code only. Do not add commentary.",
                "selector_overrides": {},
            }
        ),
        encoding="utf-8",
    )

    class FailingDriver:
        def generate(self, *, prompt_final, config, timeout_seconds, requested_model=""):
            raise StitchGenerationError(
                "Timed out waiting for Stitch generation",
                stage_key="building-design-system",
                stage_label="Building the design system",
            )

    exit_code = main(
        [
            "generate",
            "--prompt",
            "Create a settings screen",
            "--json",
            "--config-path",
            str(config_file),
        ],
        driver_factory=lambda: FailingDriver(),
    )

    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 1
    assert payload["ok"] is False
    assert payload["meta"]["stitch_stage"] == "building-design-system"
    assert payload["meta"]["stitch_stage_label"] == "Building the design system"


def test_generate_without_dry_run_returns_invalid_config_failure(capsys, tmp_path):
    exit_code = main(
        [
            "generate",
            "--prompt",
            "Create a login page",
            "--style",
            "minimal",
            "--constraint",
            "mobile first",
            "--json",
            "--config-path",
            str(tmp_path / "missing.json"),
        ]
    )

    payload = json.loads(capsys.readouterr().out)

    assert exit_code != 0
    assert payload["ok"] is False
    assert payload["error"]["category"] == "invalid-config"
    assert payload["meta"]["mode"] == "browser-automation"


def test_doctor_reports_missing_config_as_structured_json(capsys, tmp_path):
    exit_code = main(["doctor", "--json", "--config-path", str(tmp_path / "missing.json")])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 1
    assert payload["ok"] is False
    assert payload["checks"]["config_exists"] is False


def test_setup_dry_run_reports_private_config_path(capsys, tmp_path):
    exit_code = main(
        [
            "setup",
            "--dry-run",
            "--config-path",
            str(tmp_path / "bridge.json"),
        ]
    )
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert payload["ok"] is True
    assert payload["config_path"].endswith("bridge.json")


def test_doctor_reports_invalid_config_as_structured_json(capsys, tmp_path):
    config_path = tmp_path / "invalid.json"
    config_path.write_text("{not-json", encoding="utf-8")

    exit_code = main(["doctor", "--json", "--config-path", str(config_path)])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code != 0
    assert payload["ok"] is False
    assert payload["checks"]["config_exists"] is True
    assert payload["error"]["category"] == "invalid-config"


def test_setup_reports_config_write_failure_as_structured_json(capsys, tmp_path):
    config_dir = tmp_path / "as-directory"
    config_dir.mkdir()

    exit_code = main(["setup", "--config-path", str(config_dir)])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code != 0
    assert payload["ok"] is False
    assert payload["config_path"] == str(config_dir)
    assert payload["error"]["category"] == "config-write-failed"
