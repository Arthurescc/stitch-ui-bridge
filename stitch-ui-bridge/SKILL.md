---
name: stitch-ui-bridge
description: Use when an agent needs to turn natural-language frontend UI design requests into Stitch-generated code through a local browser bridge, especially from Codex, OpenClaw, Claude Code, Cursor, Hermes Agent, or similar CLI or desktop clients.
---

# Stitch UI Bridge

Normalize the user's frontend design request, call the local `stitch-ui` CLI, and return the structured result.

## Workflow

1. Before a new spec or screen generation, ask one short preflight question when the caller can do so: "Do you have Gemini membership, and do you want the higher-quality `Thinking with 3.1 Pro` path for this spec stage?" If yes, pass `--model thinking-3.1-pro`. Otherwise keep the default fast path.
2. Extract the page or component goal, style cues, and constraints.
3. Prefer a concise prompt that asks Stitch to return code instead of commentary.
4. Call `stitch-ui generate --prompt "<prompt>" --json`.
5. If the bridge reports configuration or browser problems, ask the user to run `stitch-ui doctor`.
6. If the bridge returns `meta.stitch_stage` or `meta.stitch_stage_label`, surface that stage to the user instead of saying Stitch is "just waiting." The bridge now distinguishes active generation stages from export-ready states.

## Output Expectations

- Return the structured JSON payload from the bridge.
- Do not adapt the returned code to a framework unless the user asks.
- `--model thinking-3.1-pro` is optional and should only be requested after the caller confirms Gemini membership or equivalent access in the signed-in Stitch session.
- If generation takes time or times out, use the returned stage metadata to explain whether Stitch was still crafting, imagining, building the design system, or ready to export.
- Treat browser-login details, profile paths, and any local config values as private.
