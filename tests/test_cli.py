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


def test_setup_returns_structured_failure(capsys):
    exit_code = main(["setup", "--dry-run"])

    payload = json.loads(capsys.readouterr().out)

    assert exit_code != 0
    assert payload["ok"] is False
    assert payload["error"]["category"] == "not-implemented"
    assert payload["task_id"]
    assert payload["artifacts"]["code_format"] == ""
    assert payload["meta"]["mode"] == "setup"
    assert payload["timing"]["total_ms"] == 0


def test_doctor_returns_structured_failure(capsys):
    exit_code = main(["doctor", "--json"])

    payload = json.loads(capsys.readouterr().out)

    assert exit_code != 0
    assert payload["ok"] is False
    assert payload["error"]["category"] == "not-implemented"
    assert payload["task_id"]
    assert payload["artifacts"]["code_format"] == ""
    assert payload["meta"]["mode"] == "doctor"
    assert payload["timing"]["total_ms"] == 0


def test_setup_returns_not_implemented_json(capsys):
    exit_code = main(["setup"])

    payload = json.loads(capsys.readouterr().out)

    assert exit_code != 0
    assert payload["ok"] is False
    assert payload["error"]["category"] == "not-implemented"


def test_doctor_returns_not_implemented_json(capsys):
    exit_code = main(["doctor"])

    payload = json.loads(capsys.readouterr().out)

    assert exit_code != 0
    assert payload["ok"] is False
    assert payload["error"]["category"] == "not-implemented"
