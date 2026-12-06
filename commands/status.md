---
description: Show whether Trace is installed, initialized and recording in this repository, and what to fix if it is not.
---

# Trace status

Report the state of Trace in the current repository. Every command here is read-only. Do not run anything that changes state.

1. Run `command -v trace`. If it prints nothing, or a path in a system directory such as `/usr/bin` on macOS (macOS ships an unrelated `trace` command), say that the Trace CLI is not on `PATH`, point to `/trace:setup`, and stop.
2. Run:

   ```sh
   trace version
   trace status
   ```

   If `trace status` fails with `not inside a git repository` or `trace is not initialized`, report that in one sentence, point to `/trace:setup`, and stop.
3. Run:

   ```sh
   trace doctor
   trace companions status
   grep -l 'hook claude-code' "$(git rev-parse --show-toplevel)/.claude/settings.local.json" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json" 2>/dev/null
   ```

   `grep` lists each settings file that holds Trace's capture hooks for Claude Code. Go by what it prints, not by its exit status. If it lists none, the repository is initialized but Claude Code turns are not being recorded here.

   `trace doctor` looks for capture hooks inside the repository only. If `grep` listed the user settings file and not the project file, the hooks are user-level ones from `trace setup` or `trace enable`: turns are recorded, yet `trace doctor` marks `agent integration installed` as failed, prints `run: trace init --agent NAME` next to it, ends with `doctor found issues` and exits with status 1. That result is expected in this setup.
4. Summarize in a short list:
   - the CLI version and the repository path;
   - whether the daemon is up, the latest step, pending events and the store size, all from `trace status`;
   - whether Claude Code turns are recorded here, and `/trace:setup` as the fix if they are not;
   - every `trace doctor` check that did not pass, with the one command that addresses it. The exception is `agent integration installed` with user-level hooks, as described in step 3: say that Claude Code is recorded through the user-level hooks and that the check does not see them, and do not recommend `trace init`, which would add a second set of capture hooks in the project;
   - whether Trace Brain and Trace Graph are ready, from `trace companions status`.

If the user wants to see recent activity, `trace log` lists the recorded steps with their time, agent, number of changed files and prompt.
