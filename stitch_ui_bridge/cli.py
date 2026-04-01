from __future__ import annotations

import json


def main(argv: list[str] | None = None) -> int:
    print(
        json.dumps(
            {
                "ok": False,
                "error": {
                    "category": "not-ready",
                    "message": "The Stitch UI bridge CLI scaffold exists, but command handling will be added in later tasks.",
                },
            }
        )
    )
    return 1
