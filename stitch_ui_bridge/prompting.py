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
