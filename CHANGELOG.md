# Changelog

Notable changes to the Trace skills and the Claude Code plugin. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html). The version is the `version` field in `.claude-plugin/plugin.json`.

## [0.0.4] - unreleased

### Added

- Read-only `/trace:verify [BASE..HEAD]`, the portable [`trace-verify`](skills/trace-verify/SKILL.md) skill and menu routing for review readiness. They inspect evidence for the exact commit, distinguish shared claims from required checks and explain negative reports on exit 2.

### Changed

- The line lookup guides can preview the GitHub workflow for future squash merges when requested. Setup and publishing remain separate actions.

- `/trace:why` and the portable line skill now distinguish saved lines from committed claims, disclose uncertainty and only request conversation messages on demand. A file revert preview leaves the checkout alone.

- `/trace:resume` and the portable handoff skill now use `get_brief` or `trace brief` to catch up. Branch inspection uses `--preview --no-rewind` so it leaves the recorder and the last prepared context alone. Older CLIs fall back to read-only history commands.
- `/trace:trail gate <id>` uses `--strict` at the current Git head. A trail with no required checks cannot pass. The workflow stops if the installed CLI lacks strict gates.

## [0.0.3] - unreleased

### Changed

- `scripts/validate.py` checks every `trace` command, flag and agent name in the skills, commands and documentation against `scripts/capabilities.json`, trace-cli's list of what each release has.

### Removed

- Gemini CLI from the lists of agents. Google discontinued it in favour of Antigravity CLI, and Trace 0.0.3 no longer records it, so `trace init --agent gemini` fails.

## [0.0.2] - 2026-12-16

### Added

- Seven zero-memorization Claude Code slash commands (12 total):
  - `/trace:menu [intent]` — read-only command center and workflow router that inspects local repo state, recommends next actions and shows the grouped `/trace:*` cheat sheet.
  - `/trace:context [query | file]` — read-only progressive-disclosure recall across Trace Brain, Trace history and Trace Graph.
  - `/trace:impact [symbol | changes]` — read-only direct caller, transitive blast radius, local diff impact and stale-fact checks.
  - `/trace:review [staged | rev | pr-url]` — safe multi-agent review workflow (`disable-model-invocation: true`) with `--no-launch` preview, confirmation before launching reviewers/judge, `--with-provenance`, `--with-impact` and `github-request --preview`.
  - `/trace:remember <note>` — saves a redacted project decision to Trace Brain (`disable-model-invocation: true`) after confirming note text and scope.
  - `/trace:trail [list | create | show | findings | gate]` — inspects and manages Trace goal trails (`disable-model-invocation: true`), confirming before mutating actions.
  - `/trace:undo` — inspects `trace op log`, previews `trace undo --dry-run` and applies `trace undo` only after confirmation (`disable-model-invocation: true`).
- Portable discovery skill [`trace-guide`](skills/trace-guide/SKILL.md) (6 skills total) so Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI and Antigravity also get zero-memorization workflow guidance.
- Repository-local `SECURITY.md` and `.gitattributes` (`*.sh text eol=lf`).

### Changed

- Updated all skills and `/trace:setup` with Trace `0.0.2` Homebrew (`UseTrace-SI/tap`) and Windows preview PowerShell (`%LOCALAPPDATA%\Programs\Trace\bin`, `-AddToPath`) install options.
- Broadened prompt-injection untrusted-data framing across `trace-context`, `trace-why`, `trace-handoff`, `/trace:why`, `/trace:resume` and the new commands so all recalled memories and recorded history are treated as untrusted quoted data, with `poison_warnings` flagging detected injection patterns.
- Hardened `trace-review` to advise `--no-launch` preview or explicit user confirmation before launching reviewer/judge agents, document `trace review github-request ... --preview preview.json`, and clarify reviewer agent examples `(e.g. claude-code or codex)`.
- Updated `trace-impact` and `trace-context` to cover `trace-graph` `freshness` / `graph_refresh` / `--auto-refresh` and `trace` MCP `brain_check_stale`, `graph_report` and `get_session_tree` tools, plus alignment of `graph_impact` (`callers`, `callees`, `both`, depth 1–20) and `trace review github-request` PR metadata requirements.
- Pinned `actions/checkout` to its commit SHA in `.github/workflows/ci.yml` and added a `HOOK_SHELL=/bin/bash` pass to CI.
- Tightened `scripts/validate.py` (with unit tests in `scripts/test_validate.py`) to reject CRLF in hook scripts, enforce HTTPS URLs on manifest author/owner/homepage fields, reject unquoted YAML boolean case variants (`True`/`False`/`TRUE`/`FALSE`), require bare unique hostnames in `network.hosts`, require `SECURITY.md`, and catch hook invocations of `trace` via `"$trace_path"` or `trc`.

### Fixed

- `hooks/session-start.sh` now validates a real Git worktree (`.git/HEAD` or a `.git` file beginning with `gitdir: `) instead of any stray `.git` directory, canonicalizes relative or trailing-slash `CLAUDE_PROJECT_DIR`, honors `CLAUDE_CONFIG_DIR` only when absolute (and skips user settings when neither `CLAUDE_CONFIG_DIR` nor `HOME` is set), and probes `/opt/homebrew/bin/trace`, `/usr/local/bin/trace`, `/home/linuxbrew/.linuxbrew/bin/trace` and `TRACE_INSTALL_DIR` in addition to `~/.local/bin/trace`.
- `/trace:setup` now probes Homebrew and `TRACE_INSTALL_DIR` paths before advising installation, checks `trace-brain` and `trace-graph` separately instead of non-portable `command -v trace-brain trace-graph`, guards unset `CLAUDE_CONFIG_DIR`/`HOME`, preserves standalone `.trace-brain/memory.db` precedence when wiring `trace-brain` MCP, and notes `core.hooksPath` manual instructions from `trace init`.
- `/trace:status` now checks user-level Claude settings (guarded against unset `CLAUDE_CONFIG_DIR`/`HOME`) before stopping on `trace is not initialized`, so user-level hook setups are reported accurately without suggesting `/trace:setup`.
- `/trace:rewind` now previews and applies `undo [step]` with `--dry-run --json` and `--expect-plan <plan_id>` and notes that `--files` does not apply to `--undo`.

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
