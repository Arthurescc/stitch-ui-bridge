# Stitch UI Bridge Design

## Summary

Build an open-source skill plus local bridge that lets `Codex`, `Claude Code`, `Cursor`, and similar clients send frontend UI design prompts to Google Stitch through an already logged-in Chrome session, then return generated code artifacts quickly in a machine-readable format. Keep the public repository generic and privacy-safe, while isolating user-specific browser profile details, selectors, and local preferences in a private local config layer.

## Goals

- Enable fast end-to-end UI ideation from CLI or desktop coding clients through a single local command.
- Reuse an existing logged-in Chrome session so the flow avoids repeated authentication and minimizes latency.
- Return generated code artifacts from Stitch in a structured format that downstream callers can adapt to their own frontend stack.
- Publish the reusable, privacy-safe parts as an open-source skill in `E:\Open_skill`.
- Include setup guidance so first-time users can install, configure, and verify the bridge quickly.

## Non-Goals

- Do not adapt returned code to React, Vue, Tailwind, or any specific framework inside the bridge.
- Do not store cookies, tokens, email addresses, or real Chrome profile paths in the open-source repository.
- Do not build a long-running local service in this version.
- Do not optimize for image export, design file synchronization, or design-system round-tripping in this first release.

## Target Outcome

Users can issue a natural-language frontend design request from a supported client, trigger the skill, and receive Stitch-generated code artifacts through a unified CLI entrypoint:

```powershell
stitch-ui generate --prompt "Create a modern analytics dashboard for a SaaS billing app" --json
```

The result is returned as structured JSON that includes the normalized prompt, extracted code artifact, timing information, and runtime metadata.

## Architecture Decision

Use a two-layer architecture:

1. Public open-source layer in `E:\Open_skill`
2. Private local adaptation layer outside the repository

This is the smallest architecture that satisfies speed, privacy, portability, and open-source packaging at the same time. A skill-only approach is lighter but less reliable across clients. A daemon-based service is more extensible but too heavy for a first version optimized for speed.

## Repository Layout

The public repository will use the following initial structure:

```text
E:\Open_skill\
  docs\
    superpowers\
      specs\
        2026-04-02-stitch-ui-bridge-design.md
  stitch-ui-bridge\
    SKILL.md
    agents\
      openai.yaml
    scripts\
      stitch_ui.py
      browser_driver.py
    references\
      prompt-shaping.md
    assets\
      config.example.json
      install-guide.txt
```

### Public Layer Responsibilities

- Skill triggering rules and workflow instructions
- Prompt normalization for Stitch
- Local CLI entrypoint and argument parsing
- Browser automation that attaches to an existing Chrome session
- Public example configuration and installation guidance
- Privacy-safe logging and error reporting

### Private Layer Responsibilities

The private layer lives outside the repository in a user-local config location. It contains:

- Real Chrome profile or debugging attachment details
- User-local selector overrides or page-structure hotfixes
- Optional local defaults and personal preferences
- Any data that could reveal account identity or session state

## Runtime Flow

The end-to-end flow is:

1. User asks a supported client to design a UI or page.
2. The skill recognizes that the request is a Stitch UI generation task.
3. The skill normalizes the natural-language request into a compact task shape:
   - `goal`
   - `style`
   - `constraints`
   - `output_expectation`
4. The skill invokes the local CLI.
5. The CLI attaches to the already logged-in Chrome session and navigates or focuses Stitch.
6. The browser automation submits the shaped prompt.
7. The runtime waits for generation completion.
8. The runtime extracts returned code artifacts.
9. The CLI returns structured JSON to the caller.
10. The caller adapts or persists the returned code as needed.

## Skill Design

The skill should trigger on requests such as:

- Generate a UI
- Design a dashboard
- Build a login page
- Make a settings screen
- Produce frontend design code
- Draft a page in a specific style

The skill should not embed browser-control details in the SKILL body. Instead, it should:

- Recognize when Stitch-based UI generation is the right path
- Normalize the user request into bridge-friendly arguments
- Invoke the shared CLI entrypoint
- Explain expected structured output and error handling

This keeps the skill portable across `Codex`, `Claude Code`, `Cursor`, and similar clients.

## CLI Contract

The bridge exposes a single command family:

```text
stitch-ui
```

Initial subcommands:

- `stitch-ui setup`
- `stitch-ui doctor`
- `stitch-ui generate`

### Command Responsibilities

`setup`
- Guide first-run installation and local configuration
- Detect Chrome availability
- Detect or configure a reusable browser session
- Verify Stitch reachability and login state
- Write private local config outside the public repository

`doctor`
- Validate environment and configuration
- Report whether Chrome, Stitch, and the local bridge are ready
- Surface structured failure categories for quick diagnosis

`generate`
- Accept a design prompt and optional constraints
- Shape the prompt for Stitch
- Drive the existing Chrome session
- Extract returned code artifacts
- Emit JSON for downstream use

### Recommended CLI Arguments

- `--prompt`
- `--style`
- `--constraint`
- `--timeout`
- `--json`
- `--save-dir`
- `--dry-run`

