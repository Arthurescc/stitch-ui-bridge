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
