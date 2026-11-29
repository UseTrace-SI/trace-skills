---
name: trace-why
description: Trace any line or file back to the exact AI agent session, prompt, and reasoning that produced it—even across Git rebases, squashes, and reformatting.
---

# Trace Line Provenance (`trace why` / `trace blame`)

Use this skill when investigating unfamiliar code, debugging regressions, or reviewing AI-generated changes.

## Commands

- **Explain a specific line (with conversation messages):**
  ```sh
  trace why --messages path/to/file.go:42
  ```
- **Machine-readable provenance (includes `confidence` and `rewrite_chain`):**
  ```sh
  trace why --json path/to/file.go:42
  ```
- **Summarize attribution for every line of a file:**
  ```sh
  trace blame path/to/file.go
  ```
- **Inspect the full keyframe & diff for a step:**
  ```sh
  trace show <step>
  trace diff <stepA> <stepB>
  ```

## Guidelines

- Lines marked `normalized` matched after formatting changes (e.g. `gofmt` / `prettier`).
- Never invent an agent attribution for lines reported as uncertain.
