from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4
import json


@dataclass(slots=True)
class BridgeConfig:
    cdp_url: str
    stitch_url: str
    chrome_executable: str = ""
    chrome_profile_dir: str = ""
    default_timeout_seconds: int = 180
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
        extra_meta: dict[str, str] | None = None,
    ) -> "BridgeResult":
        meta = {
            "source": "stitch",
            "mode": mode,
            "browser": browser,
        }
        if extra_meta:
            meta.update({key: value for key, value in extra_meta.items() if value})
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
            meta=meta,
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
        extra_meta: dict[str, str] | None = None,
    ) -> "BridgeResult":
        meta = {
            "source": "stitch",
            "mode": mode,
            "browser": browser,
        }
        if extra_meta:
            meta.update({key: value for key, value in extra_meta.items() if value})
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
            meta=meta,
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
            ensure_ascii=True,
        )


def new_task_id() -> str:
    return f"task-{uuid4().hex}"
