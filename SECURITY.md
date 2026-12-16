# Security Policy

## Reporting a Vulnerability

Do not open a public GitHub issue for a security vulnerability in `trace-skills`.

Please report vulnerabilities privately through [GitHub Security Advisories](https://github.com/UseTrace-SI/trace-skills/security/advisories/new) (or [trace-cli Security Advisories](https://github.com/UseTrace-SI/trace-cli/security/advisories/new) for Trace CLI vulnerabilities) with:

- A description of the vulnerability and potential impact.
- Minimal steps to reproduce.
- The version of `trace-skills` (from `.claude-plugin/plugin.json`) and host agent / OS version.

## Scope & Guarantees

- The Claude Code `SessionStart` hook (`hooks/session-start.sh`) only inspects local filesystem and environment state; it performs no network calls, writes no files, and does not invoke `trace`.
- Skills and slash commands never install software, modify user/project hooks, or rewind files without explicit user approval.
- Supported versions: the latest published release on `main`.
