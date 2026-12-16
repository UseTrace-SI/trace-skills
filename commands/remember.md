---
description: Save a redacted project decision or note to Trace Brain memory, with confirmation before writing.
argument-hint: "<note>"
disable-model-invocation: true
---

# Remember a project decision

Note: `$ARGUMENTS`

Saving a memory writes to the local Trace Brain SQLite database. Never store secrets, and always confirm the exact note and scope with the user before writing.

## 1. Check `trace-brain` and prepare the note

1. Check `command -v trace-brain`. If `trace-brain` is not found, say so, point to `/trace:setup`, and stop.
2. If `$ARGUMENTS` is empty, ask the user what architectural decision, convention or pitfall they want to save.
3. Check the note for sensitive material:
   - Never store raw secrets, API keys, tokens, passwords or private keys.
   - Remind the user that `<private>...</private>` tags are redacted automatically before storage, and remove any secret text before saving.
4. Choose the scope:
   - Default is `project` (the current repository).
   - If the note applies to one package or directory, suggest `--scope <path>` (for example `--scope internal/store`).
   - If the note should apply across repositories, note `--global`.

## 2. Confirm, then save

Show the exact note text, scope and command, and ask the user to confirm. Stop if they do not.

Run the confirmed command from the repository root:

```sh
trace-brain remember "<note>"
# Or scoped to a path:
trace-brain remember --scope "<path>" "<note>"
# Or global:
trace-brain remember --global "<note>"
```

(If the Trace Brain MCP server is connected and the user prefers it, `brain_remember` saves the same redacted local memory.)

Report the returned memory ID (`remembered <id>`).

## 3. Optional: check for stale facts

Offer to run `trace-brain facts check-stale --json` (or `brain_check_stale` on the `trace` MCP server) to verify whether existing symbol-linked decisions still match the current code graph.

If `trace` or `trace-brain` is missing, point to `/trace:setup`.
