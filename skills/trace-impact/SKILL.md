---
name: trace-impact
description: Inspect callers, transitive impact, dead code, architectural boundaries, and SCIP symbol graphs before editing shared code.
---

# Trace Code Graph & Impact Analysis

Use this skill before renaming symbols, changing function signatures, or refactoring shared modules.

## Workflow

1. **Refresh the local graph index (incremental):**
   ```sh
   trace-graph refresh
   ```
   *(Optional: if a compiler SCIP index exists, import it with `trace-graph import-scip index.scip --json`.)*
2. **Check direct callers and transitive impact:**
   ```sh
   trace-graph neighbors SymbolName
   trace-graph impact SymbolName --direction callers --depth 3 --json
   ```
3. **Inspect local diff impact & boundaries before committing:**
   ```sh
   trace-graph inspect changes
   trace-graph compare --base main --head HEAD --detect-renames
   ```
4. **Verify whether architectural facts became stale:**
   ```sh
   trace-brain facts check-stale --json
   ```
