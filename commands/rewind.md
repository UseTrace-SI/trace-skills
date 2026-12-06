---
description: Restore working tree files to an earlier Trace step, with a preview and an explicit confirmation first.
argument-hint: "<step> | undo"
disable-model-invocation: true
---

# Rewind to a recorded step

Target: `$ARGUMENTS`

A rewind rewrites files in the working tree. Never skip the preview or the confirmation.

1. If no step was given, run `trace log` and ask which step to restore.
2. Preview the change:

   ```sh
   trace rewind <step> --dry-run --json
   ```

   Show the user the `changed` files and keep the `plan_id`.
3. Ask the user to confirm. Stop if they do not.
4. Apply exactly the plan that was previewed:

   ```sh
   trace rewind <step> --expect-plan <plan_id>
   ```

   Trace saves a safety step before it writes, and prints `Undo with: trace rewind --undo <n>`. Pass that line on to the user.

If the target is `undo`, preview with `trace rewind --undo --dry-run`, confirm with the user, then run `trace rewind --undo`. It restores the files as they were before the last rewind.

If the user wants only some paths restored, add `--files '<glob>'` to both the preview and the apply command.

If `trace` is missing, or it fails with `trace is not initialized`, say so and point to `/trace:setup`.
