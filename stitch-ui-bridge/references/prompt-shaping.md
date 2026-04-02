# Prompt Shaping

Preflight

- Before the spec-generation step, the caller should ask whether the user has Gemini membership or equivalent access in the signed-in Stitch session.
- If the answer is yes and the user wants the higher-quality path, call `stitch-ui generate --model thinking-3.1-pro ...`.
- Otherwise keep the default `3.0 Flash` path for speed.

Use this shape before calling `stitch-ui`:

- Goal: what the page or component must do
- Style: visual tone and layout direction
- Constraints: viewport, brand, density, mobile-first, accessibility requirements
- Output expectation: return raw export code only with no extra commentary
- Caller responsibility: framework adaptation happens after the bridge returns the export

Prompt template:

```text
Goal: <goal>
Style: <style>
Constraints: <constraint 1>; <constraint 2>
Output: Return code only. Do not add commentary.
```

Notes

- Prefer concise, concrete prompts over multi-paragraph art direction.
- Ask Stitch for the design result itself, not for explanations of how it would build the design.
- The bridge now emits stage metadata such as `meta.stitch_stage` and `meta.stitch_stage_label`; callers should show that current stage when Stitch is still generating or when a timeout happens.
- `Thinking with 3.1 Pro` is a caller-selected premium path, not a default. Only request it after confirming Gemini membership.
- Treat the returned HTML as a source export that the caller can adapt into React, Vue, Cursor, Codex, or other client workflows.
