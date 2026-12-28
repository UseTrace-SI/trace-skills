#!/usr/bin/env python3
"""Validate the Trace skills repository.

Checks the Claude Code plugin and marketplace manifests, every skill and slash
command, the SessionStart hook, Markdown links, documentation coverage and
release hygiene. It uses the Python standard library only, so it runs on any
machine with Python 3.8 or newer.

Usage: python3 scripts/validate.py [--root DIRECTORY]

Exit status is 0 when the repository is valid and 1 when a problem was found.
The checks encode this repository's rules, which are stricter than what the
agents accept. `claude plugin validate --strict .` remains the reference for
the Claude Code schema, and CI runs both.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?$")
KEY_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*):(?:[ \t]+(.*))?$")
USE_WHEN_RE = re.compile(r"\bUse (?:when|before|after)\b")
LINK_RE = re.compile(r"\[[^\]\n]*\]\(([^)\s]+)\)")
PLUGIN_ROOT_RE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9._/-]+)")
QUOTED_PLUGIN_ROOT_RE = re.compile(r'"\$\{CLAUDE_PLUGIN_ROOT\}[^"]*"')
NOT_A_STRING_RE = re.compile(r"^(?:null|~|true|false|yes|no|on|off|[-+]?[0-9][0-9._]*(?:e[-+]?[0-9]+)?)$", re.IGNORECASE)
HOST_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")
REDIRECT_RE = re.compile(r"[0-9]?>>?\s*(&[0-9-]|[^\s;|&)]*)")

SKIP_DIRS = {".git", ".trace", "node_modules", "__pycache__"}
TEXT_SUFFIXES = {".md", ".json", ".sh", ".py", ".yml", ".yaml", ".txt"}

# Frontmatter stays flat and small on purpose: these are the Agent Skills
# fields every supported agent reads, and nothing pre-approves tools.
SKILL_KEYS = {"name", "description", "license", "compatibility"}
SKILL_REQUIRED = {"name", "description"}
COMMAND_KEYS = {"description", "argument-hint", "disable-model-invocation"}

PLUGIN_REQUIRED = {"name", "version", "description", "author", "homepage", "repository", "license", "keywords"}
PLUGIN_KEYS = PLUGIN_REQUIRED | {"$schema", "displayName", "network", "icon", "engines", "documentationUrl", "supportUrl"}
MARKETPLACE_KEYS = {"$schema", "name", "description", "owner", "metadata", "plugins"}
MARKETPLACE_ENTRY_KEYS = {"name", "source", "description", "category", "tags", "homepage", "version", "keywords"}

# The plugin ships one hint hook. Capture hooks belong to `trace init`.
ALLOWED_HOOK_EVENTS = {"SessionStart"}
REQUIRED_HOOK_EVENT = "SessionStart"
MAX_HOOK_TIMEOUT_SECONDS = 10
# A '/' may come before the name, so '/usr/bin/curl' is caught like 'curl'.
# A '.' may not, so the '.git' directory the hook looks for stays allowed.
HOOK_FORBIDDEN_RE = re.compile(
    r"(?<![\w.$-])(?:curl|wget|nc|ssh|scp|git|npm|pip|brew|sudo|eval|rm|mv|cp|mkdir|touch|tee)(?![\w./-])"
)
HOOK_TRACE_EXEC_RE = re.compile(
    r"(?:^|[;&|`]|&&|\|\||\$\(|\b(?:then|do|else|exec|command|env)\b)\s*"
    r"(?:\"(?:[^\"]*/)?|(?:[^\s\"'`|;&()]+/)?)"
    r"(?:\$\{?trace_path\}?|trace|trc)\"?(?=\s|$|[;|&)])"
)
SAFE_CASE_ALT_RE = re.compile(r"^(?:''|[A-Za-z0-9_./*?\[\]!^:+@,~%=-])+$")
CONTROL_TOKEN_RE = re.compile(r";;|&&|\|\||[;&|(){}]|(?:\\.|[^\s;&|(){}\\])+")
CASE_CMD_INTRO_WORDS = {"then", "do", "else", "elif", "!"}
CASE_CMD_SEPARATORS = {";", ";;", "&", "&&", "|", "||", "(", "{"}

# A copy of trace-cli's docs/capabilities.json: since which release every
# command and flag exists, and the agents it records.
CAPABILITIES = "scripts/capabilities.json"
CODE_RE = re.compile(r"^[ \t]*```.*?^[ \t]*```|`[^`\n]+`", re.MULTILINE | re.DOTALL)
TRACE_COMMAND_RE = re.compile(r"(?<![\w./:-])trace ([a-z][a-z-]+)(?: ([a-z][a-z-]+))?([^`\n;&|)]*)")
FLAG_RE = re.compile(r"(?<![\w-])--[a-z][a-z-]*")
AGENT_VALUE_RE = re.compile(r"--agents?[ =]([a-z][a-z,-]*)")
GLOBAL_FLAGS = {"--help", "--json", "--repo"}

# Built from parts so this file does not trip its own check.
INTERNAL_BUILD_RE = re.compile(r"(?i)\b" + "so" + r"lo\.[0-9]")
GO_INSTALL_LATEST_RE = re.compile(r"go\s+install\s+\S*@" + "latest")


class Report:
    """Collects problems as 'path: message' lines."""

    def __init__(self) -> None:
        self.problems: list[str] = []

    def add(self, path: str, message: str) -> None:
        self.problems.append(f"{path}: {message}")


def list_files(root: Path) -> list[str]:
    """Return repository files as sorted POSIX paths relative to root.

    Git is used when it is available, so files that Git ignores (a .mcp.json
    written by `trace init`, for example) are left out. Without Git the tree
    is walked directly.
    """
    names: list[str] = []
    listed = False
    if (root / ".git").exists():
        try:
            out = subprocess.run(
                ["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"],
                check=True,
                capture_output=True,
            ).stdout
            names = [name for name in out.decode("utf-8", "surrogateescape").split("\0") if name]
            listed = True
        except (OSError, subprocess.CalledProcessError):
            listed = False
    if not listed:
        for base, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            names.extend((Path(base) / f).relative_to(root).as_posix() for f in files)
    return sorted(
        name for name in names if not SKIP_DIRS.intersection(name.split("/")) and (root / name).is_file()
    )


def read_text(root: Path, rel: str, report: Report) -> str | None:
    try:
        return (root / rel).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        report.add(rel, f"cannot be read as UTF-8 text ({error})")
        return None


def load_json(root: Path, rel: str, report: Report):
    text = read_text(root, rel, report)
    if text is None:
        return None
    try:
        return json.loads(text)
    except ValueError as error:
        report.add(rel, f"invalid JSON ({error})")
        return None


def parse_scalar(raw: str):
    """Parse one frontmatter value. Returns (value, problem)."""
    if raw == "":
        return None, "empty values, nested maps and block scalars are not supported"
    if raw[0] == '"':
        if len(raw) < 2 or raw[-1] != '"':
            return None, "unterminated double-quoted value"
        try:
            value = json.loads(raw)
        except ValueError:
            return None, "invalid double-quoted value"
        return value, None
    if raw[0] == "'":
        if len(raw) < 2 or raw[-1] != "'":
            return None, "unterminated single-quoted value"
        inner = raw[1:-1]
        if "'" in inner.replace("''", ""):
            return None, "invalid single-quoted value"
        return inner.replace("''", "'"), None
    if raw in ("true", "false"):
        return raw == "true", None
    if raw[0] in "[]{}&*!|>%@`#,-?:" or ": " in raw or " #" in raw or raw.endswith(":") or NOT_A_STRING_RE.match(raw):
        return None, "quote this value (YAML would not read it as plain text)"
    return raw, None


def parse_frontmatter(text: str):
    """Parse the strict frontmatter subset this repository allows.

    Only single-line 'key: value' pairs are accepted, so that the YAML parser
    of every agent reads the same thing. Returns (data, body, errors).
    """
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != "---":
        return {}, text, ["must start with a '---' frontmatter line"]
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip() == "---"), None)
    if end is None:
        return {}, "", ["frontmatter is not closed with '---'"]
    data: dict = {}
    errors: list[str] = []
    for number, line in enumerate(lines[1:end], start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = KEY_RE.match(line)
        if not match:
            errors.append(f"line {number}: only single-line 'key: value' pairs are supported")
            continue
        key, raw = match.group(1), (match.group(2) or "").strip()
        if key in data:
            errors.append(f"line {number}: duplicate key '{key}'")
            continue
        value, problem = parse_scalar(raw)
        if problem:
            errors.append(f"line {number}: {key}: {problem}")
            continue
        data[key] = value
    return data, "\n".join(lines[end + 1 :]), errors


def is_https_url(value) -> bool:
    return isinstance(value, str) and re.match(r"^https://[A-Za-z0-9.-]+(?:/\S*)?$", value) is not None


def check_text(value, rel: str, field: str, limit: int, report: Report) -> bool:
    if not isinstance(value, str) or not value.strip():
        report.add(rel, f"'{field}' must be a non-empty string")
        return False
    if len(value) > limit:
        report.add(rel, f"'{field}' is {len(value)} characters long, the limit is {limit}")
        return False
    return True


def check_icon(root: Path, rel: str, report: Report) -> None:
    try:
        data = (root / rel).read_bytes()
    except OSError as error:
        report.add(rel, f"cannot be read ({error})")
        return
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        report.add(rel, "must be a PNG image")
        return
    width, height = struct.unpack(">II", data[16:24])
    if width != height or not 512 <= width <= 2048:
        report.add(rel, f"must be square with 512 to 2048 pixels per side, found {width}x{height}")
    if len(data) >= 2 * 1024 * 1024:
        report.add(rel, "must be smaller than 2 MB")


def check_plugin_manifest(root: Path, files: list[str], report: Report):
    rel = ".claude-plugin/plugin.json"
    if rel not in files:
        report.add(rel, "missing plugin manifest")
        return None
    manifest = load_json(root, rel, report)
    if manifest is None:
        return None
    if not isinstance(manifest, dict):
        report.add(rel, "must be a JSON object")
        return None
    for key in sorted(PLUGIN_REQUIRED - manifest.keys()):
        report.add(rel, f"missing required field '{key}'")
    for key in sorted(manifest.keys() - PLUGIN_KEYS):
        if key == "mcpServers":
            report.add(rel, "must not declare MCP servers: 'trace init' registers the trace server (see README)")
        else:
            report.add(rel, f"unexpected field '{key}' (extend PLUGIN_KEYS in scripts/validate.py if it is intended)")
    name = manifest.get("name")
    if "name" in manifest and (not isinstance(name, str) or not NAME_RE.match(name)):
        report.add(rel, "'name' must be lowercase letters, digits and single hyphens")
    version = manifest.get("version")
    if "version" in manifest and (not isinstance(version, str) or not SEMVER_RE.match(version)):
        report.add(rel, "'version' must be a semantic version such as 0.0.1")
    if "description" in manifest:
        check_text(manifest["description"], rel, "description", 300, report)
    author = manifest.get("author")
    if "author" in manifest:
        if not isinstance(author, dict) or not isinstance(author.get("name"), str) or not author["name"].strip():
            report.add(rel, "'author' must be an object with a non-empty 'name'")
        elif "url" in author and not is_https_url(author["url"]):
            report.add(rel, "'author.url' must be an https URL")
    for key in ("homepage", "repository", "documentationUrl", "supportUrl"):
        if key in manifest and not is_https_url(manifest[key]):
            report.add(rel, f"'{key}' must be an https URL")
    if "license" in manifest:
        if manifest["license"] != "Apache-2.0":
            report.add(rel, "'license' must be Apache-2.0, the licence of this repository")
        if "LICENSE" not in files:
            report.add("LICENSE", "missing licence file")
    keywords = manifest.get("keywords")
    if "keywords" in manifest:
        if not isinstance(keywords, list) or not keywords or not all(isinstance(k, str) and k.strip() for k in keywords):
            report.add(rel, "'keywords' must be a non-empty list of strings")
        elif len(set(keywords)) != len(keywords):
            report.add(rel, "'keywords' contains duplicates")
    network = manifest.get("network")
    if "network" in manifest:
        hosts = network.get("hosts") if isinstance(network, dict) else None
        if not isinstance(hosts, list) or not all(isinstance(h, str) and HOST_RE.match(h) for h in hosts):
            report.add(rel, "'network.hosts' must be a list of bare host names")
        elif len(set(hosts)) != len(hosts):
            report.add(rel, "'network.hosts' contains duplicates")
    icon = manifest.get("icon")
    if "icon" in manifest:
        if not isinstance(icon, str) or not icon.startswith("./") or icon[2:] not in files:
            report.add(rel, "'icon' must be a './' path to a file in this repository")
        else:
            check_icon(root, icon[2:], report)
    if ".claude-plugin/icon.png" in files:
        check_icon(root, ".claude-plugin/icon.png", report)
    return manifest


def check_marketplace(root: Path, files: list[str], manifest, report: Report):
    rel = ".claude-plugin/marketplace.json"
    if rel not in files:
        report.add(rel, "missing marketplace manifest")
        return None
    marketplace = load_json(root, rel, report)
    if marketplace is None:
        return None
    if not isinstance(marketplace, dict):
        report.add(rel, "must be a JSON object")
        return None
    for key in sorted(marketplace.keys() - MARKETPLACE_KEYS):
        report.add(rel, f"unexpected field '{key}'")
    name = marketplace.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        report.add(rel, "'name' must be lowercase letters, digits and single hyphens")
    check_text(marketplace.get("description"), rel, "description", 300, report)
    owner = marketplace.get("owner")
    if not isinstance(owner, dict) or not isinstance(owner.get("name"), str) or not owner["name"].strip():
        report.add(rel, "'owner' must be an object with a non-empty 'name'")
    elif "url" in owner and not is_https_url(owner["url"]):
        report.add(rel, "'owner.url' must be an https URL")
    plugins = marketplace.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        report.add(rel, "'plugins' must be a non-empty list")
        return marketplace
    seen: set[str] = set()
    for index, entry in enumerate(plugins):
        where = f"plugins[{index}]"
        if not isinstance(entry, dict):
            report.add(rel, f"{where} must be an object")
            continue
        for key in sorted(entry.keys() - MARKETPLACE_ENTRY_KEYS):
            report.add(rel, f"{where}: unexpected field '{key}'")
        entry_name = entry.get("name")
        if not isinstance(entry_name, str) or not NAME_RE.match(entry_name):
            report.add(rel, f"{where}: 'name' must be lowercase letters, digits and single hyphens")
            continue
        if entry_name in seen:
            report.add(rel, f"{where}: duplicate plugin name '{entry_name}'")
        seen.add(entry_name)
        source = entry.get("source")
        if not isinstance(source, str) or not source.startswith("./") or ".." in source.split("/"):
            report.add(rel, f"{where}: 'source' must be a './' path inside this repository")
            continue
        source_manifest_rel = (Path(source[2:]) / ".claude-plugin/plugin.json").as_posix()
        if source_manifest_rel not in files:
            report.add(rel, f"{where}: source '{source}' has no .claude-plugin/plugin.json")
            continue
        source_manifest = manifest if source_manifest_rel == ".claude-plugin/plugin.json" else load_json(root, source_manifest_rel, report)
        if not isinstance(source_manifest, dict):
            continue
        if source_manifest.get("name") != entry_name:
            report.add(rel, f"{where}: name '{entry_name}' does not match '{source_manifest.get('name')}' in {source_manifest_rel}")
        if "version" in entry and entry["version"] != source_manifest.get("version"):
            report.add(rel, f"{where}: version '{entry['version']}' does not match {source_manifest_rel}")
        if "description" in entry and entry["description"] != source_manifest.get("description"):
            report.add(rel, f"{where}: description differs from {source_manifest_rel}; keep the two identical")
        if "homepage" in entry and not is_https_url(entry["homepage"]):
            report.add(rel, f"{where}: 'homepage' must be an https URL")
    return marketplace


def check_skills(root: Path, files: list[str], report: Report) -> list[str]:
    skills = sorted({f.split("/")[1] for f in files if f.startswith("skills/") and f.count("/") >= 2})
    for rel in files:
        if rel.startswith("skills/") and rel.count("/") == 1:
            report.add(rel, "skills/ may contain only one directory per skill")
    if not skills:
        report.add("skills", "no skills found")
    for name in skills:
        rel = f"skills/{name}/SKILL.md"
        if rel not in files:
            report.add(f"skills/{name}", "missing SKILL.md")
            continue
        if not NAME_RE.match(name) or len(name) > 64:
            report.add(f"skills/{name}", "directory name must be 1 to 64 lowercase letters, digits and single hyphens")
        text = read_text(root, rel, report)
        if text is None:
            continue
        data, body, errors = parse_frontmatter(text)
        for error in errors:
            report.add(rel, error)
        if errors:
            continue
        for key in sorted(SKILL_REQUIRED - data.keys()):
            report.add(rel, f"missing required field '{key}'")
        for key in sorted(data.keys() - SKILL_KEYS):
            report.add(rel, f"unsupported frontmatter field '{key}' (allowed: {', '.join(sorted(SKILL_KEYS))})")
        if "name" in data and data["name"] != name:
            report.add(rel, f"name '{data['name']}' does not match its directory '{name}'")
        if "description" in data and check_text(data["description"], rel, "description", 1024, report):
            description = data["description"]
            if "<" in description or ">" in description:
                report.add(rel, "'description' must not contain angle brackets")
            if not USE_WHEN_RE.search(description):
                report.add(rel, "'description' must say when to use the skill ('Use when ...', 'Use before ...')")
        if "compatibility" in data:
            check_text(data["compatibility"], rel, "compatibility", 500, report)
        if "license" in data and data["license"] != "Apache-2.0":
            report.add(rel, "'license' must be Apache-2.0")
        body_lines = body.strip().splitlines()
        if not body_lines:
            report.add(rel, "the body is empty")
        elif len(body_lines) >= 500:
            report.add(rel, f"the body has {len(body_lines)} lines, keep it under 500")
        elif not any(line.startswith("# ") for line in body_lines):
            report.add(rel, "the body needs a '# ' title")
    return skills


def check_commands(root: Path, files: list[str], skills: list[str], report: Report) -> list[str]:
    commands: list[str] = []
    for rel in files:
        if not rel.startswith("commands/"):
            continue
        if rel.count("/") != 1 or not rel.endswith(".md"):
            report.add(rel, "commands/ may contain only '<name>.md' files")
            continue
        name = rel[len("commands/") : -len(".md")]
        commands.append(name)
        if not NAME_RE.match(name):
            report.add(rel, "file name must be lowercase letters, digits and single hyphens")
        if name in skills:
            report.add(rel, f"a skill is also called '{name}'")
        text = read_text(root, rel, report)
        if text is None:
            continue
        data, body, errors = parse_frontmatter(text)
        for error in errors:
            report.add(rel, error)
        if errors:
            continue
        for key in sorted(data.keys() - COMMAND_KEYS):
            report.add(rel, f"unsupported frontmatter field '{key}' (allowed: {', '.join(sorted(COMMAND_KEYS))})")
        if "description" not in data:
            report.add(rel, "missing required field 'description'")
        else:
            check_text(data["description"], rel, "description", 250, report)
        if "argument-hint" in data:
            check_text(data["argument-hint"], rel, "argument-hint", 80, report)
        if "disable-model-invocation" in data and not isinstance(data["disable-model-invocation"], bool):
            report.add(rel, "'disable-model-invocation' must be true or false")
        if not body.strip():
            report.add(rel, "the body is empty")
    return sorted(commands)


def _preprocess_shell_line(line: str) -> str:
    """Strip unquoted '#' comments and collapse single-quoted strings to ''."""
    out: list[str] = []
    in_single = False
    in_double = False
    escaped = False
    for index, ch in enumerate(line):
        if escaped:
            out.append(ch)
            escaped = False
            continue
        if in_single:
            if ch == "'":
                in_single = False
                out.append("'")
            continue
        if ch == "\\":
            out.append(ch)
            escaped = True
            continue
        if in_double:
            out.append(ch)
            if ch == '"':
                in_double = False
            continue
        if ch == "'":
            in_single = True
            out.append("'")
        elif ch == '"':
            in_double = True
            out.append(ch)
        elif ch == "#" and (index == 0 or line[index - 1] in " \t;|&()"):
            break
        else:
            out.append(ch)
    return "".join(out).strip()


def _is_safe_case_pattern(prefix: str) -> bool:
    """Return True when prefix is a static POSIX case arm pattern list."""
    alternatives = prefix.split("|")
    return bool(alternatives) and all(SAFE_CASE_ALT_RE.match(alt.strip()) for alt in alternatives)


def _advance_case_stack(case_stack: list[str], control_code: str) -> None:
    """Update the stack of open case states ('header', 'pattern', 'body')."""
    at_cmd_pos = True
    can_be_esac = True
    for token in CONTROL_TOKEN_RE.findall(control_code):
        if token == ";;":
            if case_stack:
                case_stack[-1] = "pattern"
            at_cmd_pos = True
            can_be_esac = True
        elif token in CASE_CMD_SEPARATORS:
            at_cmd_pos = True
            can_be_esac = token == ";"
        elif token == ")":
            if case_stack and case_stack[-1] == "pattern":
                case_stack[-1] = "body"
                at_cmd_pos = True
                can_be_esac = True
            else:
                at_cmd_pos = False
                can_be_esac = False
        elif token == "}":
            at_cmd_pos = False
            can_be_esac = False
        elif at_cmd_pos and token == "case":
            case_stack.append("header")
            at_cmd_pos = False
            can_be_esac = False
        elif case_stack and case_stack[-1] == "header" and token == "in":
            case_stack[-1] = "pattern"
            at_cmd_pos = False
            can_be_esac = True
        elif case_stack and can_be_esac and token == "esac":
            case_stack.pop()
            at_cmd_pos = False
            can_be_esac = False
        elif at_cmd_pos and token in CASE_CMD_INTRO_WORDS:
            at_cmd_pos = True
            can_be_esac = False
        else:
            at_cmd_pos = False
            can_be_esac = False


def check_hook_script(root: Path, rel: str, report: Report) -> None:
    try:
        text = (root / rel).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        report.add(rel, f"cannot be read as UTF-8 text ({error})")
        return
    if "\r" in text:
        report.add(rel, "must use LF line endings (CRLF breaks '#!/bin/sh')")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "#!/bin/sh":
        report.add(rel, "must start with '#!/bin/sh'")
    case_stack: list[str] = []
    for number, line in enumerate(lines, start=1):
        code = _preprocess_shell_line(line)
        if not code:
            continue
        check_code = code
        if (
            case_stack
            and case_stack[-1] == "pattern"
            and ")" in code
            and not re.match(r"^(?:case|if|elif|while|until|for|esac|else|fi|done|then|do|in)(?:\s|$|;)", code)
        ):
            before_paren, after_paren = code.split(")", 1)
            if _is_safe_case_pattern(before_paren):
                check_code = after_paren.strip()
                case_stack[-1] = "body"
        control_code = re.sub(r'"(?:\\.|[^"\\])*"', '""', check_code)
        _advance_case_stack(case_stack, control_code)
        match = HOOK_FORBIDDEN_RE.search(check_code)
        if match:
            report.add(rel, f"line {number}: '{match.group(0)}' is not allowed, the hook may only read local state")
        if re.search(r"\b(?:trace|trc)\s+[a-z-]", check_code) or HOOK_TRACE_EXEC_RE.search(check_code):
            report.add(rel, f"line {number}: the hook must not run the trace CLI")
        for target in REDIRECT_RE.findall(check_code):
            if target != "/dev/null" and not target.startswith("&"):
                report.add(rel, f"line {number}: the hook must not write files (redirect to '{target or '?'}')")


def check_hooks(root: Path, files: list[str], report: Report) -> None:
    rel = "hooks/hooks.json"
    if rel not in files:
        report.add(rel, "missing: the plugin ships a session hint (see CONTRIBUTING.md)")
        return
    config = load_json(root, rel, report)
    if config is None:
        return
    events = config.get("hooks") if isinstance(config, dict) else None
    if not isinstance(events, dict):
        report.add(rel, "must be an object with a top-level 'hooks' object")
        return
    for key in sorted(config.keys() - {"description", "hooks"}):
        report.add(rel, f"unexpected field '{key}'")
    if REQUIRED_HOOK_EVENT not in events:
        report.add(rel, f"missing the {REQUIRED_HOOK_EVENT} hook that prints the session hint")
    scripts: set[str] = set()
    for event, groups in events.items():
        if event not in ALLOWED_HOOK_EVENTS:
            report.add(rel, f"event '{event}' is not allowed: the plugin ships a session hint only, capture hooks are installed by 'trace init'")
            continue
        if not isinstance(groups, list) or not groups:
            report.add(rel, f"{event}: must be a non-empty list")
            continue
        for group in groups:
            hooks = group.get("hooks") if isinstance(group, dict) else None
            if not isinstance(hooks, list) or not hooks:
                report.add(rel, f"{event}: every entry needs a non-empty 'hooks' list")
                continue
            for hook in hooks:
                if not isinstance(hook, dict) or hook.get("type") != "command" or not isinstance(hook.get("command"), str):
                    report.add(rel, f"{event}: only 'command' hooks with a 'command' string are allowed")
                    continue
                command = hook["command"]
                if re.search(r"\btrace\s+hook\b", command):
                    report.add(rel, f"{event}: capture hooks must not ship in the plugin (see README)")
                timeout = hook.get("timeout")
                if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= MAX_HOOK_TIMEOUT_SECONDS:
                    report.add(rel, f"{event}: set 'timeout' to at most {MAX_HOOK_TIMEOUT_SECONDS} seconds")
                if hook.get("async"):
                    report.add(rel, f"{event}: 'async' is not used here")
                references = PLUGIN_ROOT_RE.findall(command)
                if not references:
                    report.add(rel, f"{event}: the command must run a script under ${{CLAUDE_PLUGIN_ROOT}}")
                if len(QUOTED_PLUGIN_ROOT_RE.findall(command)) != command.count("${CLAUDE_PLUGIN_ROOT}"):
                    report.add(rel, f"{event}: wrap every ${{CLAUDE_PLUGIN_ROOT}} path in double quotes")
                for reference in references:
                    if reference not in files:
                        report.add(rel, f"{event}: referenced file '{reference}' does not exist")
                    else:
                        scripts.add(reference)
    for script in sorted(scripts):
        check_hook_script(root, script, report)


def strip_code(text: str) -> str:
    """Blank out fenced and inline code so examples are not read as links."""
    out: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append("")
        else:
            out.append("" if fenced else re.sub(r"`[^`\n]*`", "", line))
    return "\n".join(out)


def check_markdown_links(root: Path, files: list[str], report: Report) -> None:
    known = set(files)
    directories = {parent.as_posix() for f in files for parent in Path(f).parents}
    for rel in files:
        if not rel.endswith(".md"):
            continue
        text = read_text(root, rel, report)
        if text is None:
            continue
        for target in LINK_RE.findall(strip_code(text)):
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            path = unquote(target.split("#", 1)[0].split("?", 1)[0])
            base = Path(".") if path.startswith("/") else Path(rel).parent
            resolved = os.path.normpath((base / path.lstrip("/")).as_posix()).replace(os.sep, "/")
            if resolved.startswith(".."):
                report.add(rel, f"link '{target}' points outside the repository")
            elif resolved not in known and resolved not in directories:
                report.add(rel, f"link '{target}' does not resolve to a file in the repository")


def check_docs(root: Path, files: list[str], manifest, marketplace, skills: list[str], commands: list[str], report: Report) -> None:
    for required in ("README.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md"):
        if required not in files:
            report.add(required, "missing")
    if not isinstance(manifest, dict):
        return
    plugin = manifest.get("name")
    version = manifest.get("version")
    if "README.md" in files and isinstance(plugin, str):
        readme = read_text(root, "README.md", report) or ""
        for skill in skills:
            if f"`{skill}`" not in readme:
                report.add("README.md", f"does not describe the skill `{skill}`")
        for command in commands:
            if f"/{plugin}:{command}" not in readme:
                report.add("README.md", f"does not describe the command /{plugin}:{command}")
        if isinstance(marketplace, dict) and isinstance(marketplace.get("name"), str):
            install = f"/plugin install {plugin}@{marketplace['name']}"
            if install not in readme:
                report.add("README.md", f"does not show the install command '{install}'")
        repository = manifest.get("repository")
        if isinstance(repository, str) and repository.startswith("https://github.com/"):
            add = "/plugin marketplace add " + repository[len("https://github.com/") :].strip("/")
            if add not in readme:
                report.add("README.md", f"does not show the marketplace command '{add}'")
        if isinstance(version, str) and version not in readme:
            report.add("README.md", f"does not mention the current version {version}")
    if "CHANGELOG.md" in files and isinstance(version, str):
        changelog = read_text(root, "CHANGELOG.md", report) or ""
        if not re.search(r"^## \[?" + re.escape(version) + r"\]?(?:\s|$)", changelog, re.MULTILINE):
            report.add("CHANGELOG.md", f"has no '## [{version}]' section for the version in plugin.json")


def check_trace_commands(root: Path, files: list[str], manifest, report: Report) -> None:
    """Every `trace` command, flag and agent that is written down exists in the
    release named by plugin.json. An agent follows these files literally."""
    if CAPABILITIES not in files:
        report.add(CAPABILITIES, "missing: copy trace-cli's docs/capabilities.json")
        return
    known = load_json(root, CAPABILITIES, report)
    version = manifest.get("version") if isinstance(manifest, dict) else None
    if not isinstance(known, dict) or not isinstance(version, str) or not SEMVER_RE.match(version):
        return
    release = version_key(version)
    if version not in [item["version"] for item in known["releases"]] and version != known["next"]:
        report.add(CAPABILITIES, f"does not know version {version} of plugin.json; copy it from trace-cli again")
        return
    available = {name for name, since in known["commands"].items() if version_key(since) <= release}
    available |= {name for name, gone in known["removed"].items() if version_key(gone) > release}
    for rel in files:
        if not rel.endswith(".md") or rel == "CHANGELOG.md":
            continue
        text = read_text(root, rel, report)
        for code in CODE_RE.findall(text or ""):
            for first, second, rest in TRACE_COMMAND_RE.findall(code):
                command = f"{first} {second}" if f"{first} {second}" in available else first
                # Output such as "trace is not initialized" is no command.
                if first == "is":
                    continue
                if command not in available:
                    report.add(rel, f"`trace {command}` does not exist in Trace {version}")
                    continue
                # The slash command is a read-only inspection. A prepared
                # resume can end a turn even if it never launches an agent.
                if rel == "commands/resume.md" and command == "resume":
                    flags = set(FLAG_RE.findall(rest.split(" -- ", 1)[0]))
                    if not {"--preview", "--no-rewind"}.issubset(flags):
                        report.add(rel, "handoff inspection requires --preview and --no-rewind")
                if rel in {"commands/why.md", "skills/trace-why/SKILL.md"} and command == "revert":
                    args = rest.split(" -- ", 1)[0].split()
                    flags = {arg for arg in args if arg.startswith("--")}
                    # Keep the lookup examples in one unambiguous read-only
                    # form. An explicit boolean value could disable preview.
                    if ("--preview" not in flags or not any(arg.startswith("--file=") and arg[7:] for arg in flags)
                            or any(arg != "--preview" and not arg.startswith("--file=") for arg in flags)):
                        report.add(rel, "line inspection requires a file preview without apply")
                for flag in FLAG_RE.findall(rest):
                    if flag not in GLOBAL_FLAGS and f"{command} {flag}" not in available:
                        report.add(rel, f"`trace {command}` has no {flag} in Trace {version}")
                for names in AGENT_VALUE_RE.findall(rest):
                    for name in names.split(","):
                        if f"agent:{name}" not in available:
                            report.add(rel, f"Trace {version} does not record the agent '{name}'")


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("-", 1)[0].split("."))


def check_hygiene(root: Path, files: list[str], report: Report) -> None:
    if ".mcp.json" in files:
        report.add(".mcp.json", "must not be committed: Claude Code would load it as a plugin MCP server")
    if "CLAUDE.md" in files:
        report.add("CLAUDE.md", "must not sit in the plugin root")
    for rel in files:
        suffix = Path(rel).suffix
        if suffix == ".json":
            load_json(root, rel, report)
        if suffix not in TEXT_SUFFIXES:
            continue
        text = read_text(root, rel, report)
        if text is None:
            continue
        if GO_INSTALL_LATEST_RE.search(text):
            report.add(rel, "do not recommend 'go install' with @" + "latest: it resolves to an old tag. Point to the installer or a source build")
        if INTERNAL_BUILD_RE.search(text):
            report.add(rel, "internal build names must not appear in public text")


def validate(root: Path) -> list[str]:
    """Run every check and return the problems found."""
    report = Report()
    files = list_files(root)
    manifest = check_plugin_manifest(root, files, report)
    marketplace = check_marketplace(root, files, manifest, report)
    skills = check_skills(root, files, report)
    commands = check_commands(root, files, skills, report)
    check_hooks(root, files, report)
    check_markdown_links(root, files, report)
    check_docs(root, files, manifest, marketplace, skills, commands, report)
    check_trace_commands(root, files, manifest, report)
    check_hygiene(root, files, report)
    # A file can fail more than one check in the same way; report it once.
    return list(dict.fromkeys(report.problems))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the Trace skills repository.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="repository root (default: the parent of scripts/)")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    problems = validate(root)
    if problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        print(f"{len(problems)} problem(s) found in {root}", file=sys.stderr)
        return 1
    files = list_files(root)
    skills = sorted({f.split("/")[1] for f in files if f.startswith("skills/") and f.count("/") >= 2})
    commands = sorted(f for f in files if f.startswith("commands/") and f.endswith(".md"))
    print(f"OK: {len(skills)} skills, {len(commands)} commands, {len(files)} files checked in {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
