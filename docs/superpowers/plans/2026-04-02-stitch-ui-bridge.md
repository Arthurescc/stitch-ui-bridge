# Stitch UI Bridge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an open-source Stitch UI bridge that lets `Codex`, `Claude Code`, `Cursor`, and similar clients send frontend design prompts through a local CLI, reuse a logged-in Chrome Stitch session, and receive structured code artifacts quickly and safely.

**Architecture:** Use a small Python package for the CLI, prompt shaping, config management, diagnostics, and browser automation. Keep the discoverable skill files in `stitch-ui-bridge/`, keep actual runtime code in `stitch_ui_bridge/`, and keep private config outside the repository so the public repo never stores live profile paths, cookies, or account data.

**Tech Stack:** Python 3.10+, `setuptools`, `pytest`, `playwright` (sync API over CDP), standard library `argparse`, `json`, `urllib`, `dataclasses`, `pathlib`

---

## File Structure

Create or modify these files during implementation:

- Create: `E:\Open_skill\.gitignore`
- Create: `E:\Open_skill\pyproject.toml`
- Create: `E:\Open_skill\stitch_ui_bridge\__init__.py`
- Create: `E:\Open_skill\stitch_ui_bridge\models.py`
- Create: `E:\Open_skill\stitch_ui_bridge\config.py`
- Create: `E:\Open_skill\stitch_ui_bridge\prompting.py`
- Create: `E:\Open_skill\stitch_ui_bridge\browser.py`
- Create: `E:\Open_skill\stitch_ui_bridge\cli.py`
- Create: `E:\Open_skill\stitch-ui-bridge\SKILL.md`
- Create: `E:\Open_skill\stitch-ui-bridge\agents\openai.yaml`
- Create: `E:\Open_skill\stitch-ui-bridge\references\prompt-shaping.md`
- Create: `E:\Open_skill\stitch-ui-bridge\assets\config.example.json`
- Create: `E:\Open_skill\stitch-ui-bridge\assets\install-guide.txt`
- Create: `E:\Open_skill\stitch-ui-bridge\scripts\stitch_ui.py`
- Create: `E:\Open_skill\stitch-ui-bridge\scripts\browser_driver.py`
- Create: `E:\Open_skill\tests\test_skill_assets.py`
- Create: `E:\Open_skill\tests\test_models_config.py`
- Create: `E:\Open_skill\tests\test_prompting.py`
- Create: `E:\Open_skill\tests\test_cli.py`
- Create: `E:\Open_skill\tests\test_browser.py`

Responsibility split:

- `stitch-ui-bridge/`: discoverable skill package and user-facing guidance
- `stitch_ui_bridge/`: importable Python runtime used by the `stitch-ui` CLI
- `tests/`: unit tests plus dry-run contract verification

### Task 1: Bootstrap the Repository and Public Skill Skeleton

**Files:**
- Create: `E:\Open_skill\.gitignore`
- Create: `E:\Open_skill\pyproject.toml`
- Create: `E:\Open_skill\stitch-ui-bridge\SKILL.md`
- Create: `E:\Open_skill\stitch-ui-bridge\agents\openai.yaml`
- Create: `E:\Open_skill\stitch-ui-bridge\references\prompt-shaping.md`
- Create: `E:\Open_skill\stitch-ui-bridge\assets\config.example.json`
- Create: `E:\Open_skill\stitch-ui-bridge\assets\install-guide.txt`
- Create: `E:\Open_skill\stitch_ui_bridge\__init__.py`
- Test: `E:\Open_skill\tests\test_skill_assets.py`

- [ ] **Step 1: Write the failing test**

```python
from pathlib import Path
import json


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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest E:\Open_skill\tests\test_skill_assets.py -q`
Expected: `FAIL` because `stitch-ui-bridge/` and `tests/` do not exist yet.

- [ ] **Step 3: Write the minimal implementation**

Run the skill scaffold first:

```powershell
python "C:\Users\Administrator\.codex\skills\.system\skill-creator\scripts\init_skill.py" `
  stitch-ui-bridge `
  --path "E:\Open_skill" `
  --resources scripts,references,assets `
  --interface display_name="Stitch UI Bridge" `
  --interface short_description="Bridge natural-language UI requests to a local Stitch browser session." `
  --interface default_prompt="Use $stitch-ui-bridge to turn a frontend UI request into Stitch-generated code through the local bridge."
```

