# Trace skills and Claude Code plugin

The [Trace](https://usetrace.si) plugin for Claude Code includes 13 `/trace:*` commands, a `/trace:menu` router and a local-only session hint. Seven portable `SKILL.md` skills work with **Claude Code, Codex, Cursor, OpenCode, GitHub Copilot CLI and Antigravity**.

Trace records every coding-agent turn in a local `.trace/` store inside your Git repository. The skills teach an agent *when* and *how* to use that record through the `trace`, `trace-brain` and `trace-graph` command-line tools: to explain why a line exists, recall earlier decisions, check what a change affects, hand work to another agent, and review it.

This checkout targets **0.0.4 (unreleased)**. The plugin and skills need the Trace CLI. [Install Trace](#install-the-trace-cli) first, or let `/trace:setup` show you how. The published CLI may lack the new [review readiness](#check-review-readiness) commands.

## Install in Claude Code

In a Claude Code session:

```text
/plugin marketplace add UseTrace-SI/trace-skills
/plugin install trace@usetrace
```

On Claude Code 2.1.275 or later, one line does both:

```text
/plugin install trace --marketplace UseTrace-SI/trace-skills
```

Then run `/trace:setup` in a Git repository. It checks for the `trace` CLI, shows the install command if the CLI is missing, and sets the repository up for Claude Code only after you agree.

From a shell, the same steps are `claude plugin marketplace add UseTrace-SI/trace-skills` and `claude plugin install trace@usetrace`. To update or remove the plugin:

```sh
claude plugin marketplace update usetrace
claude plugin update trace@usetrace      # restart Claude Code to apply
claude plugin uninstall trace@usetrace
claude plugin marketplace remove usetrace
```

Removing the plugin leaves Trace itself alone. `trace uninstall` removes Trace's hooks from a repository, and keeps the recorded history unless you add `--purge`.

## What the plugin adds

### Commands

Start with `/trace:menu` whenever you are unsure which of the 13 commands fits.

| Command | What it does |
| --- | --- |
| `/trace:menu [intent]` | Zero-memorization command center and workflow router. Inspects current repo state, recommends next actions, displays the grouped `/trace:*` cheat sheet, or runs matching read-only workflows. Read-only. |
| `/trace:setup` | Checks that the `trace` CLI is installed (including Homebrew and `TRACE_INSTALL_DIR` locations) and shows install steps if it is not. After you agree, runs `trace init --agent claude-code`, verifies the result, and optionally registers Brain and Graph MCP servers. |
| `/trace:status` | Reports whether Trace is installed, initialized and recording Claude Code turns here, from `trace status`, `trace doctor`, `trace companions status` and Claude settings (including user-level hooks before a repo store exists). Read-only. |
| `/trace:context [query \| file]` | Recalls Trace history, Trace Brain memories and code context progressively (`brain_search(compact=true)` -> `brain_get`, `trace context`, `graph_context`, `brain_check_stale`) with untrusted-data framing. Read-only. |
| `/trace:why <file>:<line>` | Checks the saved line or committed evidence with `trace explain`. Separates a local step from a shared claim. With only a file, it starts from `trace blame`. Read-only. |
| `/trace:impact [symbol \| changes]` | Checks direct callers (`graph_neighbors`), transitive blast radius (`graph_impact`), local diff impact (`trace-graph inspect changes`) and stale architectural facts (`brain_check_stale`). Read-only. |
| `/trace:remember <note>` | Confirms note text and scope, reminds about `<private>` redaction, and saves a redacted project decision to Trace Brain (`trace-brain remember`), with an optional stale-fact check. |
| `/trace:trail [list \| create \| show \| findings \| gate]` | Inspects or manages Trace goal trails, checks a strict gate at the current commit and confirms before any mutating action. |
| `/trace:verify [BASE..HEAD]` | Reports readiness for review, missing checks, findings and evidence for a committed change. Read-only. |
| `/trace:review [staged \| rev \| pr-url]` | Previews a redacted multi-agent code review plan with `trace review --no-launch`, confirms reviewer/judge agents before launching, and supports `--with-provenance`, `--with-impact` and `github-request --preview`. |
| `/trace:resume [step, session or branch]` | Reads the latest or selected handoff with `get_brief` or `trace brief --json`. For branches it uses `trace resume --preview --no-rewind`. Leaves open turns and files alone. |
| `/trace:rewind <step> \| undo [step]` | Previews the files a rewind (or `--undo [step]`) would change, asks you to confirm, then restores them with `trace rewind --expect-plan`. |
| `/trace:undo` | Inspects `trace op log`, previews the last reversible local operation with `trace undo --dry-run`, asks you to confirm, then runs `trace undo`. |

`/trace:setup`, `/trace:remember`, `/trace:trail`, `/trace:review`, `/trace:rewind` and `/trace:undo` change state or launch external agents, so they set `disable-model-invocation: true` and only you can start them. Claude cannot invoke them on its own.

`trace doctor` looks for capture hooks inside the repository only. If you record Claude Code through user-level hooks (`trace setup --agent claude-code`), it reports `agent integration installed` as failed and suggests `trace init`. `/trace:status` and `/trace:setup` treat that result as expected and do not suggest `trace init`, which would add a second set of capture hooks.

### Check review readiness

Use `/trace:verify` for the commits on your branch or `/trace:verify HEAD~1..HEAD` for the last commit. The workflow runs `trace verify --json` and pins `trace evidence list --rev "BASE..HEAD" --json` to the two commit IDs in that report. It excludes uncommitted edits and does not launch reviewers, run checks or contact live CI.

Exit **0** means ready for review. Exit **2** includes a report explaining why the change is pending, blocked or unverified. Exit **1** means the command failed. Shared passes and approvals cannot prove readiness. Check the source and revision of each claim. A ready report grants no merge or deployment approval.

For a specific trail, `/trace:trail gate <id>` runs `trace trail gate --strict --json -- TRAIL_ID` against the current Git head. Exit **2** includes the case where nothing was required. On an older CLI, check `trace verify --help`, `trace evidence list --help` and `trace trail gate --help`. If a required capability is missing, the workflow stops instead of relaxing the gate.

### Skills

Claude loads a skill on its own when a task matches its description. Each one is also available as a command, for example `/trace:trace-why`.

| Skill | Use it for |
| --- | --- |
| [`trace-guide`](skills/trace-guide/SKILL.md) | Portable discovery and workflow router for choosing between Trace history, line provenance, project memory, code graph, goal trails, multi-agent reviews and safe recovery across all supported agents. |
| [`trace-context`](skills/trace-context/SKILL.md) | Recalling history, decisions and code context before starting work. Progressive-disclosure memory recall (`brain_search` with `compact: true`, then `brain_get`), `trace context`, `get_session_tree`, untrusted-data and `poison_warnings` defence, stale-decision checks (`brain_check_stale`) and `<private>` privacy hygiene. |
| [`trace-why`](skills/trace-why/SKILL.md) | Explaining *why* a line or file exists (`trace why`, `trace blame`), across Git rebases, squashes and reformatting. |
| [`trace-impact`](skills/trace-impact/SKILL.md) | Checking callers, transitive impact, dead code and boundaries before changing shared symbols (`trace-graph` `neighbors`, `impact`, `inspect`, `compare`, `freshness`/`graph_refresh`/`--auto-refresh`, `graph_report`), and `trace-brain facts check-stale` / `brain_check_stale`. |
| [`trace-handoff`](skills/trace-handoff/SKILL.md) | Handing work to another agent, session or worktree, and rewinding safely (`trace resume <step\|session\|branch> --agent ...`, `trace rewind` and `--undo` with `--expect-plan`). |
| [`trace-review`](skills/trace-review/SKILL.md) | Independent multi-agent reviews with `--no-launch` previews, judge consolidation, prompt provenance, and PR Markdown, SARIF or `github-request --preview` output (`trace review`). |
| [`trace-verify`](skills/trace-verify/SKILL.md) | Checking exact-commit review readiness, evidence, test gaps and strict trail gates without starting a review. |

### Session hint

When a session starts, the plugin prints one line in two cases: the `trace` CLI is not on `PATH` (detecting off-PATH installs in `TRACE_INSTALL_DIR`, `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin` and `/home/linuxbrew/.linuxbrew/bin`), or the current Git repository has no Trace store yet. In every other case it prints nothing.

The hook is a short POSIX shell script, [`hooks/session-start.sh`](hooks/session-start.sh). It only reads local state. It does not use the network, write files, install anything or run the `trace` CLI, and it always exits successfully, so it cannot hold up a session. It checks for a real Git worktree (`.git/HEAD` or a `.git` file starting with `gitdir: `), honors `CLAUDE_CONFIG_DIR` only when absolute, stays silent outside Git repositories or when Trace's user-level Claude Code hooks are installed (`trace setup`), and stays silent on systems other than macOS and Linux.

To turn the hint off, set `TRACE_PLUGIN_NO_HINT=1` in your shell environment or in the `env` block of your Claude Code settings:

```json
{
  "env": {
    "TRACE_PLUGIN_NO_HINT": "1"
  }
}
```

In `~/.claude/settings.json` that silences it everywhere. In a repository's `.claude/settings.local.json` it silences it for that repository only.

### What the plugin leaves out, and why

- **No capture hooks.** `trace init --agent claude-code` writes Trace's capture hooks into `.claude/settings.local.json`, and `trace setup` writes them into your user settings. If the plugin shipped the same hooks, every Claude Code event in such a repository would reach Trace twice, and nothing guarantees that the duplicates are merged. Recording is therefore switched on explicitly, with `/trace:setup`.
- **No MCP server.** `trace mcp` exits with an error in a repository that is not initialized, and `trace init` already registers the `trace` server in the project's `.mcp.json`. A server declared by the plugin would fail in every repository without Trace and duplicate the tools in every repository with it. `/trace:setup` can also register the Trace Brain and Trace Graph servers if you want them.
- **No silent installs and no pre-approved tools.** Nothing in the plugin downloads or installs software. No command or skill pre-approves a tool, so Claude Code asks for permission the way it normally does.

## Install the Trace CLI

```sh
curl -fsSL https://usetrace.si/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
```

Or install via Homebrew on macOS and Linux:

```sh
brew tap UseTrace-SI/tap && brew install trace
```

The shell installer supports macOS and Linux on Intel and ARM, and needs `curl`, `tar` and either `shasum` or `sha256sum`. It installs `trace`, `trace-brain`, `trace-graph` and the `trc` alias into `$HOME/.local/bin` and verifies their checksums. Set `TRACE_INSTALL_DIR` to use another directory. On Windows, the PowerShell installer (`irm https://usetrace.si/install.ps1 | iex`) installs the same programs into `%LOCALAPPDATA%\Programs\Trace\bin` without changing `PATH` unless `-AddToPath` is passed; Windows is a preview. macOS ships an unrelated `trace` command of its own, so keep the install directory ahead of the system directories on `PATH`, as the `export` line above does. Trace itself needs Git, because it records only inside Git repositories.

To build the CLI from source instead, clone [trace-cli](https://github.com/UseTrace-SI/trace-cli) and run `make build`, which needs Go 1.26.0 or newer. That writes `bin/trace` inside the clone, so put that file on `PATH` yourself. It does not build Trace Brain or Trace Graph, which the `trace-context` and `trace-impact` skills use. Those come with the installer, or from `make companions` when clones of trace-brain and trace-graph sit next to the trace-cli clone.

Then tell Trace which agent to record, in each Git repository you work in:

```sh
trace init --agent claude-code
```

The table below lists the name to use for other agents.

## Install the skills in other agents

The skills use the open [Agent Skills](https://agentskills.io/specification) format: one folder per skill with a `SKILL.md` inside. Any agent that reads that format can use them. Copy the folders under `skills/` into a directory your agent reads:

```sh
git clone https://github.com/UseTrace-SI/trace-skills.git trace-skills

# For one project (run in the project root):
mkdir -p .agents/skills
cp -R trace-skills/skills/. .agents/skills/

# Or for every project on this machine:
mkdir -p ~/.agents/skills
cp -R trace-skills/skills/. ~/.agents/skills/
```

A project's `.agents/skills/` is read by every agent in this table except Claude Code. `~/.agents/skills/` is read by all of them except Claude Code and Antigravity. Each agent also has directories of its own:

| Agent | Project directories | User directories | Record its turns with |
| --- | --- | --- | --- |
| Claude Code | the plugin above, or `.claude/skills/` | `~/.claude/skills/` | `trace init --agent claude-code` |
| Codex | `.agents/skills/` | `~/.agents/skills/` | `trace init --agent codex` |
| Cursor | `.agents/skills/`, `.cursor/skills/` | `~/.agents/skills/`, `~/.cursor/skills/` | `trace init --agent cursor` |
| OpenCode | `.agents/skills/`, `.opencode/skills/`, `.claude/skills/` | `~/.agents/skills/`, `~/.config/opencode/skills/`, `~/.claude/skills/` | `trace init --agent opencode` |
| GitHub Copilot CLI | `.agents/skills/`, `.github/skills/`, `.claude/skills/` | `~/.agents/skills/`, `~/.copilot/skills/` | `trace init --agent copilot` |
| Antigravity | `.agents/skills/` | `~/.gemini/config/skills/` | `trace init --agent agy` |

The directories come from each agent's documentation, read on 2026-12-06: [Claude Code](https://code.claude.com/docs/en/skills), [Codex](https://learn.chatgpt.com/docs/build-skills), [Cursor](https://cursor.com/docs/skills), [OpenCode](https://opencode.ai/docs/skills/), [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills) and [Antigravity](https://antigravity.google/docs/skills/). For an agent that is not listed, use the skills directory its documentation names.

A copy install gives you the seven skills. The `/trace:*` commands and the session hint belong to the Claude Code plugin. Pull this repository and copy again to update installed skills.

## Compatibility

The table summarizes prior compatibility checks. The new verification workflow has not been exercised in live agent sessions.

| Agent | Skills | `/trace:*` commands | Session hint | How it was checked |
| --- | --- | --- | --- | --- |
| Claude Code, plugin | yes | yes | yes | `claude plugin validate --strict`, installs from a local folder and from a Git clone of the marketplace, and the session hook in `claude -p` sessions, all on Claude Code 2.1.337 |
| Claude Code, copy install | yes | no | no | documentation |
| Codex | yes | no | no | documentation |
| Cursor | yes | no | no | documentation |
| OpenCode | yes | no | no | documentation |
| GitHub Copilot CLI | yes | no | no | documentation |
| Antigravity | yes | no | no | documentation |

"Documentation" means that the skills directory was taken from the agent's documentation and that the skills follow the Agent Skills format. The skills were not run inside that agent.

- **Trace.** The validator checks `trace` commands, flags and agent names against [trace-cli's capability list](scripts/capabilities.json), which covers published binaries and the next release. The `trace-brain`, `trace-graph` and MCP tool names were checked against binaries built from source.
- **Claude Code.** Checked on Claude Code 2.1.337. The one-line `--marketplace` install needs 2.1.275 or later.
- **Operating systems.** The shell installer supports macOS and Linux, and the PowerShell installer supports Windows (preview). The session hint runs on macOS and Linux and stays silent elsewhere.

## Versioning

The `version` field in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) tracks the target Trace release. Claude Code compares that field to decide whether an installed plugin is out of date, so every change that should reach users raises it and adds a section to [CHANGELOG.md](CHANGELOG.md).

## Repository layout

```text
.claude-plugin/   plugin manifest, marketplace manifest and icon
commands/         slash commands of the Claude Code plugin
hooks/            the session hint
skills/           the portable skills, one folder each
scripts/          the validator and the tests that CI runs
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). In short: every command, flag and tool name you write has to be checked against a real binary, and these have to pass:

```sh
python3 scripts/validate.py
python3 -m unittest discover -s scripts -p 'test_*.py'
sh scripts/test-session-start.sh
```

## Security

Do not open a public issue for a vulnerability. Report it privately as described in [SECURITY.md](SECURITY.md).

## License

[Apache-2.0](LICENSE)
