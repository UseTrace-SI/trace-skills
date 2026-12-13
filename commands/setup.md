---
description: Check that the Trace CLI is installed and set this repository up to record Claude Code turns. Asks before changing anything.
disable-model-invocation: true
---

# Set up Trace for Claude Code

Get Trace recording Claude Code turns in the current Git repository. Work through the steps in order. Do not install software, and do not run `trace init`, `trace setup` or `claude mcp add`, unless the user has agreed to that specific step in this conversation.

## 1. Find the CLI

Run `command -v trace`.

- macOS ships an unrelated `trace` command of its own. If the path printed is in a system directory such as `/usr/bin`, that is not the Trace CLI. Do not run it, and treat `trace` as not found.
- For any other path, run `trace version`. The Trace CLI answers with one line that starts with `trace `, followed by its version. If it does, go to step 2. If it does not, treat `trace` as not found.

If `trace` is not found:

1. Run `ls "$HOME/.local/bin/trace"`. That is the installer's default location. If the file exists, Trace is installed but `PATH` does not find it there: the directory is missing from `PATH`, or it comes after the directory of another `trace`. Tell the user to add `export PATH="$HOME/.local/bin:$PATH"` to their shell profile, restart Claude Code, and run `/trace:setup` again. Stop here.
2. Otherwise Trace is not installed. Show the user the installer command and ask them to run it in their own terminal:

   ```sh
   # macOS / Linux
   curl -fsSL https://usetrace.si/install.sh | sh

   # Or via Homebrew (macOS / Linux)
   brew tap UseTrace-SI/tap && brew install trace
   ```

   On Windows (PowerShell):

   ```powershell
   irm https://usetrace.si/install.ps1 | iex
   ```

   Tell them what the shell installer does. It supports macOS and Linux on Intel and ARM, and needs `curl`, `tar` and either `shasum` or `sha256sum`. It downloads `trace`, `trace-brain`, `trace-graph` and the `trc` alias into `$HOME/.local/bin` and verifies their checksums. It needs no sudo and does not edit shell profiles, so `$HOME/.local/bin` has to be on `PATH`. Setting `TRACE_INSTALL_DIR` changes the directory. Trace itself needs Git, because it records only inside Git repositories.

   The alternative is to build the CLI from a clone of https://github.com/UseTrace-SI/trace-cli with `make build`, which needs Go 1.26.0 or newer. That writes `bin/trace` inside the clone and nothing else: the user has to put that file on `PATH`, and it does not build `trace-brain` or `trace-graph`. Those come with the installer, or from `make companions` when clones of trace-brain and trace-graph sit next to the trace-cli clone.

   Run the installer yourself only if the user explicitly asks you to. Otherwise stop here and ask them to run `/trace:setup` again once `trace version` works.

## 2. Check the repository

Run `git rev-parse --show-toplevel`. If it fails, tell the user that Trace records inside Git repositories, and stop.

Then look at the current state. These commands change nothing:

```sh
trace status
grep -l 'hook claude-code' "$(git rev-parse --show-toplevel)/.claude/settings.local.json" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json" 2>/dev/null
```

- `trace status` prints `Repository:`, `Daemon:` and `Latest step:` when the repository is initialized. It fails with `trace is not initialized` when it is not.
- `grep` lists each settings file that already holds Trace's Claude Code capture hooks. The project file is written by `trace init`. The user file is written by `trace setup` or `trace enable`. Go by what it prints, not by its exit status.

Then decide:

- If `grep` listed the user settings file, Trace's user-level hooks already record Claude Code in every Git repository, and Trace creates the store for a repository when a session starts there. Do not add `trace init` on top of them. Say so and go to step 4.
- If the repository is initialized and `grep` listed the project file, Trace is already set up for Claude Code here. Say so and go to step 4.
- Otherwise go to step 3.

## 3. Ask, then initialize

Explain what `trace init --agent claude-code` changes. All of it stays on this machine:

- It creates the `.trace/` store in the repository and adds it to `.git/info/exclude`.
- It writes Claude Code capture hooks to `.claude/settings.local.json`.
- It registers the `trace` MCP server in the project's `.mcp.json`.
- It installs Git `post-commit` and `post-rewrite` hooks.
- It starts the local Trace daemon for this repository, and creates `~/.trace/redaction.key` if that key does not exist yet.

Ask the user whether to go ahead. Mention the alternative once: `trace setup --agent claude-code` puts the capture hooks into the user-level Claude Code settings instead, so sessions in every Git repository are recorded, and `trace setup --agent claude-code --remove` takes them out again. Run only what the user chose. For this repository that is:

```sh
trace init --agent claude-code --if-needed
```

`--if-needed` turns the command into a no-op when the integration is already in place. On success it prints `Trace initialized. claude-code turns will be recorded here.`

## 4. Verify and hand back

Run `trace status` and `trace doctor`, and report the result in a few lines.

If Claude Code is recorded through user-level hooks (the first case in step 2, or `trace setup` chosen in step 3), `trace doctor` reports problems that are expected, because it looks for capture hooks inside the repository only:

- Until the next Claude Code session starts in this repository, there is no store yet. `trace status` says `trace is not initialized`, and `trace doctor` fails several checks and prints `run: trace init` next to them.
- Once the store exists, `trace doctor` still marks `agent integration installed` as failed, prints `run: trace init --agent NAME`, ends with `doctor found issues` and exits with status 1.

Tell the user that these lines are expected with user-level hooks. Do not recommend or run `trace init` because of them: it would add project hooks on top of the user-level ones. Report any other failed check as usual.

If `trace init` ran, also run `git status --short` and tell the user:

- `.claude/settings.local.json` and `.mcp.json` now contain paths for this machine. If Git lists them as new or modified, they should stay out of commits.
- Claude Code loads the capture hooks and the `trace` MCP server when a session starts. They need to start a new session in this repository and approve the `trace` MCP server when Claude Code asks about it.

In every case, mention that `/trace:status` shows the capture state at any time, and that `trace uninstall` removes Trace's hooks from this repository and keeps the recorded history.

## 5. Optional: Brain and Graph tools

`trace init` registers only the `trace` MCP server. Trace Brain and Trace Graph have their own servers with more tools, such as `brain_search`, `brain_get`, `graph_neighbors` and `graph_def`. Offer them only if `command -v trace-brain trace-graph` finds the binaries, and run these only after the user agrees:

```sh
claude mcp add trace-brain -- trace-brain --db "$(git rev-parse --show-toplevel)/.trace/brain/memory.db" mcp
claude mcp add trace-graph -- trace-graph --repo "$(git rev-parse --show-toplevel)" mcp
```

Both land in Claude Code's default `local` scope, which is private to the user in this project. `claude mcp remove trace-brain` and `claude mcp remove trace-graph` undo them.
