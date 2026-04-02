from __future__ import annotations

PROMPT_PREFIX = "Return code only. Do not add commentary."


def build_prompt(
    *,
    goal: str,
    style: str = "",
    constraints: list[str] | None = None,
    prefix: str = PROMPT_PREFIX,
) -> str:
    constraint_text = "; ".join(constraints or [])
    lines = [f"Goal: {goal}"]
    if style:
        lines.append(f"Style: {style}")
    if constraint_text:
        lines.append(f"Constraints: {constraint_text}")
    lines.append(f"Output: {prefix}")
    return "\n".join(lines)
