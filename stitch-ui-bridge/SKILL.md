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