Create `E:\Open_skill\.gitignore`:

```gitignore
__pycache__/
.pytest_cache/
.venv/
build/
dist/
*.pyc
*.pyo
*.pyd
*.log
stitch-ui-local/
```

Create `E:\Open_skill\pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=70.0"]
build-backend = "setuptools.build_meta"

[project]
name = "stitch-ui-bridge"
version = "0.1.0"
description = "A local Stitch bridge for agent clients."
readme = { text = "Local Stitch bridge for skill-driven UI generation.", content-type = "text/plain" }
requires-python = ">=3.10"
dependencies = [
  "playwright>=1.52",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.3",
]

[project.scripts]
stitch-ui = "stitch_ui_bridge.cli:main"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

Create `E:\Open_skill\stitch_ui_bridge\__init__.py`:

```python
__all__ = ["__version__"]

__version__ = "0.1.0"
```

Replace `E:\Open_skill\stitch-ui-bridge\SKILL.md` with:

```markdown
---
name: stitch-ui-bridge
description: Use when Codex needs to turn natural-language frontend UI design requests into Stitch-generated code through a local browser bridge, especially from Codex, Claude Code, Cursor, or similar CLI or desktop clients.
---

# Stitch UI Bridge

Normalize the user's frontend design request, call the local `stitch-ui` CLI, and return the structured result.

## Workflow

1. Extract the page or component goal, style cues, and constraints.
2. Prefer a concise prompt that asks Stitch to return code instead of commentary.
3. Call `stitch-ui generate --prompt "<prompt>" --json`.
4. If the bridge reports configuration or browser problems, ask the user to run `stitch-ui doctor`.

## Output Expectations

- Return the structured JSON payload from the bridge.
- Do not adapt the returned code to a framework unless the user asks.
- Treat browser-login details, profile paths, and any local config values as private.
```

Replace `E:\Open_skill\stitch-ui-bridge\agents\openai.yaml` with:

```yaml
interface:
  display_name: "Stitch UI Bridge"
  short_description: "Send UI prompts to a local Stitch browser bridge and get code back."
  default_prompt: "Use $stitch-ui-bridge to turn a frontend UI request into Stitch-generated code through the local bridge."

policy:
  allow_implicit_invocation: true
```

Create `E:\Open_skill\stitch-ui-bridge\references\prompt-shaping.md`:

````markdown
# Prompt Shaping

Use this shape before calling `stitch-ui`:

- Goal: what the page or component must do
- Style: visual tone and layout direction
- Constraints: viewport, brand, density, mobile-first, accessibility requirements
- Output expectation: return code, not prose

Prompt template:

```text
Goal: <goal>
Style: <style>
Constraints: <constraint 1>; <constraint 2>
Output: Return code only for the generated UI.
```
````

Create `E:\Open_skill\stitch-ui-bridge\assets\config.example.json`:

```json
{
  "cdp_url": "http://127.0.0.1:9222",
  "stitch_url": "https://stitch.withgoogle.com/",
  "chrome_executable": "",
  "chrome_profile_dir": "",
  "default_timeout_seconds": 90,
  "prompt_prefix": "Return code only. Do not add commentary.",
  "selector_overrides": {
    "prompt_input": [],
    "submit_button": [],
    "code_output": []
  }
}
```

Create `E:\Open_skill\stitch-ui-bridge\assets\install-guide.txt`:

```text
1. Install the package in editable mode: python -m pip install -e E:\Open_skill[dev]
2. Run: stitch-ui setup --dry-run
3. If CDP is unavailable, start Chrome with remote debugging enabled.
4. Open Stitch in that browser session and sign in.
5. Run: stitch-ui doctor --json
6. Run: stitch-ui generate --prompt "Create a login page" --json
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest E:\Open_skill\tests\test_skill_assets.py -q`
Expected: `1 passed`

- [ ] **Step 5: Commit**

```bash
git -C E:\Open_skill add .gitignore pyproject.toml stitch-ui-bridge stitch_ui_bridge\__init__.py tests\test_skill_assets.py
git -C E:\Open_skill commit -m "feat: scaffold stitch ui bridge skill"
```

### Task 2: Add Core Models and Private Config Handling

**Files:**
- Create: `E:\Open_skill\stitch_ui_bridge\models.py`
- Create: `E:\Open_skill\stitch_ui_bridge\config.py`
- Test: `E:\Open_skill\tests\test_models_config.py`

- [ ] **Step 1: Write the failing tests**

```python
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
                "selector_overrides": {"code_output": ["pre code"]}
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest E:\Open_skill\tests\test_models_config.py -q`
Expected: `FAIL` with import errors because `models.py` and `config.py` do not exist yet.

- [ ] **Step 3: Write the minimal implementation**

Create `E:\Open_skill\stitch_ui_bridge\models.py`:

```python
from __future__ import annotations

