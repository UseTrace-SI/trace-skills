---
name: trace-review
description: Run independent, sandboxed multi-agent code reviews with optional judge consolidation, prompt provenance, and PR Markdown or SARIF output.
---

# Trace Multi-Agent Code Review

Use this skill before opening a pull request or merging complex AI-generated changes.

## Commands

- **Preview the redacted review plan (no agents launched):**
  ```sh
  trace review --agents claude-code,codex --no-launch
  ```
- **Run independent reviewers with a judge and prompt provenance:**
  ```sh
  trace review --agents claude-code,codex --judge codex --with-provenance --format markdown
  ```
- **Review staged changes as SARIF 2.1.0 for CI / IDE diagnostics:**
  ```sh
  trace review --staged --agents claude-code,codex --format sarif
  ```
