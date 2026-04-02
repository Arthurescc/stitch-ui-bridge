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