from dataclasses import dataclass, field
import json
from time import time


@dataclass(slots=True)
class BridgeConfig:
    cdp_url: str
    stitch_url: str
    chrome_executable: str = ""
    chrome_profile_dir: str = ""
    default_timeout_seconds: int = 90
    prompt_prefix: str = "Return code only. Do not add commentary."
    selector_overrides: dict[str, list[str]] = field(default_factory=dict)


@dataclass(slots=True)
class BridgeResult:
    ok: bool
    task_id: str
    prompt_final: str
    artifacts: dict[str, str]
    timing: dict[str, int]
    meta: dict[str, str]
    error: dict[str, str] | None = None

    @classmethod
    def success(
        cls,
        *,
        task_id: str,
        prompt_final: str,
        code: str,
        code_format: str,
        preview_text: str,
        mode: str,
        browser: str,
        total_ms: int,
    ) -> "BridgeResult":
        return cls(
            ok=True,
            task_id=task_id,
            prompt_final=prompt_final,
            artifacts={
                "code": code,
                "code_format": code_format,
                "preview_text": preview_text,
            },
            timing={
                "submit_ms": 0,
                "generate_ms": 0,
                "extract_ms": 0,
                "total_ms": total_ms,
            },
            meta={
                "source": "stitch",
                "mode": mode,
                "browser": browser,
            },
        )

    @classmethod
    def failure(
        cls,
        *,
        task_id: str,
        prompt_final: str,
        category: str,
        message: str,
        mode: str,
        browser: str,
        total_ms: int,
    ) -> "BridgeResult":
        return cls(
            ok=False,
            task_id=task_id,
            prompt_final=prompt_final,
            artifacts={"code": "", "code_format": "", "preview_text": ""},
            timing={
                "submit_ms": 0,
                "generate_ms": 0,
                "extract_ms": 0,
                "total_ms": total_ms,
            },
            meta={
                "source": "stitch",
                "mode": mode,
                "browser": browser,
            },
            error={"category": category, "message": message},
        )

    def to_json(self) -> str:
        return json.dumps(
            {
                "ok": self.ok,
                "task_id": self.task_id,
                "prompt_final": self.prompt_final,
                "artifacts": self.artifacts,
                "timing": self.timing,
                "meta": self.meta,
                "error": self.error,
            },
            ensure_ascii=False,
        )


def new_task_id() -> str:
    return f"task-{int(time() * 1000)}"
```

Create `E:\Open_skill\stitch_ui_bridge\config.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest E:\Open_skill\tests\test_models_config.py -q`
Expected: `3 passed`

- [ ] **Step 5: Commit**

```bash
git -C E:\Open_skill add stitch_ui_bridge\models.py stitch_ui_bridge\config.py tests\test_models_config.py
git -C E:\Open_skill commit -m "feat: add bridge models and local config"
```

### Task 3: Add Prompt Shaping and `generate --dry-run`

**Files:**
- Create: `E:\Open_skill\stitch_ui_bridge\prompting.py`
- Create: `E:\Open_skill\stitch_ui_bridge\cli.py`
- Create: `E:\Open_skill\stitch-ui-bridge\scripts\stitch_ui.py`
- Test: `E:\Open_skill\tests\test_prompting.py`
- Test: `E:\Open_skill\tests\test_cli.py`

- [ ] **Step 1: Write the failing tests**

```python
import json

from stitch_ui_bridge.cli import main
from stitch_ui_bridge.prompting import build_prompt


def test_build_prompt_shapes_goal_style_constraints():
    prompt = build_prompt(
        goal="Design a billing dashboard",
        style="clean SaaS",
        constraints=["desktop first", "high information density"],
        prefix="Return code only.",
    )

    assert "Goal: Design a billing dashboard" in prompt
    assert "Style: clean SaaS" in prompt
    assert "Constraints: desktop first; high information density" in prompt
    assert prompt.endswith("Output: Return code only.")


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest E:\Open_skill\tests\test_prompting.py E:\Open_skill\tests\test_cli.py -q`
Expected: `FAIL` because `prompting.py`, `cli.py`, and the script wrapper do not exist yet.

- [ ] **Step 3: Write the minimal implementation**

Create `E:\Open_skill\stitch_ui_bridge\prompting.py`:

```python
from __future__ import annotations


