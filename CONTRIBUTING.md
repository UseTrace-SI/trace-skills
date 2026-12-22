# Contributing

Thank you for helping with the Trace skills and the Claude Code plugin. This file says what a change has to satisfy before it can be merged.

## Ground rules

1. **Write only what exists.** Every command, flag, output string and MCP tool name in a skill or command has to be checked against a real `trace`, `trace-brain` or `trace-graph` binary before you write it down. Use `--help`, or run it in a scratch repository. An agent follows these files literally, so a flag that does not exist turns into a failed command for every user. The validator checks `trace` commands, flags and agent names against `scripts/capabilities.json`, a copy of trace-cli's `docs/capabilities.json`; copy it again when you raise the version.
2. **The user stays in control.** Nothing in this repository may install software, initialize a repository, rewind files or start another agent unless the user agreed to that step. Commands that change state set `disable-model-invocation: true` and ask before acting.
3. **No capture hooks and no MCP servers in the plugin.** `trace init` installs both for a repository. The README explains why the plugin leaves them out, and the validator enforces it.
4. **Skills stay portable.** A skill is `skills/<name>/SKILL.md` in the [Agent Skills](https://agentskills.io/specification) format, so the same folder works in the plugin and as a copy in other agents. Anything specific to Claude Code goes into `commands/` or `hooks/`.

## Check your change

These need Python 3.8 or newer and a POSIX shell, and nothing else:

```sh
python3 scripts/validate.py
python3 -m unittest discover -s scripts -p 'test_*.py'
sh scripts/test-session-start.sh
```

If you changed a shell script, also run [ShellCheck](https://www.shellcheck.net/):

```sh
shellcheck hooks/*.sh scripts/*.sh
```

If you have Claude Code, validate the plugin with it and try it in a session without installing it:

```sh
claude plugin validate --strict .
claude plugin validate --strict .claude-plugin/marketplace.json
claude --plugin-dir .
```

If you changed `.github/workflows/`, run [actionlint](https://github.com/rhysd/actionlint) on it. CI runs the validator, the tests, ShellCheck and `claude plugin validate`. It does not run actionlint.

## Writing a skill

- Create `skills/<name>/SKILL.md`. The name is lowercase letters, digits and single hyphens, at most 64 characters, and equals the `name` field.
- The frontmatter may contain only `name`, `description`, `license` and `compatibility`, each as a single-line `key: value` pair. Quote a value that contains `: ` or starts with a special character.
- `description` says what the skill does and when to use it, in at most 1024 characters. Include a "Use when ..." sentence, because agents decide from this text alone whether to load the skill.
- Keep the body under 500 lines, with one `# ` title and a Requirements section like the existing skills have.
- Add a row to the skills table in the README.

## Writing a command

- Create `commands/<name>.md`. It becomes `/trace:<name>` in Claude Code.
- The frontmatter may contain only `description`, `argument-hint` and `disable-model-invocation`. Do not pre-approve tools.
- Set `disable-model-invocation: true` on a command that changes files, settings or Git state, and make it preview and ask before it acts.
- Tell Claude what to do when `trace` is missing or the repository is not initialized. Point to `/trace:setup`.
- Add a row to the commands table in the README.

## Changing the session hint

`hooks/session-start.sh` runs at the start of every session of every user who installed the plugin. It has to stay fast and harmless:

- POSIX `sh` only. `hooks/hooks.json` starts it as `sh "${CLAUDE_PLUGIN_ROOT}/hooks/session-start.sh"; exit 0`. The trailing `exit 0` keeps a shell that cannot start `sh` from reporting a failed hook.
- It reads local state only. It does not use the network, write files or run `trace`.
- It prints at most one line and always exits 0.
- A new case needs a test in `scripts/test-session-start.sh`.
- The validator fails when `hooks/hooks.json` or its `SessionStart` hook is missing, and when the script names a command such as `curl`, `git` or `rm`, with or without a path in front. That check is a lint for honest mistakes, not a sandbox, so review the script by hand as well.

## Versions

- The version lives in `.claude-plugin/plugin.json` and nowhere else. The marketplace entry has no `version` field on purpose.
- Claude Code uses that field to decide whether an installed plugin is out of date. Raise it for every change that should reach users, and add a section to `CHANGELOG.md`.
- Tags and releases are created by the maintainers.

## Commits and pull requests

- Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) prefixes: `feat:`, `fix:`, `docs:`, `ci:`, `build:`, `test:`.
- Turn on the Git hooks once per clone with `git config core.hooksPath .githooks`. AI tools are not credited as co-authors: the hooks remove such lines and CI refuses them.
- Keep one logical change per commit, and say in the pull request how you verified the commands you touched.

## Security

Do not open a public issue for a vulnerability. Report it privately as described in [SECURITY.md](SECURITY.md).

## License

By contributing you agree that your contribution is licensed under the [Apache License 2.0](LICENSE).
