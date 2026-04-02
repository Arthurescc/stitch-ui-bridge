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
