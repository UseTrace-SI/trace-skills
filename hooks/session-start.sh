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
# be plain ASCII without double quotes, backslashes or percent signs.
hint() {
  printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$1" "$1"
  exit 0
}

[ -z "${TRACE_PLUGIN_NO_HINT:-}" ] || exit 0

# The Trace installer supports macOS and Linux. Stay silent everywhere else
# (Git Bash on Windows, for example) instead of suggesting steps that cannot
# work there.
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
  if [ -n "${HOME:-}" ] && [ -x "$HOME/.local/bin/trace" ]; then
    hint 'Trace: the trace CLI is installed in ~/.local/bin, but PATH does not find it there. Run /trace:setup for the fix.'
  fi
  hint 'Trace: the trace CLI was not found on PATH. Run /trace:setup for install steps (nothing is installed automatically).'
fi

# Find the enclosing Git work tree without starting git.
dir=${CLAUDE_PROJECT_DIR:-$PWD}
root=
while [ -n "$dir" ]; do
  if [ -e "$dir/.git" ]; then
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
# their own when a session starts, so there is nothing to suggest.
if [ -n "${CLAUDE_CONFIG_DIR:-}" ]; then
  settings=$CLAUDE_CONFIG_DIR/settings.json
elif [ -n "${HOME:-}" ]; then
  settings=$HOME/.claude/settings.json
else
  settings=
fi
if [ -n "$settings" ] && [ -f "$settings" ] && grep -q 'hook claude-code SessionStart' "$settings" 2>/dev/null; then
  exit 0
fi

hint 'Trace: this repository is not set up for Trace yet. Run /trace:setup to start recording Claude Code turns here (it asks before changing anything).'