## Output Contract

The default automation-friendly output is JSON:

```json
{
  "ok": true,
  "task_id": "20260402-001",
  "prompt_final": "Create a modern analytics dashboard for a SaaS billing app",
  "artifacts": {
    "code": "<returned code>",
    "code_format": "stitch-export",
    "preview_text": "generated dashboard ui"
  },
  "timing": {
    "submit_ms": 1200,
    "generate_ms": 18400,
    "extract_ms": 900,
    "total_ms": 20500
  },
  "meta": {
    "source": "stitch",
    "mode": "browser-automation",
    "browser": "chrome-existing-session"
  }
}
```

The bridge owns reliable extraction and reporting, but not framework adaptation. Downstream tools decide how to transform or store the returned code.

## Browser Automation Strategy

The first version prioritizes speed:

- Reuse an existing logged-in Chrome session
- Avoid repeated login flows
- Prefer stable attachment and reuse over launching a fresh ephemeral browser
- Keep the automation narrow and deterministic

Selector strategy:

1. Primary stable selectors
2. Secondary fallback selectors
3. Text-anchor-based fallback

The bridge should fail fast with a structured reason if none of the extraction or input strategies work.

## Privacy and Security Rules

The open-source repository must never contain:

- Cookies
- Tokens
- Real browser profile paths
- Email addresses
- Raw session state dumps
- Full sensitive page snapshots by default

Required protections:

- Ship only `.example` configuration in the repo
- Store real local config outside the repo
- Add ignore rules for generated local config and runtime artifacts
- Keep logs minimal and redacted
- Prefer stage-level telemetry over full prompt and page dumps in log files

## Setup Experience

First-time users run:

```powershell
stitch-ui setup
```

The setup flow should check:

- Chrome is installed
- A reusable Chrome session can be reached
- Stitch can be opened
- The user is already logged in
- Private local config can be written safely

Success output should tell the user exactly what to run next. Failure output should classify the problem into one of these categories:

- Chrome missing
- Stitch unreachable
- Not logged in
- Selector mismatch
- Local permission or config error

## Failure Handling

Speed matters, but false success is worse than fast failure. The bridge should:

- Prefer fast environment checks before expensive automation
- Retry only where the failure is transient and low-cost
- Return structured failure payloads instead of vague text
- Recommend `stitch-ui doctor` for diagnosable failures

The runtime should not:

- Pretend generation succeeded when extraction failed
- Dump sensitive page content by default
- Persist full page HTML unless the user explicitly opts in for debugging

## Testing Strategy

The initial verification standard is:

1. Skill metadata and structure validate successfully.
2. `stitch-ui setup --dry-run` passes in a clean environment.
3. `stitch-ui doctor` reports readiness accurately.
4. `stitch-ui generate --dry-run --prompt "Create a login page"` returns schema-compliant JSON.
5. A private local test run against a real logged-in Stitch session returns code artifacts.
6. A Codex-triggered smoke test confirms the skill can invoke the CLI and receive the bridge result end to end.

## Implementation Phases

### Phase 1: Public Skill Skeleton

- Create the skill folder and metadata
- Write the SKILL body
- Add prompt-shaping reference material
- Add example config and install guide

### Phase 2: Local Bridge CLI

- Implement argument parsing and command routing
- Implement `setup`, `doctor`, and `generate`
- Define JSON schemas and exit behavior

### Phase 3: Browser Driver

- Attach to the existing Chrome session
- Navigate or focus Stitch
- Submit prompts and wait for completion
- Extract generated code artifacts

### Phase 4: Private Adaptation Layer

- Add user-local config support
- Add local selector override support
- Add local path and preference handling

### Phase 5: Validation and Smoke Tests

- Validate skill packaging
- Run dry-run tests
- Run real-session private smoke test
- Run Codex-triggered end-to-end smoke test

## Risks and Mitigations

### Stitch UI Changes

Risk:
- UI selectors or interaction flow may change and break extraction

Mitigation:
- Support fallback selectors
- Support local selector overrides in the private layer
- Keep structured failure output explicit

### Client Variability

Risk:
- Different clients have different tool-invocation ergonomics

Mitigation:
- Keep the client contract narrow: trigger skill, call CLI, parse JSON

### Privacy Leakage

Risk:
- Local testing can accidentally write sensitive paths or logs into the public repo

Mitigation:
- Separate private config from public files
- Add ignore rules early
- Review logs and example files for secrets before publishing

### Speed Regressions

Risk:
- Setup or runtime becomes too heavy

Mitigation:
- Prefer existing browser sessions
- Keep retries narrow
- Avoid a daemon in v1

## Open Questions Resolved

- Default runtime mode: browser automation using an existing logged-in Chrome session
- Default code handling: return Stitch-generated code and let the caller adapt it
- Open-source location: `E:\Open_skill`
- Privacy model: public generic layer plus local private adaptation layer

## Recommended Next Step

Write the implementation plan for the public skill skeleton, the local CLI bridge, the browser automation driver, and the validation flow. Then execute that plan in phases while keeping all user-specific configuration outside the repository.
