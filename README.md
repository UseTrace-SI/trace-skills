# Trace Agent Skills (`UseTrace-SI/skills`)

Shared cross-agent `SKILL.md` workflows for **Claude Code, Codex, Cursor, OpenCode, Gemini CLI, Copilot CLI, and Antigravity**.

Each skill teaches coding agents *when* and *how* to use **Trace** (`trace`, `trace-brain`, `trace-graph`) for token-efficient memory, pre-edit impact analysis, provenance lookup, cross-agent handoff, and multi-agent code review.

## Included Skills

| Skill | Purpose |
| --- | --- |
| [`trace-context`](skills/trace-context/SKILL.md) | Progressive-disclosure memory recall (`brain_search` with `compact: true`), `trace context`, `<private>` privacy hygiene, and `poison_warnings` defense |
| [`trace-why`](skills/trace-why/SKILL.md) | Explain *why* a line or file exists (`trace why`, `trace blame`) across Git rebases, squashes, and formatting |
| [`trace-impact`](skills/trace-impact/SKILL.md) | Run `trace-graph` `neighbors` / `impact` / `inspect` and `trace-brain facts check-stale` before modifying shared symbols |
| [`trace-handoff`](skills/trace-handoff/SKILL.md) | Hand off or resume work across branches and agents (`trace resume <branch\|step> --agent ...`) |
| [`trace-review`](skills/trace-review/SKILL.md) | Run independent multi-agent headless reviews with judge consolidation and provenance (`trace review`) |

## Install

Copy any skill folder from `skills/` into your agent's skills directory (for example `.claude/skills/`, `.codex/skills/`, or `.agents/skills/`).

## License

Apache-2.0
