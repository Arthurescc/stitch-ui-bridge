from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import perf_counter
from urllib.error import URLError
from urllib.request import urlopen

from stitch_ui_bridge.browser import (
    PlaywrightStitchDriver,
    StitchGenerationError,
    probe_cdp_endpoint,
)
from stitch_ui_bridge.config import (
    default_local_config_path,
    load_local_config,
    write_local_config,
)
from stitch_ui_bridge.models import BridgeResult, new_task_id
from stitch_ui_bridge.models import BridgeConfig
from stitch_ui_bridge.prompting import PROMPT_PREFIX, build_prompt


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
    generate.add_argument("--timeout", type=int)
    generate.add_argument(
        "--model",
        choices=["flash-3.0", "thinking-3.1-pro"],
        default="",
    )

    setup = subparsers.add_parser("setup")
    setup.add_argument("--dry-run", action="store_true")
    setup.add_argument("--config-path", type=Path)
    setup.add_argument("--cdp-url", default="http://127.0.0.1:9222")
    setup.add_argument("--stitch-url", default="https://stitch.withgoogle.com")
    setup.add_argument("--chrome-executable", default="")
    setup.add_argument("--chrome-profile-dir", default="")

    doctor = subparsers.add_parser("doctor")
    doctor.add_argument("--json", action="store_true")
    doctor.add_argument("--config-path", type=Path)

    return parser


def cmd_generate(
    args: argparse.Namespace,
    driver_factory=None,
) -> int:
    started = perf_counter()
    if args.dry_run:
        prompt_final = build_prompt(
            goal=args.prompt,
            style=args.style,
            constraints=args.constraint,
            prefix=PROMPT_PREFIX,
        )
        total_ms = int((perf_counter() - started) * 1000)
        result = BridgeResult.success(
            task_id=new_task_id(),
            prompt_final=prompt_final,
            code="// dry-run: no browser call was made",
            code_format="stitch-export",
            preview_text=args.prompt,
            mode="dry-run",
            browser="none",
            total_ms=total_ms,
        )
        print(result.to_json())
        return 0

    fallback_prompt = build_prompt(
        goal=args.prompt,
        style=args.style,
        constraints=args.constraint,
        prefix=PROMPT_PREFIX,
    )
    config_path = args.config_path or default_local_config_path()
    try:
        config = load_local_config(config_path)
    except (ValueError, OSError) as exc:
        total_ms = int((perf_counter() - started) * 1000)
        failure = BridgeResult.failure(
            task_id=new_task_id(),
            prompt_final=fallback_prompt,
            category="invalid-config",
            message=str(exc),
            mode="browser-automation",
            browser="none",
            total_ms=total_ms,
        )
        print(failure.to_json())
        return 1

    prompt_final = build_prompt(
        goal=args.prompt,
        style=args.style,
        constraints=args.constraint,
        prefix=config.prompt_prefix,
    )
    timeout_seconds = (
        args.timeout if args.timeout is not None else config.default_timeout_seconds
    )
    driver = driver_factory() if driver_factory else PlaywrightStitchDriver()
    try:
        artifacts = driver.generate(
            prompt_final=prompt_final,
            config=config,
            timeout_seconds=timeout_seconds,
            requested_model=args.model,
        )
    except Exception as exc:  # pragma: no cover - defensive contract guard
        total_ms = int((perf_counter() - started) * 1000)
        extra_meta: dict[str, str] = {}
        if isinstance(exc, StitchGenerationError):
            if exc.stage_key:
                extra_meta["stitch_stage"] = exc.stage_key
            if exc.stage_label:
                extra_meta["stitch_stage_label"] = exc.stage_label
        failure = BridgeResult.failure(
            task_id=new_task_id(),
            prompt_final=prompt_final,
            category="browser-automation-failed",
            message=str(exc),
            mode="browser-automation",
            browser="none",
            total_ms=total_ms,
            extra_meta=extra_meta,
        )
        print(failure.to_json())
        return 1

    total_ms = int((perf_counter() - started) * 1000)
    result = BridgeResult.success(
        task_id=new_task_id(),
        prompt_final=prompt_final,
        code=artifacts["code"],
        code_format=artifacts["code_format"],
        preview_text=artifacts["preview_text"],
        mode="browser-automation",
        browser=artifacts["browser"],
        total_ms=total_ms,
        extra_meta={
            "stitch_stage": artifacts.get("stage_key", ""),
            "stitch_stage_label": artifacts.get("stage_label", ""),
            "stitch_model": artifacts.get("selected_model", ""),
        },
    )
    print(result.to_json())
    return 0


def cmd_setup(args: argparse.Namespace) -> int:
    config_path = args.config_path or default_local_config_path()
    config = BridgeConfig(
        cdp_url=args.cdp_url,
        stitch_url=args.stitch_url,
        chrome_executable=args.chrome_executable,
        chrome_profile_dir=args.chrome_profile_dir,
    )
    if not args.dry_run:
        try:
            write_local_config(config, config_path)
        except OSError as exc:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "config_path": str(config_path),
                        "dry_run": args.dry_run,
                        "error": {
                            "category": "config-write-failed",
                            "message": str(exc),
                        },
                    }
                )
            )
            return 1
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

def probe_stitch_url(stitch_url: str) -> bool:
    try:
        with urlopen(stitch_url, timeout=2):
            return True
    except (URLError, TimeoutError, OSError, ValueError):
        return False


def cmd_doctor(args: argparse.Namespace) -> int:
    config_path = args.config_path or default_local_config_path()
    if not config_path.exists():
        print(
            json.dumps(
                {
                    "ok": False,
                    "config_path": str(config_path),
                    "checks": {
                        "config_exists": False,
                        "cdp_available": False,
                        "stitch_reachable": False,
                    },
                }
            )
        )
        return 1

    try:
        config = load_local_config(config_path)
    except (ValueError, OSError) as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "config_path": str(config_path),
                    "checks": {
                        "config_exists": True,
                        "cdp_available": False,
                        "stitch_reachable": False,
                    },
                    "error": {
                        "category": "invalid-config",
                        "message": str(exc),
                    },
                }
            )
        )
        return 1

    cdp_probe = probe_cdp_endpoint(config.cdp_url)
    checks = {
        "config_exists": True,
        "cdp_available": bool(cdp_probe.get("available")),
        "stitch_reachable": probe_stitch_url(config.stitch_url),
    }
    ok = all(checks.values())
    print(
        json.dumps(
            {
                "ok": ok,
                "config_path": str(config_path),
                "checks": checks,
                "cdp": cdp_probe,
            }
        )
    )
    if ok:
        return 0
    return 1


def main(argv: list[str] | None = None, driver_factory=None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "generate":
        return cmd_generate(args, driver_factory=driver_factory)
    if args.command == "setup":
        return cmd_setup(args)
    if args.command == "doctor":
        return cmd_doctor(args)
    raise ValueError(f"Unsupported command: {args.command}")