def build_prompt(
    *,
    goal: str,
    style: str = "",
    constraints: list[str] | None = None,
    prefix: str = "Return code only.",
) -> str:
    constraint_text = "; ".join(constraints or [])
    lines = [f"Goal: {goal}"]
    if style:
        lines.append(f"Style: {style}")
    if constraint_text:
        lines.append(f"Constraints: {constraint_text}")
    lines.append(f"Output: {prefix}")
    return "\n".join(lines)
```

Create `E:\Open_skill\stitch_ui_bridge\cli.py`:

```python
from __future__ import annotations

import argparse
from pathlib import Path
from time import perf_counter

from stitch_ui_bridge.models import BridgeResult, new_task_id
from stitch_ui_bridge.prompting import build_prompt


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stitch-ui")
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate = subparsers.add_parser("generate")
    generate.add_argument("--prompt", required=True)
    generate.add_argument("--style", default="")
    generate.add_argument("--constraint", action="append", default=[])
    generate.add_argument("--json", action="store_true")
    generate.add_argument("--dry-run", action="store_true")
    generate.add_argument("--config-path", type=Path)

    setup = subparsers.add_parser("setup")
    setup.add_argument("--dry-run", action="store_true")
    setup.add_argument("--config-path", type=Path)

    doctor = subparsers.add_parser("doctor")
    doctor.add_argument("--json", action="store_true")
    doctor.add_argument("--config-path", type=Path)

    return parser


def cmd_generate(args: argparse.Namespace) -> int:
    started = perf_counter()
    prompt_final = build_prompt(
        goal=args.prompt,
        style=args.style,
        constraints=args.constraint,
        prefix="Return code only.",
    )
    result = BridgeResult.success(
        task_id=new_task_id(),
        prompt_final=prompt_final,
        code="// dry-run: no browser call was made",
        code_format="stitch-export",
        preview_text=args.prompt,
        mode="dry-run" if args.dry_run else "pending-live",
        browser="none",
        total_ms=int((perf_counter() - started) * 1000),
    )
    print(result.to_json())
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "generate":
        return cmd_generate(args)
    if args.command == "setup":
        print('{"ok": true, "next": "configure browser driver"}')
        return 0
    if args.command == "doctor":
        print('{"ok": true, "checks": {}}')
        return 0
    raise ValueError(f"Unsupported command: {args.command}")
```

Create `E:\Open_skill\stitch-ui-bridge\scripts\stitch_ui.py`:

```python
from stitch_ui_bridge.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest E:\Open_skill\tests\test_prompting.py E:\Open_skill\tests\test_cli.py -q`
Expected: `2 passed`

- [ ] **Step 5: Commit**

```bash
git -C E:\Open_skill add stitch_ui_bridge\prompting.py stitch_ui_bridge\cli.py stitch-ui-bridge\scripts\stitch_ui.py tests\test_prompting.py tests\test_cli.py
git -C E:\Open_skill commit -m "feat: add prompt shaping and dry run generate"
```

### Task 4: Add `setup` and `doctor` Environment Checks

**Files:**
- Modify: `E:\Open_skill\stitch_ui_bridge\config.py`
- Modify: `E:\Open_skill\stitch_ui_bridge\cli.py`
- Create: `E:\Open_skill\stitch_ui_bridge\browser.py`
- Create: `E:\Open_skill\stitch-ui-bridge\scripts\browser_driver.py`
- Modify: `E:\Open_skill\tests\test_cli.py`
- Create: `E:\Open_skill\tests\test_browser.py`

- [ ] **Step 1: Write the failing tests**

```python
import json

from stitch_ui_bridge.browser import probe_cdp_endpoint
from stitch_ui_bridge.cli import main


def test_probe_cdp_endpoint_returns_false_for_unreachable_port():
    probe = probe_cdp_endpoint("http://127.0.0.1:65530")
    assert probe["available"] is False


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest E:\Open_skill\tests\test_cli.py E:\Open_skill\tests\test_browser.py -q`
Expected: `FAIL` because `probe_cdp_endpoint` and structured `setup`/`doctor` responses are not implemented.

- [ ] **Step 3: Write the minimal implementation**

Create `E:\Open_skill\stitch_ui_bridge\browser.py`:

```python
from __future__ import annotations

