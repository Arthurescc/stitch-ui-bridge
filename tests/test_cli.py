import json

from stitch_ui_bridge.cli import main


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


def test_generate_without_dry_run_returns_failure(capsys, tmp_path):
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
    assert payload["error"]["category"] == "not-implemented"
    assert payload["meta"]["mode"] == "pending-live"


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
