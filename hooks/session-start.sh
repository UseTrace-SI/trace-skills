#!/bin/sh
# Trace plugin for Claude Code: SessionStart hint.
#
# Prints at most one line (as hook JSON) when the trace CLI cannot be found or
# the current Git repository has not been set up for Trace. Prints nothing in
# every other case.
#
# Guarantees: no network access, no writes, no installs and no call into the
# trace CLI or its daemon. It always exits 0, so it can never block a session.
# Set TRACE_PLUGIN_NO_HINT=1 to silence it.

# Emit one hint and stop. The message is embedded in JSON verbatim, so it must
# be a single line of plain ASCII without double quotes or backslashes.
hint() {
  printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$1" "$1"
  exit 0
}

[ -z "${TRACE_PLUGIN_NO_HINT:-}" ] || exit 0

# This POSIX shell hint runs on macOS and Linux. Stay silent elsewhere (Git
# Bash on Windows, for example) where PATH conventions and installer locations
# differ.
os=$(uname -s 2>/dev/null)
case "$os" in
  Linux | Darwin) ;;
  *) exit 0 ;;
esac

trace_path=$(command -v trace 2>/dev/null) || trace_path=

# macOS ships an unrelated trace(1) of its own. Nothing can be installed into
# the system directories there, so a trace found in one is not the Trace CLI.
if [ "$os" = Darwin ]; then
  case "$trace_path" in
    /usr/bin/trace | /usr/sbin/trace | /bin/trace | /sbin/trace) trace_path= ;;
  esac
fi

if [ -z "$trace_path" ]; then
  case "${TRACE_INSTALL_DIR:-}" in
    /*)
      if [ -f "$TRACE_INSTALL_DIR/trace" ] && [ -x "$TRACE_INSTALL_DIR/trace" ]; then
        hint 'Trace: the trace CLI is installed in TRACE_INSTALL_DIR, but PATH does not find it ahead of /usr/bin. Run /trace:setup for the fix.'
      fi
      ;;
  esac
  if [ -n "${HOME:-}" ] && [ -f "$HOME/.local/bin/trace" ] && [ -x "$HOME/.local/bin/trace" ]; then
    hint 'Trace: the trace CLI is installed in ~/.local/bin, but PATH does not find it ahead of /usr/bin. Run /trace:setup for the fix.'
  fi
  if [ -f /opt/homebrew/bin/trace ] && [ -x /opt/homebrew/bin/trace ]; then
    hint 'Trace: the trace CLI is installed in /opt/homebrew/bin, but PATH does not find it ahead of /usr/bin. Run /trace:setup for the fix.'
  fi
  if [ -f /usr/local/bin/trace ] && [ -x /usr/local/bin/trace ]; then
    hint 'Trace: the trace CLI is installed in /usr/local/bin, but PATH does not find it ahead of /usr/bin. Run /trace:setup for the fix.'
  fi
  if [ -f /home/linuxbrew/.linuxbrew/bin/trace ] && [ -x /home/linuxbrew/.linuxbrew/bin/trace ]; then
    hint 'Trace: the trace CLI is installed in /home/linuxbrew/.linuxbrew/bin, but PATH does not find it ahead of /usr/bin. Run /trace:setup for the fix.'
  fi
  hint 'Trace: the trace CLI was not found on PATH. Run /trace:setup for install steps (nothing is installed automatically).'
fi

# Find the enclosing Git work tree without starting git.
dir=${CLAUDE_PROJECT_DIR:-$PWD}
dir=$(CDPATH='' cd -- "$dir" 2>/dev/null && pwd) || exit 0
root=
while [ -n "$dir" ]; do
  if [ -f "$dir/.git/HEAD" ] || { [ -f "$dir/.git" ] && grep -q '^gitdir: ' "$dir/.git" 2>/dev/null; }; then
    root=$dir
    break
  fi
  case "$dir" in
    /) break ;;
    */*)
      dir=${dir%/*}
      [ -n "$dir" ] || dir=/
      ;;
    *) break ;;
  esac
done

# Trace records inside Git repositories only.
[ -n "$root" ] || exit 0

# The repository already has a Trace store.
[ ! -f "$root/.trace/trace.db" ] || exit 0

# User-level capture hooks (trace setup, trace enable) create the store on
# their own when a session starts, so there is nothing to suggest. Match
# trace-cli by honoring CLAUDE_CONFIG_DIR only when it is absolute.
settings=
case "${CLAUDE_CONFIG_DIR:-}" in
  /*) settings=$CLAUDE_CONFIG_DIR/settings.json ;;
  *)
    if [ -n "${HOME:-}" ]; then
      settings=$HOME/.claude/settings.json
    fi
    ;;
esac
if [ -n "$settings" ] && [ -f "$settings" ] && grep -q 'hook claude-code SessionStart' "$settings" 2>/dev/null; then
  exit 0
fi

hint 'Trace: this repository is not set up for Trace yet. Run /trace:setup to start recording Claude Code turns here (it asks before changing anything).'
