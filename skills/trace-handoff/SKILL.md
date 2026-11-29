---
name: trace-handoff
description: Safely rewind, fork, or hand off a coding session across branches and across different AI coding agents (Claude Code, Codex, Cursor, etc.).
---

# Trace Cross-Agent Handoff & Rewind

Use this skill to switch agents mid-task, resume a branch's latest session, or roll back a broken turn safely.

## Commands

- **Preview a handoff without launching or rewinding:**
  ```sh
  trace resume <step|session|branch> --agent codex --no-launch --no-rewind
  ```
- **Resume the latest session on a branch in a new worktree:**
  ```sh
  trace resume feature/auth --agent claude-code --fork --name handoff
  ```
- **Safe rewind preview (always dry-run first):**
  ```sh
  trace rewind <step> --dry-run
  trace rewind <step>
  ```
  *(Trace automatically saves a safety keyframe before modifying any files.)*