import json
from urllib.error import URLError
from urllib.request import urlopen


def probe_cdp_endpoint(cdp_url: str) -> dict[str, object]:
    try:
        with urlopen(f"{cdp_url}/json/version", timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return {
            "available": True,
            "browser": payload.get("Browser", ""),
            "web_socket_debugger_url": payload.get("webSocketDebuggerUrl", ""),
        }
    except (URLError, TimeoutError, ValueError, OSError):
        return {
            "available": False,
            "browser": "",
            "web_socket_debugger_url": "",
        }
```

Replace `E:\Open_skill\stitch_ui_bridge\cli.py` with:

```python
from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import perf_counter

from stitch_ui_bridge.browser import probe_cdp_endpoint
from stitch_ui_bridge.config import default_local_config_path, load_local_config, write_local_config
from stitch_ui_bridge.models import BridgeConfig, BridgeResult, new_task_id
from stitch_ui_bridge.prompting import build_prompt


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stitch-ui")
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate = subparsers.add_parser("generate")
    generate.add_argument("--prompt", required=True)
    generate.add_argument("--style", default="")
    generate.add_argument("--constraint", action="append", default=[])
    generate.add_argument("--json", action="store_true")
    generate.add_argument("--dry-run", action="store_true")
    generate.add_argument("--config-path", type=Path)

    setup = subparsers.add_parser("setup")
    setup.add_argument("--dry-run", action="store_true")
    setup.add_argument("--config-path", type=Path)
    setup.add_argument("--cdp-url", default="http://127.0.0.1:9222")
    setup.add_argument("--stitch-url", default="https://stitch.withgoogle.com/")
    setup.add_argument("--chrome-executable", default="")
    setup.add_argument("--chrome-profile-dir", default="")

    doctor = subparsers.add_parser("doctor")
    doctor.add_argument("--json", action="store_true")
    doctor.add_argument("--config-path", type=Path)

    return parser


def cmd_setup(args: argparse.Namespace) -> int:
    config_path = args.config_path or default_local_config_path()
    config = BridgeConfig(
        cdp_url=args.cdp_url,
        stitch_url=args.stitch_url,
        chrome_executable=args.chrome_executable,
        chrome_profile_dir=args.chrome_profile_dir,
    )
    if not args.dry_run:
        write_local_config(config, config_path)
    print(
        json.dumps(
            {
                "ok": True,
                "config_path": str(config_path),
                "dry_run": args.dry_run,
                "next": "Run stitch-ui doctor --json",
            }
        )
    )
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    config_path = args.config_path or default_local_config_path()
    if not config_path.exists():
        print(
            json.dumps(
                {
                    "ok": False,
                    "checks": {
                        "config_exists": False,
                        "cdp_available": False,
                        "stitch_reachable": False,
                    },
                }
            )
        )
        return 1

    config = load_local_config(config_path)
    probe = probe_cdp_endpoint(config.cdp_url)
    payload = {
        "ok": bool(probe["available"]),
        "checks": {
            "config_exists": True,
            "cdp_available": bool(probe["available"]),
            "stitch_reachable": bool(probe["available"]),
        },
        "browser": probe["browser"],
    }
    print(json.dumps(payload))
    return 0 if payload["ok"] else 1


def cmd_generate(args: argparse.Namespace) -> int:
    started = perf_counter()
    prompt_final = build_prompt(
        goal=args.prompt,
        style=args.style,
        constraints=args.constraint,
        prefix="Return code only.",
    )
    result = BridgeResult.success(
        task_id=new_task_id(),
        prompt_final=prompt_final,
        code="// dry-run: no browser call was made",
        code_format="stitch-export",
        preview_text=args.prompt,
        mode="dry-run" if args.dry_run else "pending-live",
        browser="none",
        total_ms=int((perf_counter() - started) * 1000),
    )
    print(result.to_json())
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "generate":
        return cmd_generate(args)
    if args.command == "setup":
        return cmd_setup(args)
    if args.command == "doctor":
        return cmd_doctor(args)
    raise ValueError(f"Unsupported command: {args.command}")
```

Create `E:\Open_skill\stitch-ui-bridge\scripts\browser_driver.py`:

```python
from stitch_ui_bridge.browser import probe_cdp_endpoint


if __name__ == "__main__":
    print(probe_cdp_endpoint("http://127.0.0.1:9222"))
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest E:\Open_skill\tests\test_cli.py E:\Open_skill\tests\test_browser.py -q`
Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git -C E:\Open_skill add stitch_ui_bridge\browser.py stitch_ui_bridge\cli.py stitch-ui-bridge\scripts\browser_driver.py tests\test_cli.py tests\test_browser.py
git -C E:\Open_skill commit -m "feat: add setup and doctor checks"
```

### Task 5: Add Live Browser Automation and Selector Fallback

**Files:**
- Modify: `E:\Open_skill\stitch_ui_bridge\browser.py`
- Modify: `E:\Open_skill\stitch_ui_bridge\cli.py`
- Modify: `E:\Open_skill\tests\test_browser.py`
- Modify: `E:\Open_skill\tests\test_cli.py`

- [ ] **Step 1: Write the failing tests**

```python
import json

from stitch_ui_bridge.browser import first_matching_text
from stitch_ui_bridge.cli import main


class FakePage:
    def __init__(self, values):
        self.values = values

    def text_for(self, selector):
        return self.values.get(selector, "")


class FakeDriver:
    def generate(self, *, prompt_final, config, timeout_seconds):
        return {
            "code": "<section>live output</section>",
            "code_format": "stitch-export",
            "preview_text": "live output",
            "browser": "chrome-existing-session",
        }


def test_first_matching_text_uses_fallback_selector_order():
    page = FakePage(
        {
            "[data-testid='primary']": "",
            "pre code": "export default function View() {}",
        }
    )

    text = first_matching_text(page, ["[data-testid='primary']", "pre code"])

    assert text == "export default function View() {}"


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
                "prompt_prefix": "Return code only.",
                "selector_overrides": {}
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest E:\Open_skill\tests\test_browser.py E:\Open_skill\tests\test_cli.py -q`
Expected: `FAIL` because selector fallback and injectable live driver are not implemented.

- [ ] **Step 3: Write the minimal implementation**

Replace `E:\Open_skill\stitch_ui_bridge\browser.py` with:

```python
from __future__ import annotations

import json
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import sync_playwright


DEFAULT_SELECTORS = {
    "prompt_input": [
        "textarea",
        "[contenteditable='true']",
    ],
    "submit_button": [
        "button[type='submit']",
        "button:has-text('Generate')",
    ],
    "code_output": [
        "[data-testid='generated-code']",
        "pre code",
        "pre",
    ],
}


def probe_cdp_endpoint(cdp_url: str) -> dict[str, object]:
    try:
        with urlopen(f"{cdp_url}/json/version", timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return {
            "available": True,
            "browser": payload.get("Browser", ""),
            "web_socket_debugger_url": payload.get("webSocketDebuggerUrl", ""),
        }
    except (URLError, TimeoutError, ValueError, OSError):
        return {
            "available": False,
            "browser": "",
            "web_socket_debugger_url": "",
        }


def first_matching_text(page, selectors: list[str]) -> str:
    for selector in selectors:
        text = page.text_for(selector).strip()
        if text:
            return text
    return ""


class PlaywrightStitchDriver:
    def generate(self, *, prompt_final, config, timeout_seconds):
        selectors = dict(DEFAULT_SELECTORS)
        selectors.update(config.selector_overrides)

        with sync_playwright() as playwright:
            browser = playwright.chromium.connect_over_cdp(config.cdp_url)
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(config.stitch_url, wait_until="networkidle")

            prompt_input = page.locator(selectors["prompt_input"][0]).first
            prompt_input.fill(prompt_final)
            page.locator(selectors["submit_button"][0]).first.click()
            page.wait_for_timeout(min(timeout_seconds, 90) * 1000)

            for selector in selectors["code_output"]:
                locator = page.locator(selector).first
                if locator.count():
                    text = locator.inner_text().strip()
                    if text:
                        return {
                            "code": text,
                            "code_format": "stitch-export",
                            "preview_text": text[:120],
                            "browser": "chrome-existing-session",
                        }

        raise RuntimeError("Unable to extract generated code from Stitch")
```

Replace `E:\Open_skill\stitch_ui_bridge\cli.py` with:

```python
from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import perf_counter

from stitch_ui_bridge.browser import PlaywrightStitchDriver, probe_cdp_endpoint
from stitch_ui_bridge.config import default_local_config_path, load_local_config, write_local_config
from stitch_ui_bridge.models import BridgeConfig, BridgeResult, new_task_id
from stitch_ui_bridge.prompting import build_prompt


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stitch-ui")
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate = subparsers.add_parser("generate")
    generate.add_argument("--prompt", required=True)
    generate.add_argument("--style", default="")
    generate.add_argument("--constraint", action="append", default=[])
    generate.add_argument("--json", action="store_true")
    generate.add_argument("--dry-run", action="store_true")
    generate.add_argument("--config-path", type=Path)
    generate.add_argument("--timeout", type=int, default=90)

    setup = subparsers.add_parser("setup")
    setup.add_argument("--dry-run", action="store_true")
    setup.add_argument("--config-path", type=Path)
    setup.add_argument("--cdp-url", default="http://127.0.0.1:9222")
    setup.add_argument("--stitch-url", default="https://stitch.withgoogle.com/")
    setup.add_argument("--chrome-executable", default="")
    setup.add_argument("--chrome-profile-dir", default="")

    doctor = subparsers.add_parser("doctor")
    doctor.add_argument("--json", action="store_true")
    doctor.add_argument("--config-path", type=Path)

    return parser


def cmd_setup(args: argparse.Namespace) -> int:
    config_path = args.config_path or default_local_config_path()
    config = BridgeConfig(
        cdp_url=args.cdp_url,
        stitch_url=args.stitch_url,
        chrome_executable=args.chrome_executable,
        chrome_profile_dir=args.chrome_profile_dir,
    )
    if not args.dry_run:
        write_local_config(config, config_path)
    print(
        json.dumps(
            {
                "ok": True,
                "config_path": str(config_path),
                "dry_run": args.dry_run,
                "next": "Run stitch-ui doctor --json",
            }
        )
    )
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    config_path = args.config_path or default_local_config_path()
    if not config_path.exists():
        print(
            json.dumps(
                {
                    "ok": False,
                    "checks": {
                        "config_exists": False,
                        "cdp_available": False,
                        "stitch_reachable": False,
                    },
                }
            )
        )
        return 1

    config = load_local_config(config_path)
    probe = probe_cdp_endpoint(config.cdp_url)
    payload = {
        "ok": bool(probe["available"]),
        "checks": {
            "config_exists": True,
            "cdp_available": bool(probe["available"]),
            "stitch_reachable": bool(probe["available"]),
        },
        "browser": probe["browser"],
    }
    print(json.dumps(payload))
    return 0 if payload["ok"] else 1


def cmd_generate(args: argparse.Namespace, driver_factory=None) -> int:
    started = perf_counter()
    prompt_final = build_prompt(
        goal=args.prompt,
        style=args.style,
        constraints=args.constraint,
        prefix="Return code only.",
    )
    if args.dry_run:
        result = BridgeResult.success(
            task_id=new_task_id(),
            prompt_final=prompt_final,
            code="// dry-run: no browser call was made",
            code_format="stitch-export",
            preview_text=args.prompt,
            mode="dry-run",
            browser="none",
            total_ms=int((perf_counter() - started) * 1000),
        )
        print(result.to_json())
        return 0

    config = load_local_config(args.config_path)
    driver = driver_factory() if driver_factory else PlaywrightStitchDriver()
    artifact = driver.generate(
        prompt_final=prompt_final,
        config=config,
        timeout_seconds=args.timeout,
    )
    result = BridgeResult.success(
        task_id=new_task_id(),
        prompt_final=prompt_final,
        code=artifact["code"],
        code_format=artifact["code_format"],
        preview_text=artifact["preview_text"],
        mode="browser-automation",
        browser=artifact["browser"],
        total_ms=int((perf_counter() - started) * 1000),
    )
    print(result.to_json())
    return 0


def main(argv: list[str] | None = None, driver_factory=None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "generate":
        return cmd_generate(args, driver_factory=driver_factory)
    if args.command == "setup":
        return cmd_setup(args)
    if args.command == "doctor":
        return cmd_doctor(args)
    raise ValueError(f"Unsupported command: {args.command}")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest E:\Open_skill\tests\test_browser.py E:\Open_skill\tests\test_cli.py -q`
Expected: `7 passed`

- [ ] **Step 5: Commit**

```bash
git -C E:\Open_skill add stitch_ui_bridge\browser.py stitch_ui_bridge\cli.py tests\test_browser.py tests\test_cli.py
git -C E:\Open_skill commit -m "feat: add live stitch browser automation"
```

### Task 6: Validate the Skill and Run Smoke Tests

**Files:**
- Modify: `E:\Open_skill\stitch-ui-bridge\assets\install-guide.txt`
- Modify: `E:\Open_skill\stitch-ui-bridge\references\prompt-shaping.md`
- Verify: `E:\Open_skill\docs\superpowers\specs\2026-04-02-stitch-ui-bridge-design.md`

- [ ] **Step 1: Write the failing verification target**

Add this final acceptance checklist to `E:\Open_skill\stitch-ui-bridge\assets\install-guide.txt`:

```text
Verification:
- quick_validate.py passes for stitch-ui-bridge
- pytest passes
- stitch-ui setup --dry-run returns ok
- stitch-ui doctor --json returns structured checks
- stitch-ui generate --dry-run returns contract JSON
- a logged-in Chrome Stitch session returns code from stitch-ui generate
```

- [ ] **Step 2: Run the validation commands and capture any failures**

Run:

```powershell
python "C:\Users\Administrator\.codex\skills\.system\skill-creator\scripts\quick_validate.py" "E:\Open_skill\stitch-ui-bridge"
python -m pytest E:\Open_skill\tests -q
python -m pip install -e "E:\Open_skill[dev]"
stitch-ui setup --dry-run
stitch-ui doctor --json
stitch-ui generate --prompt "Create a login page" --style "minimal" --constraint "mobile first" --dry-run --json
```

Expected:
- `quick_validate.py` exits `0`
- `pytest` reports all tests passing
- `setup --dry-run` prints JSON with `"ok": true`
- `doctor --json` prints JSON with `checks`
- `generate --dry-run` prints JSON with `"meta": {"mode": "dry-run"}`

- [ ] **Step 3: Run the private live smoke test against Stitch**

Run after Chrome is already open with a logged-in Stitch session and CDP enabled:

```powershell
stitch-ui setup --config-path "$env:LOCALAPPDATA\stitch-ui-bridge\config.json" --cdp-url "http://127.0.0.1:9222" --stitch-url "https://stitch.withgoogle.com/"
stitch-ui doctor --json --config-path "$env:LOCALAPPDATA\stitch-ui-bridge\config.json"
stitch-ui generate --prompt "Create a settings screen for a desktop SaaS admin panel" --style "clean enterprise" --constraint "desktop first" --json --config-path "$env:LOCALAPPDATA\stitch-ui-bridge\config.json"
```

Expected:
- `doctor` reports `"ok": true`
- `generate` reports `"ok": true`
- `artifacts.code` is non-empty
- `meta.mode` is `"browser-automation"`

- [ ] **Step 4: Commit**

```bash
git -C E:\Open_skill add stitch-ui-bridge\assets\install-guide.txt stitch-ui-bridge\references\prompt-shaping.md
git -C E:\Open_skill commit -m "docs: finalize stitch ui bridge validation guide"
```

## Spec Coverage Check

- Open-source skill package: covered by Task 1.
- Local CLI entrypoint with `setup`, `doctor`, and `generate`: covered by Tasks 3, 4, and 5.
- Private local config outside repo: covered by Task 2 and Task 4.
- Prompt shaping: covered by Task 3 and the reference doc in Task 1.
- Existing Chrome Stitch session over a fast path: covered by Task 5.
- Structured JSON output for caller adaptation: covered by Tasks 2, 3, and 5.
- Privacy-safe example config and install guidance: covered by Tasks 1 and 6.
- Dry-run and live smoke tests: covered by Task 6.

## Placeholder Scan

- No `TODO`, `TBD`, or `implement later` markers remain in this plan.
- Every code-bearing task includes explicit file paths, code blocks, and commands.
- Every verification step includes a concrete command and expected result.

## Type Consistency Check

- CLI command names are consistently `setup`, `doctor`, and `generate`.
- Config model fields are consistently `cdp_url`, `stitch_url`, `chrome_executable`, `chrome_profile_dir`, `default_timeout_seconds`, `prompt_prefix`, and `selector_overrides`.
- Result payload fields are consistently `ok`, `task_id`, `prompt_final`, `artifacts`, `timing`, `meta`, and `error`.

Plan complete and saved to `docs/superpowers/plans/2026-04-02-stitch-ui-bridge.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
