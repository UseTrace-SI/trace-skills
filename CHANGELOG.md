# Changelog

Notable changes to the Trace skills and the Claude Code plugin. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html). The version is the `version` field in `.claude-plugin/plugin.json`.

## [Unreleased]

### Changed

- `trace-review` clarifies that `trace review github-request` requires a report generated with `--github-pr-url` or `--github-pr`, and removes retired VS Code extension command names.
- `trace-impact` aligns `graph_impact` documentation with the updated `trace` and `trace-graph` MCP tools (`callers`, `callees`, `both`, depth 1–20).
- `hooks/session-start.sh` skips checking user Claude settings when neither `CLAUDE_CONFIG_DIR` nor `HOME` is set.
- Added repository-local `SECURITY.md` and documented Homebrew (`UseTrace-SI/tap`) and Windows install options in `/trace:setup` and `README.md`.

## [0.0.1] - 2026-12-09

The first version of the Trace plugin for Claude Code, prepared for the Trace 0.0.1 release.

### Added

- Claude Code plugin `trace` and marketplace `usetrace` (`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, icon). Install with `/plugin marketplace add UseTrace-SI/trace-skills` and `/plugin install trace@usetrace`.
- Slash commands:
  - `/trace:setup` checks for the `trace` CLI, shows the install command if it is missing, and runs `trace init --agent claude-code` only after the user agrees.
  - `/trace:status` reports install, capture and companion state. It is read-only. With user-level capture hooks it does not pass on the `trace init` advice that `trace doctor` prints, and neither does `/trace:setup`.
  - `/trace:why` explains a line from the agent turn recorded for it.
  - `/trace:resume` loads a recorded handoff into the current session without rewinding files or starting another agent.
  - `/trace:rewind` previews a rewind, asks for confirmation, applies exactly the previewed plan, and can undo it.
- A `SessionStart` hint that prints one line when the `trace` CLI is not on `PATH` or the repository has no Trace store. It reads local state only and can be turned off with `TRACE_PLUGIN_NO_HINT=1`. The hint and `/trace:setup` do not mistake the `trace` command that macOS ships for the Trace CLI.
- `scripts/validate.py`, a dependency-free validator for the manifests, skills, commands, hook, Markdown links, documentation coverage and release hygiene, with unit tests in `scripts/test_validate.py`. It fails when the session hint is missing, and when the hook script names a network or file-changing command, with or without a path in front.
- `scripts/test-session-start.sh`, which tests the session hint in 20 situations and checks that it never writes a file or runs `trace`. Two of the situations need a `/usr/bin/trace` and are skipped where there is none.
- A CI workflow with read-only permissions. It runs the validator, its tests, the hook tests and ShellCheck on Linux and macOS, and `claude plugin validate --strict` with a pinned Claude Code version.
- `CONTRIBUTING.md`, this changelog and a `.gitignore` that keeps local Trace state out of the repository.

### Changed

- Every skill description now says when to use the skill. Every skill has `license` and `compatibility` fields, and a Requirements section that says what to do when Trace is missing or the repository is not initialized.
- `trace-context` documents the CLI fallback (`trace-brain recall`, `trace-brain get`), the sections of the `trace context` result and the `get_context` MCP tool.
- `trace-why` documents the `why_line` MCP tool, the confidence values and the three answers that have no step (`present at baseline`, `edited by you` and `origin uncertain`).
- `trace-impact` documents the `--direction` and `--depth` values, the `graph_impact` MCP tool with its narrower limits, and `trace-graph inspect dead-code` and `inspect boundaries`.
- `trace-handoff` says what `--no-launch`, `--no-rewind` and `--fork` do, how a branch name is resolved, and adds `trace rewind --undo` and the `--dry-run --json` plus `--expect-plan` flow.
- `trace-review` notes that `--format markdown` and `--format sarif` cannot be combined with `--no-launch`.
- The README covers the plugin install, the copy install for seven agents with their skills directories, a compatibility table and versioning.

### Design decisions

- The plugin ships no capture hooks. `trace init` and `trace setup` install them, and a second copy from the plugin would send every Claude Code event to Trace twice.
- The plugin declares no MCP server. `trace mcp` fails in a repository that is not initialized, and `trace init` already registers the `trace` server for the project.
- Nothing installs software or pre-approves a tool. `/trace:setup` and `/trace:rewind` can be started only by the user.
