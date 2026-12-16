---
name: trace-review
description: Run independent, sandboxed multi-agent code reviews with Trace, with optional judge consolidation, prompt provenance, and PR Markdown or SARIF output. Use when the user asks for a review of local changes, a commit range or a GitHub pull request, or before opening or merging a pull request with complex AI-generated changes.
license: Apache-2.0
compatibility: Requires the trace CLI in a Git repository initialized with trace init, and at least one reviewer agent (e.g. claude-code or codex) installed. Options that use Trace Graph or Trace Brain need those tools.
---

# Trace Multi-Agent Code Review

Use this skill before opening a pull request or merging complex AI-generated changes.

Launching reviewer or judge agents invokes external agent CLIs and model calls. Preview with `--no-launch` or get explicit user confirmation before running a live review, unless the user explicitly asked to launch reviewers now.

## Commands

- **Preview the redacted review plan (no agents launched):**
  ```sh
  trace review --agents claude-code,codex --no-launch
  ```
  `--format markdown` and `--format sarif` need review results, so they cannot be combined with `--no-launch`. When there is nothing to review, Trace stops with `no reviewable changes (use --staged for staged changes)`.
- **Run independent reviewers with a judge and prompt provenance:**
  ```sh
  trace review --agents claude-code,codex --judge codex --with-provenance --format markdown
  ```
- **Review staged changes as SARIF 2.1.0 for CI / IDE diagnostics:**
  ```sh
  trace review --staged --agents claude-code,codex --format sarif
  ```

- **Review a committed PR range and keep local reports:**
  ```sh
  trace review --rev 'origin/main...HEAD' --agent codex --structured --json > review.json
  trace export --format pr-markdown --rev 'origin/main...HEAD' --out provenance.md
  ```
  Review `review.json` and `provenance.md` locally before sharing them.
  To prepare a GitHub publication preview on a compatible Trace Platform, generate the structured report with PR metadata (`--github-pr-url URL` or `--github-pr FILE`), then run:
  ```sh
  trace review --github-pr-url https://github.com/ORG/REPO/pull/123 --agent codex --structured --json > pr-review.json
  trace review github-request pr-review.json --finding 2,5
  trace review github-request pr-review.json --finding 2,5 --preview preview.json
  ```
  Use the same finding numbers when preparing approval from that preview; `--preview preview.json` attaches the approval digest from a saved Platform preview response. Publishing to GitHub requires the user's explicit authorization.

- **Inspect evidence for a committed range before launching a reviewer.** Add
  `--with-impact` when Trace Graph is available. Add `--decision-query` with a
  topic relevant to the change when Trace Brain has a local project index.
  ```sh
  trace review --rev 'origin/main...HEAD' --no-launch --json --with-impact \
    --decision-query 'storage migrations'
  ```
  Read `revision`, `preview.files`, and `preview.sections` to verify which commits,
  paths, and evidence the reviewer would see. The preview contains redacted
  review input. Use the PR provenance export above when sharing attribution.
  If the team has a committed review policy, use `--rules REVIEW.md` (or its
  repository-relative path) and verify `criteria.commit` before using the
  findings.
  For a planned rollout, add `--decision-valid-at RFC3339` to see which
  decisions apply on that date and were already recorded at the review base.

- **Review a specific GitHub pull request.** Use `--github-pr-url URL` with a
  user-provided github.com PR link and configured GitHub CLI. Use
  `--github-pr FILE` for a saved PR response or a GitHub Actions event.
  Both options work for preview and attribution export. For an identical
  snapshot across commands, reuse a saved response. Verify the repository, PR number,
  base tip, and head in `revision` before using the result. Use a matching
  checkout with both commits and full history.

- **Review follow-up commits.** Use `--since-review FILE` with current
  PR metadata from `--github-pr-url URL` or `--github-pr FILE` and a completed,
  unscoped structured Trace JSON report. Preserve the distinction
  between the earlier reviewed head and the PR merge base. Run a full review
  if Trace rejects the earlier coverage or the branch was rewritten.

- **Narrow a large committed patch to relevant files.** Use `--list-files`
  with the same revision or PR metadata. Repeat `--file` with exact changed
  paths, or `--file-id` with IDs from `--list-files --json`. Preserve the
  report's selected and available counts in any summary of findings.
  For a single oversized file, list sections with `--list-sections` and choose
  a `--section-id` using the same revision and file selection. Cite the original
  head lines and note which section the findings cover.

## Requirements

- The `trace` CLI on `PATH`, run inside a Git repository that Trace records.
- If `trace` is not found, Trace is not installed. Tell the user. Install options: macOS/Linux shell installer (`curl -fsSL https://usetrace.si/install.sh | sh`), Homebrew on macOS/Linux (`brew tap UseTrace-SI/tap && brew install trace`), or Windows preview PowerShell installer (`irm https://usetrace.si/install.ps1 | iex`, installing to `%LOCALAPPDATA%\Programs\Trace\bin`; pass `-AddToPath` to add it to user `PATH`). In Claude Code with the Trace plugin, `/trace:setup` walks through it.
- macOS ships an unrelated `trace` command of its own. `trace version` from the Trace CLI prints a line that starts with `trace `. If it prints anything else, the Trace CLI is not installed or not ahead of `/usr/bin` on `PATH`.
- If a command fails with `trace is not initialized`, the repository has not been set up. `trace init --agent <agent>` does that, for example with `claude-code` or `codex`.
- Do not install or initialize Trace on your own. Leave that decision to the user.
