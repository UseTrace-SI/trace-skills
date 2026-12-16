#!/bin/sh
# Tests for hooks/session-start.sh.
#
# Every case runs the hook with an empty environment and a PATH that holds
# only the tools the hook needs, so a trace binary installed on this machine
# cannot leak in. The script also checks that the hook never writes a file and
# never runs the trace CLI.
#
# Usage: sh scripts/test-session-start.sh
# Set HOOK_SHELL to the path of another POSIX shell to run the hook with it.
set -eu

hook_shell=${HOOK_SHELL:-/bin/sh}

here=$(cd "$(dirname "$0")" && pwd)
hook=$here/../hooks/session-start.sh
[ -f "$hook" ] || { printf 'hook not found: %s\n' "$hook" >&2; exit 1; }

tmp=$(mktemp -d "${TMPDIR:-/tmp}/trace-hook-test.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' INT TERM

fails=0
pass() { printf 'ok    %s\n' "$1"; }
fail() {
  printf 'FAIL  %s\n      %s\n' "$1" "$2"
  fails=$((fails + 1))
}

# --- fixtures ---------------------------------------------------------------

link_tool() {
  tool=$(command -v "$1") || { printf 'missing tool: %s\n' "$1" >&2; exit 1; }
  ln -s "$tool" "$2/$1"
}

marker=$tmp/trace-was-run
write_fake_trace() {
  printf '#!/bin/sh\n: > "%s"\n' "$marker" > "$1"
  chmod +x "$1"
}

# PATH without trace.
bin=$tmp/bin
mkdir "$bin"
link_tool uname "$bin"
link_tool grep "$bin"

# PATH with trace.
bin_trace=$tmp/bin-trace
mkdir "$bin_trace"
link_tool uname "$bin_trace"
link_tool grep "$bin_trace"
write_fake_trace "$bin_trace/trace"

# PATH of an unsupported platform, with and without trace.
bin_other=$tmp/bin-other
mkdir "$bin_other"
printf '#!/bin/sh\necho MINGW64_NT-10.0-19045\n' > "$bin_other/uname"
chmod +x "$bin_other/uname"
link_tool grep "$bin_other"

# PATH that reports macOS, to be combined with the real /usr/bin.
bin_darwin=$tmp/bin-darwin
mkdir "$bin_darwin"
printf '#!/bin/sh\necho Darwin\n' > "$bin_darwin/uname"
chmod +x "$bin_darwin/uname"
link_tool grep "$bin_darwin"

# PATH with nothing in it at all.
bin_empty=$tmp/bin-empty
mkdir "$bin_empty"

# Home directories.
home_empty=$tmp/home-empty
mkdir "$home_empty"

home_local=$tmp/home-local
mkdir -p "$home_local/.local/bin"
write_fake_trace "$home_local/.local/bin/trace"

home_local_dir=$tmp/home-local-dir
mkdir -p "$home_local_dir/.local/bin/trace"

custom_install_dir=$tmp/custom-install
mkdir "$custom_install_dir"
write_fake_trace "$custom_install_dir/trace"

custom_install_dir_subdir=$tmp/custom-install-dir
mkdir -p "$custom_install_dir_subdir/trace"

custom_install_symlink=$tmp/custom-install-symlink
mkdir "$custom_install_symlink"
ln -s "$custom_install_dir/trace" "$custom_install_symlink/trace"

settings='{"hooks":{"SessionStart":[{"hooks":[{"command":"/opt/trace/bin/trace hook claude-code SessionStart","type":"command"}]}]}}'
home_global=$tmp/home-global
mkdir -p "$home_global/.claude"
printf '%s\n' "$settings" > "$home_global/.claude/settings.json"

home_other_hooks=$tmp/home-other-hooks
mkdir -p "$home_other_hooks/.claude"
printf '%s\n' '{"hooks":{"SessionStart":[{"hooks":[{"command":"echo hello","type":"command"}]}]}}' > "$home_other_hooks/.claude/settings.json"

config_global=$tmp/config-global
mkdir "$config_global"
printf '%s\n' "$settings" > "$config_global/settings.json"

# Projects.
repo_plain=$tmp/repo-plain
mkdir -p "$repo_plain/.git" "$repo_plain/src/pkg"
printf 'ref: refs/heads/main\n' > "$repo_plain/.git/HEAD"
mkdir -p "$repo_plain/relative-config"
printf '%s\n' "$settings" > "$repo_plain/relative-config/settings.json"

repo_ready=$tmp/repo-ready
mkdir -p "$repo_ready/.git" "$repo_ready/.trace" "$repo_ready/src/pkg"
printf 'ref: refs/heads/main\n' > "$repo_ready/.git/HEAD"
: > "$repo_ready/.trace/trace.db"

repo_worktree=$tmp/repo-worktree
mkdir "$repo_worktree"
printf 'gitdir: /somewhere/else/.git/worktrees/x\n' > "$repo_worktree/.git"

repo_spaces="$tmp/repo with spaces"
mkdir -p "$repo_spaces/.git"
printf 'ref: refs/heads/main\n' > "$repo_spaces/.git/HEAD"

stray_git=$tmp/stray-git
mkdir -p "$stray_git/.git" "$stray_git/sub"

bogus_git_file=$tmp/bogus-git-file
mkdir -p "$bogus_git_file/sub"
printf 'not a gitdir pointer\n' > "$bogus_git_file/.git"

no_repo=$tmp/no-repo
mkdir -p "$no_repo/deep/down"

# --- helpers ----------------------------------------------------------------

# run_hook PATH HOME PROJECT_DIR [NAME=value ...]
# Leaves the combined stdout and stderr in $out and the exit status in $status.
run_hook() {
  hook_path=$1
  hook_home=$2
  hook_dir=$3
  shift 3
  status=0
  out=$(cd "$hook_dir" && env -i PATH="$hook_path" HOME="$hook_home" CLAUDE_PROJECT_DIR="$hook_dir" "$@" "$hook_shell" "$hook" 2>&1) || status=$?
}

expect_silent() {
  if [ "$status" -eq 0 ] && [ -z "$out" ]; then
    pass "$1"
  else
    fail "$1" "expected no output and status 0, got status=$status output=$out"
  fi
}

# expect_hint NAME TEXT: one line of hook JSON that carries TEXT twice.
expect_hint() {
  lines=$(printf '%s\n' "$out" | wc -l | tr -d ' ')
  want="{\"systemMessage\":\"$2\",\"hookSpecificOutput\":{\"hookEventName\":\"SessionStart\",\"additionalContext\":\"$2\"}}"
  if [ "$status" -eq 0 ] && [ "$lines" -eq 1 ] && [ "$out" = "$want" ]; then
    pass "$1"
  else
    fail "$1" "status=$status lines=$lines output=$out"
  fi
}

snapshot() {
  (cd "$tmp" && find . | sort && find . -type f -exec cksum {} + | sort)
}

missing='Trace: the trace CLI was not found on PATH. Run /trace:setup for install steps (nothing is installed automatically).'
off_path='Trace: the trace CLI is installed in ~/.local/bin, but PATH does not find it ahead of /usr/bin. Run /trace:setup for the fix.'
off_path_custom='Trace: the trace CLI is installed in TRACE_INSTALL_DIR, but PATH does not find it ahead of /usr/bin. Run /trace:setup for the fix.'
not_set_up='Trace: this repository is not set up for Trace yet. Run /trace:setup to start recording Claude Code turns here (it asks before changing anything).'

# If the test host itself has a Homebrew-installed trace binary, the hook's
# static Homebrew probes will find it when PATH omits trace.
host_brew_hint=
for brew_dir in /opt/homebrew/bin /usr/local/bin /home/linuxbrew/.linuxbrew/bin; do
  if [ -f "$brew_dir/trace" ] && [ -x "$brew_dir/trace" ]; then
    host_brew_hint="Trace: the trace CLI is installed in $brew_dir, but PATH does not find it ahead of /usr/bin. Run /trace:setup for the fix."
    break
  fi
done
missing_or_brew=${host_brew_hint:-$missing}

before=$(snapshot)

# --- cases ------------------------------------------------------------------

run_hook "$bin" "$home_empty" "$repo_plain"
expect_hint 'CLI missing: hint' "$missing_or_brew"

run_hook "$bin" "$home_empty" "$no_repo"
expect_hint 'CLI missing outside a repository: hint' "$missing_or_brew"

run_hook "$bin" "$home_local" "$repo_plain"
expect_hint 'CLI installed in ~/.local/bin but not on PATH: hint' "$off_path"

run_hook "$bin" "$home_local_dir" "$repo_plain"
expect_hint 'executable directory ~/.local/bin/trace is ignored: hint' "$missing_or_brew"

run_hook "$bin" "$home_empty" "$repo_plain" TRACE_INSTALL_DIR="$custom_install_dir"
expect_hint 'CLI installed in TRACE_INSTALL_DIR but not on PATH: hint' "$off_path_custom"

run_hook "$bin" "$home_empty" "$repo_plain" TRACE_INSTALL_DIR="$custom_install_dir_subdir"
expect_hint 'executable directory TRACE_INSTALL_DIR/trace is ignored: hint' "$missing_or_brew"

run_hook "$bin" "$home_empty" "$repo_plain" TRACE_INSTALL_DIR="$custom_install_symlink"
expect_hint 'symlinked TRACE_INSTALL_DIR/trace is detected: hint' "$off_path_custom"

run_hook "$bin" "$home_empty" "$repo_plain" TRACE_INSTALL_DIR="custom-install"
expect_hint 'relative TRACE_INSTALL_DIR is ignored: hint' "$missing_or_brew"

run_hook "$bin" "$home_empty" "$repo_plain" TRACE_PLUGIN_NO_HINT=1
expect_silent 'CLI missing, opted out: silent'

run_hook "$bin_trace" "$home_empty" "$repo_plain"
expect_hint 'repository not set up: hint' "$not_set_up"

run_hook "$bin_trace" "$home_empty" "$repo_plain/src/pkg"
expect_hint 'repository not set up, from a subdirectory: hint' "$not_set_up"

run_hook "$bin_trace" "$home_empty" "$repo_worktree"
expect_hint 'linked worktree not set up: hint' "$not_set_up"

run_hook "$bin_trace" "$home_empty" "$repo_spaces"
expect_hint 'path with spaces: hint' "$not_set_up"

run_hook "$bin_trace" "$home_other_hooks" "$repo_plain"
expect_hint 'unrelated user hooks do not hide the hint' "$not_set_up"

run_hook "$bin_trace" "$home_empty" "$repo_plain" TRACE_PLUGIN_NO_HINT=1
expect_silent 'repository not set up, opted out: silent'

run_hook "$bin_trace" "$home_empty" "$repo_ready"
expect_silent 'repository set up: silent'

run_hook "$bin_trace" "$home_empty" "$repo_ready/src/pkg"
expect_silent 'repository set up, from a subdirectory: silent'

run_hook "$bin_trace" "$home_empty" "$no_repo/deep/down"
expect_silent 'not a Git repository: silent'

run_hook "$bin_trace" "$home_empty" "$stray_git"
expect_silent 'stray empty .git directory is not a repository: silent'

run_hook "$bin_trace" "$home_empty" "$stray_git/sub"
expect_silent 'subdirectory under stray empty .git is not a repository: silent'

run_hook "$bin_trace" "$home_empty" "$bogus_git_file/sub"
expect_silent 'bogus .git file without gitdir prefix is not a repository: silent'

run_hook "$bin_trace" "$home_global" "$repo_plain"
expect_silent 'user-level Trace hooks: silent'

run_hook "$bin_trace" "$home_empty" "$repo_plain" CLAUDE_CONFIG_DIR="$config_global"
expect_silent 'user-level Trace hooks in CLAUDE_CONFIG_DIR: silent'

run_hook "$bin_trace" "$home_empty" "$repo_plain" CLAUDE_CONFIG_DIR="relative-config"
expect_hint 'relative CLAUDE_CONFIG_DIR is ignored: hint' "$not_set_up"

run_hook "$bin_trace" "$home_global" "$repo_plain" CLAUDE_CONFIG_DIR="relative-config"
expect_silent 'relative CLAUDE_CONFIG_DIR falls back to HOME: silent'

# Some shells (busybox ash) run their built-in uname whatever PATH says, so a
# different platform cannot be simulated with them.
if [ "$(env -i PATH="$bin_other" "$hook_shell" -c 'uname -s' 2>/dev/null)" = MINGW64_NT-10.0-19045 ]; then
  run_hook "$bin_other" "$home_empty" "$repo_plain"
  expect_silent 'unsupported platform: silent'

  run_hook "$bin_empty" "$home_empty" "$repo_plain"
  expect_silent 'no uname at all: silent'
else
  printf 'skip  unsupported platform cases (%s has a built-in uname)\n' "$hook_shell"
fi

# macOS ships an unrelated trace command in a system directory, which must not
# count as the Trace CLI. These cases run wherever /usr/bin/trace exists.
if [ -f /usr/bin/trace ] && [ -x /usr/bin/trace ]; then
  run_hook "$bin_darwin:/usr/bin" "$home_empty" "$repo_plain"
  expect_hint 'macOS system trace is not the Trace CLI: hint' "$missing_or_brew"

  run_hook "$bin_darwin:/usr/bin" "$home_local" "$repo_plain"
  expect_hint 'macOS system trace shadows ~/.local/bin trace: hint' "$off_path"

  run_hook "$bin_darwin:/usr/bin" "$home_empty" "$repo_plain" TRACE_INSTALL_DIR="$custom_install_dir"
  expect_hint 'macOS system trace shadows TRACE_INSTALL_DIR trace: hint' "$off_path_custom"
else
  printf 'skip  macOS system trace cases (no /usr/bin/trace on this machine)\n'
fi

# Relative and trailing-slash CLAUDE_PROJECT_DIR values are canonicalized.
status=0
out=$(cd "$repo_plain" && env -i PATH="$bin_trace" HOME="$home_empty" CLAUDE_PROJECT_DIR="src/pkg" "$hook_shell" "$hook" 2>&1) || status=$?
expect_hint 'relative CLAUDE_PROJECT_DIR in uninitialized repo: hint' "$not_set_up"

status=0
out=$(cd "$repo_ready" && env -i PATH="$bin_trace" HOME="$home_empty" CLAUDE_PROJECT_DIR="src/pkg" "$hook_shell" "$hook" 2>&1) || status=$?
expect_silent 'relative CLAUDE_PROJECT_DIR in ready repo: silent'

status=0
out=$(cd "$repo_plain" && env -i PATH="$bin_trace" HOME="$home_empty" CDPATH=. CLAUDE_PROJECT_DIR="src/pkg" "$hook_shell" "$hook" 2>&1) || status=$?
expect_hint 'CDPATH=. with relative CLAUDE_PROJECT_DIR in uninitialized repo: hint' "$not_set_up"

status=0
out=$(cd "$repo_ready" && env -i PATH="$bin_trace" HOME="$home_empty" CDPATH=. CLAUDE_PROJECT_DIR="src/pkg" "$hook_shell" "$hook" 2>&1) || status=$?
expect_silent 'CDPATH=. with relative CLAUDE_PROJECT_DIR in ready repo: silent'

status=0
out=$(cd "$repo_plain" && env -i PATH="$bin_trace" HOME="$home_empty" CDPATH="$repo_ready:." CLAUDE_PROJECT_DIR="src/pkg" "$hook_shell" "$hook" 2>&1) || status=$?
expect_hint 'CDPATH pointing at ready repo does not hijack relative CLAUDE_PROJECT_DIR: hint' "$not_set_up"

status=0
out=$(cd "$repo_plain" && env -i PATH="$bin_trace" HOME="$home_empty" CLAUDE_PROJECT_DIR="$repo_plain/" "$hook_shell" "$hook" 2>&1) || status=$?
expect_hint 'trailing slash CLAUDE_PROJECT_DIR in uninitialized repo: hint' "$not_set_up"

status=0
out=$(cd "$repo_ready" && env -i PATH="$bin_trace" HOME="$home_empty" CLAUDE_PROJECT_DIR="$repo_ready/" "$hook_shell" "$hook" 2>&1) || status=$?
expect_silent 'trailing slash CLAUDE_PROJECT_DIR in ready repo: silent'

status=0
out=$(cd "$repo_plain" && env -i PATH="$bin_trace" HOME="$home_empty" CLAUDE_PROJECT_DIR="$tmp/does-not-exist" "$hook_shell" "$hook" 2>&1) || status=$?
expect_silent 'non-existent CLAUDE_PROJECT_DIR: silent'

# The hook falls back to the working directory when Claude Code does not set
# CLAUDE_PROJECT_DIR.
status=0
out=$(cd "$repo_plain/src" && env -i PATH="$bin_trace" HOME="$home_empty" "$hook_shell" "$hook" 2>&1) || status=$?
expect_hint 'no CLAUDE_PROJECT_DIR: uses the working directory' "$not_set_up"

# When neither CLAUDE_CONFIG_DIR nor HOME is set, the hook must not probe /.claude.
status=0
out=$(cd "$repo_plain" && env -i PATH="$bin_trace" CLAUDE_PROJECT_DIR="$repo_plain" "$hook_shell" "$hook" 2>&1) || status=$?
expect_hint 'no HOME and no CLAUDE_CONFIG_DIR: hint without probing root' "$not_set_up"

# Verify static probes for standard Homebrew directories are present.
for brew_dir in /opt/homebrew/bin/trace /usr/local/bin/trace /home/linuxbrew/.linuxbrew/bin/trace; do
  if grep -qF "$brew_dir" "$hook"; then
    pass "probes $brew_dir"
  else
    fail "probes $brew_dir" "missing probe for $brew_dir in $hook"
  fi
done

# --- invariants -------------------------------------------------------------

if command -v python3 >/dev/null 2>&1; then
  run_hook "$bin_trace" "$home_empty" "$repo_plain"
  if printf '%s' "$out" | python3 -c '
import json, sys
event = json.load(sys.stdin)
extra = event["hookSpecificOutput"]
assert extra["hookEventName"] == "SessionStart"
assert event["systemMessage"] == extra["additionalContext"]
assert set(event) == {"systemMessage", "hookSpecificOutput"}
'; then
    pass 'the hint is valid hook JSON'
  else
    fail 'the hint is valid hook JSON' "$out"
  fi
else
  printf 'skip  the hint is valid hook JSON (python3 not found)\n'
fi

if [ "$before" = "$(snapshot)" ]; then
  pass 'the hook wrote nothing'
else
  fail 'the hook wrote nothing' 'files changed under the test directory'
fi

if [ -e "$marker" ]; then
  fail 'the hook never runs trace' 'the fake trace binary was executed'
else
  pass 'the hook never runs trace'
fi

if [ "$fails" -ne 0 ]; then
  printf '%s test(s) failed\n' "$fails"
  exit 1
fi
printf 'all session hook tests passed\n'
