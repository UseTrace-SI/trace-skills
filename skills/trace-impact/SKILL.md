---
name: trace-impact
description: Inspect callers, transitive impact, dead code, architectural boundaries and SCIP symbol graphs with Trace Graph before editing shared code. Use before renaming a symbol, changing a function signature, deleting code or refactoring a shared module, and when judging how far a change reaches.
license: Apache-2.0
compatibility: Requires the trace-graph CLI, which the Trace installer includes. The stale-decision check also needs trace-brain.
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
   `--direction` is `callers`, `callees` or `both`. `--depth` goes from 1 to 20 and defaults to 3. The `trace` MCP server offers a narrower form of this query as the `graph_impact` tool, with the arguments `symbol`, `direction` (`callers` or `callees`) and `depth` (1 to 10). The tool ignores any other `direction` or `depth` without an error and answers with the defaults, callers at depth 3. Use the CLI for `both` or a larger depth.
3. **Inspect local diff impact & boundaries before committing:**
   ```sh
   trace-graph inspect changes
   trace-graph compare --base main --head HEAD --detect-renames
   ```
   `trace-graph inspect dead-code` lists symbols with no callers, and `trace-graph inspect boundaries` lists module boundaries and the calls that cross them.
4. **Verify whether architectural facts became stale:**
   ```sh
   trace-brain facts check-stale --json
   ```

## Requirements

- The `trace-graph` CLI on `PATH`, run from the root of the repository. In a repository that Trace records, the graph lives in `.trace/graph/`.
- If `trace-graph` is not found, Trace is not installed. Tell the user. The installer for macOS and Linux is `curl -fsSL https://usetrace.si/install.sh | sh`. In Claude Code with the Trace plugin, `/trace:setup` walks through it.
- Do not install Trace on your own. Leave that decision to the user.
