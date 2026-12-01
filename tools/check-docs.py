#!/usr/bin/env python3
"""check-docs: the documentation gate for the MyBuddy router-first system.

Standard library only. Read-only except for an explicitly requested baseline file
(--write-baseline). Every rule maps to a row of docs/ownership-matrix.tsv.

Usage:
    python3 tools/check-docs.py [--root PATH] [--rules DOC001,DOC008]
                                [--json] [--warn-only] [--baseline FILE]
                                [--write-baseline FILE]

Exit codes:
    0  pass, or warn-only with findings
    1  new blocking findings
    2  configuration error (missing root, unreadable baseline)

Rule catalog
------------
DOC001  relative Markdown link is broken or escapes the repo root            blocking
DOC002  backticked repo path does not exist                                  advisory
DOC003  code-fence count is odd                                              blocking
DOC004  docs page is unregistered / orphaned; router misses an entrypoint    blocking
DOC005  forbidden placeholder in a current/doc doc                           blocking
DOC006  D reference is undefined or cites a superseded D without replacement blocking
DOC007  required status/provenance header is missing or invalid              blocking
DOC008  unverifiable SHA, unmarked pre-extraction date, absolute local path  blocking
DOC009  current/draft spec structure is invalid                              blocking
DOC010  active change structure is invalid                                   blocking
DOC011  archived change differs from its immutable manifest                  blocking
DOC012  fact registry / invariants.tsv is malformed or disagrees             blocking
DOC013  code invariant does not match the declared value                     blocking
DOC014  a registered fact is restated outside its single home                blocking
DOC015  a non-Markdown asset is not referenced by any Markdown               blocking
DOC016  a documented CLI flag is absent from code, or vice versa             advisory
DOC017  line budget exceeded (AGENTS.md <= 78, docs/README.md <= 150,
        specs <= 200, module AGENTS <= 50)                                  blocking
DOC018  a known conflict is stale or lacks tracker/home/review metadata      blocking
DOC019  work is tracked outside GitHub issues (second queue / live status)   blocking
DOC020  a decision range is hardcoded outside the decision table             blocking
DOC021  a retired canvas token (#12141A) survives in a live doc or SVG       blocking
DOC022  a sole-source claim appears outside the files allowed to make it      blocking
DOC023  research page misses Date/Class/Question/Confidence/Evidence          blocking
DOC024  a Markdown anchor does not resolve to a heading                      blocking
H1      project-skill admission and tracked SKILL.md immutability            blocking
"""

from __future__ import annotations

import argparse
import csv
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import unquote

# ---------------------------------------------------------------------------
# Policy constants
# ---------------------------------------------------------------------------

SKIP_DIRS = {
    ".git", ".device-state", ".device-derived", ".claude", "node_modules",
    "build", "__pycache__", ".scratch", "fixture", "fixtures",
}
ENTRY_AGENTS = "AGENTS.md"
DOCS_INDEX = "docs/README.md"
DOCS_AGENTS = "docs/AGENTS.md"
QUEUE_FILE = "docs/work-queue.md"
FACTS_FILE = "tools/doc-facts.json"
INVARIANTS_FILE = "docs/invariants.tsv"
ARCHIVE_MANIFEST = "docs/changes/archive/manifest.json"
LAYER_INDEXES = (
    "docs/specs/README.md",
    "docs/research/README.md",
    "docs/changes/README.md",
    "docs/evidence/README.md",
    "docs/archive/README.md",
)
INDEX_FILES = (DOCS_INDEX,) + LAYER_INDEXES
BUDGETS = {ENTRY_AGENTS: 78, DOCS_INDEX: 150}
BUDGET_GLOBS = {
    "docs/specs/*.md": 200,
    "Duiyi/*/AGENTS.md": 50,
    "tools/AGENTS.md": 50,
}
ADVISORY_RULES = {"DOC002", "DOC016"}
ALLOWED_STATUS = {"current", "snapshot", "draft", "imported", "superseded", "archived"}
PLACEHOLDER_RE = re.compile(r"\b(?:TBD|TODO|FIXME)\b|待定|待补充|占位")
LIVE_STATUS_RE = re.compile(r"进行中|待验证|待真机|部分实现")
D_REF_RE = re.compile(r"\bD\d+\b")
D_OTHER_RE = re.compile(r"\bD-(?:B|AI)\d+\b")
D_RANGE_RE = re.compile(r"\bD\d+\s*[–\-—]\s*D\d+\b")
SHA_RE = re.compile(r"(?<![0-9A-Za-z_])([0-9a-f]{7,40})(?![0-9A-Za-z_])")
DATE_RE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
CLI_FLAG_RE = re.compile(r"(?<![\w-])(-duiyi\.[A-Za-z0-9_.-]+)")
FENCE_RE = re.compile(r"^\s*(```|~~~)", re.M)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
ABS_PATH_RE = re.compile(r"/(?:Users|home)/[A-Za-z0-9_-][^\s`)\"]*|[A-Za-z]:\\\\[^\s`)\"]+")
SOLE_SOURCE_RE = re.compile(r"唯一真源|唯一决策表|唯一排期|唯一队列|only queue|唯一索引")
STALE_TOKEN_RE = re.compile(r"#12141A", re.I)
ASSET_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".pdf", ".mp3", ".m4a", ".webp", ".mov", ".mp4"}
PATH_SUFFIXES = {
    ".md", ".swift", ".py", ".sh", ".json", ".yaml", ".yml", ".svg", ".png", ".jpg",
    ".jpeg", ".gif", ".mp3", ".m4a", ".xcconfig", ".pbxproj", ".plist", ".xcstrings",
    ".txt", ".csv", ".tsv",
}
PATH_PREFIXES = (
    "docs/", "tools/", "Duiyi/", "DuiyiTests/", "DuiyiUITests/", "Config/", "Order/",
    ".claude/", ".githooks/", ".github/", ".device-state/",
)
ROOT_ENTRYPOINT_FILES = {"AGENTS.md", "README.md", "GLOSSARY.md", "LICENSE"}
LEGACY_SKILLS = {
    "record-change",
    "archive-change",
    "verify-tts-text-fidelity",
    "verify-utterance-identity",
}
SKILL_PATH_RE = re.compile(r"\.claude/skills/([a-z0-9]+(?:-[a-z0-9]+)*)/SKILL\.md")
PROGRAM_PAGE_RE = re.compile(r"docs/agents/[a-z0-9]+(?:-[a-z0-9]+)*\.md")
SKILL_BODY_MAX_LINES = 20
SKILL_BODY_MAX_CHARS = 1500
SKILL_DESCRIPTION_MAX_CHARS = 200
SKILL_MAX_BYTES = 16384
SOLE_SOURCE_ALLOWED = {
    "AGENTS.md", DOCS_INDEX, DOCS_AGENTS, "docs/decisions.md", QUEUE_FILE,
    "docs/agents/issue-tracker.md",
}
FACT_HOME_FILES = {
    "docs/01-product-design.md", "docs/02-architecture.md", "docs/03-tech-choices.md",
    "docs/04-roadmap.md", "docs/decisions.md",
    "docs/verification.md",
}
EVIDENCE_FILES = {"docs/case-startup-performance.md"}


@dataclass
class Finding:
    rule: str
    path: str
    line: int
    message: str

    def key(self) -> str:
        return f"{self.rule}|{self.path}|{self.message}"

    def to_json(self) -> dict:
        return {
            "rule": self.rule, "path": self.path, "line": self.line,
            "message": self.message, "blocking": self.rule not in ADVISORY_RULES,
        }


# ---------------------------------------------------------------------------
# File helpers
# ---------------------------------------------------------------------------

def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def rel(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def iter_markdown(root: Path) -> list[Path]:
    out: list[Path] = []
    for path in sorted(root.rglob("*.md")):
        if not path.is_file():
            continue
        parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in parts):
            continue
        out.append(path)
    return out


def masked_lines(text: str):
    """Yield (line_no, line, in_fence); fence marker lines are flagged."""
    in_fence = False
    for no, line in enumerate(text.splitlines(), start=1):
        marker = FENCE_RE.match(line)
        if marker:
            yield no, line, True
            in_fence = not in_fence
            continue
        yield no, line, in_fence


def link_targets(text: str):
    for no, line, in_fence in masked_lines(text):
        if in_fence:
            continue
        clean = INLINE_CODE_RE.sub("", line)
        for match in LINK_RE.finditer(clean):
            yield no, match.group(1).strip()


def code_spans(text: str):
    for no, line, in_fence in masked_lines(text):
        if in_fence:
            continue
        for match in re.finditer(r"`([^`\n]+)`", line):
            yield no, match.group(1).strip()


def header_fields(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in text.splitlines()[:30]:
        stripped = line.strip()
        if not stripped.startswith(">"):
            continue
        match = re.match(r">\s*([A-Za-z][A-Za-z ]*?)\s*:\s*(.+)$", stripped)
        if match:
            fields[match.group(1).strip().lower()] = match.group(2).strip()
    return fields


def find_line(text: str, needle: str) -> int:
    for no, line in enumerate(text.splitlines(), start=1):
        if needle in line:
            return no
    return 1


def section_body(text: str, title: str) -> str | None:
    lines = text.splitlines()
    start = None
    level = None
    for index, line in enumerate(lines):
        match = re.match(r"^(#{1,6})\s+(.*)$", line)
        if match and match.group(2).strip().lower() == title.strip().lower():
            start = index
            level = len(match.group(1))
            break
    if start is None or level is None:
        return None
    body: list[str] = []
    for line in lines[start + 1:]:
        match = re.match(r"^(#{1,6})\s+", line)
        if match and len(match.group(1)) <= level:
            break
        body.append(line)
    return "\n".join(body).strip()


def is_fact_home(rel_path: str) -> bool:
    if rel_path == "GLOSSARY.md":
        return True
    if rel_path in FACT_HOME_FILES or rel_path in EVIDENCE_FILES:
        return True
    if rel_path.startswith("docs/specs/") and not rel_path.endswith("/README.md"):
        return True
    if rel_path.startswith("docs/research/") and not rel_path.endswith("/README.md"):
        return True
    if rel_path.startswith("docs/archive/") and not rel_path.endswith("/README.md"):
        return True
    if rel_path.startswith("docs/changes/"):
        if "/templates/" in rel_path or rel_path.rsplit("/", 1)[-1] == "README.md":
            return False
        return True
    return False


def is_evidence_doc(rel_path: str) -> bool:
    return rel_path in EVIDENCE_FILES or (
        rel_path.startswith("docs/research/") and not rel_path.endswith("/README.md")
    )


def is_template(rel_path: str) -> bool:
    return "/templates/" in rel_path or rel_path.endswith("-template.md")


# ---------------------------------------------------------------------------
# DOC001 / DOC008 absolute paths and links
# ---------------------------------------------------------------------------

def check_links(root: Path, files: list[Path], add) -> None:
    for path in files:
        text = read_text(path)
        rp = rel(root, path)
        for no, target in link_targets(text):
            if not target:
                continue
            if target.startswith(("http://", "https://", "mailto:", "#", "{{")):
                continue
            if target.startswith("/") or ABS_PATH_RE.search(target):
                add("DOC008", rp, no, f"absolute local path in link: {target}")
                continue
            local = target.split("#", 1)[0].strip()
            if not local:
                continue
            resolved = (path.parent / local).resolve()
            try:
                resolved.relative_to(root.resolve())
            except ValueError:
                add("DOC001", rp, no, f"link escapes repo root: {target}")
                continue
            if not resolved.exists():
                add("DOC001", rp, no, f"link target does not exist: {target}")


# ---------------------------------------------------------------------------
# DOC023 research headers / DOC024 anchors
# ---------------------------------------------------------------------------

RESEARCH_FIELDS = {
    "date": (r"^\d{4}-\d{2}-\d{2}(?:\s+\[parent\])?$", "YYYY-MM-DD [parent]?"),
    "class": (r"^(?:durable|snapshot)$", "durable|snapshot"),
    "question": (r"^\S.*$", "non-empty"),
    "confidence": (r"^(?:confirmed|hypothesis|unverified)$", "confirmed|hypothesis|unverified"),
    "evidence": (r"^(?:portable|local-only)$", "portable|local-only"),
}


def check_research_headers(root: Path, files: list[Path], add) -> None:
    for path in files:
        rp = rel(root, path)
        if (
            not rp.startswith("docs/research/")
            or rp.endswith("/README.md")
            or is_template(rp)
        ):
            continue
        fields = header_fields(read_text(path))
        for field, (pattern, expected) in RESEARCH_FIELDS.items():
            value = fields.get(field)
            if value is None:
                add("DOC023", rp, 1, f"missing research header `> {field.title()}:`")
            elif not re.match(pattern, value):
                add("DOC023", rp, 1, f"invalid research `{field}` {value!r}; expected {expected}")


def heading_slugs(text: str) -> set[str]:
    slugs: Counter[str] = Counter()
    result: set[str] = set()
    for _, line, in_fence in masked_lines(text):
        if in_fence:
            continue
        match = re.match(r"^(#{1,6})\s+(.*?)\s*$", line)
        if not match:
            continue
        heading = match.group(2)
        heading = re.sub(r"`([^`]*)`", r"\1", heading)
        heading = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", heading)
        slug = re.sub(r"[^\w\s-]", "", heading.lower(), flags=re.UNICODE)
        slug = re.sub(r"\s+", "-", slug).strip("-")
        count = slugs[slug]
        slugs[slug] += 1
        result.add(slug if count == 0 else f"{slug}-{count}")
    return result


def check_anchors(root: Path, files: list[Path], add) -> None:
    for path in files:
        rp = rel(root, path)
        if is_template(rp):
            continue
        text = read_text(path)
        for no, target in link_targets(text):
            if target.startswith(("http://", "https://", "mailto:")) or "#" not in target:
                continue
            local, fragment = target.split("#", 1)
            fragment = unquote(fragment)
            if not fragment:
                continue
            if local:
                resolved = (path.parent / local).resolve()
                try:
                    resolved.relative_to(root.resolve())
                except ValueError:
                    continue
                if not resolved.is_file() or resolved.suffix != ".md":
                    continue
                target_path = resolved
            else:
                target_path = path
            if fragment not in heading_slugs(read_text(target_path)):
                add("DOC024", rp, no, f"anchor does not resolve: {target}")


# ---------------------------------------------------------------------------
# DOC002 backticked paths / DOC016 CLI flags
# ---------------------------------------------------------------------------

def strip_line_suffix(token: str) -> str:
    token = re.sub(r"#.*$", "", token)
    token = re.sub(r":\d+(?:-\d+)?$", "", token)
    return token.strip()


def path_like(token: str) -> bool:
    token = token.strip().rstrip(".,;:")
    if not token or any(ch in token for ch in " \t<>|$"):
        return False
    if token.startswith(("http://", "https://", "mailto:", "#", "{{", "parent@", "external:", "-")):
        return False
    cleaned = strip_line_suffix(token)
    if not cleaned:
        return False
    if cleaned in ROOT_ENTRYPOINT_FILES:
        return True
    if any(cleaned.startswith(prefix) for prefix in PATH_PREFIXES):
        return True
    if "/" not in cleaned:
        return False
    suffix = Path(cleaned).suffix.lower()
    return cleaned.endswith("/") or suffix in PATH_SUFFIXES


def within(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def check_backtick_paths(root: Path, files: list[Path], add) -> None:
    for path in files:
        text = read_text(path)
        rp = rel(root, path)
        if rp.startswith("docs/changes/archive/"):
            continue  # historical plans cite paths that existed when they ran
        for no, raw in code_spans(text):
            token = raw.strip().rstrip(".,;:")
            if not path_like(token):
                continue
            if token.startswith(".device-state/"):
                continue
            cleaned = strip_line_suffix(token)
            if not cleaned:
                continue
            if any(ch in cleaned for ch in "*?[]"):
                candidates = [path.parent, root]
                if not any(list(base.glob(cleaned)) for base in candidates):
                    add("DOC002", rp, no, f"backticked glob matches nothing: {token}")
                continue
            candidates = [(path.parent / cleaned), (root / cleaned)]
            for candidate in candidates:
                if candidate.exists():
                    break
            else:
                # Accept a prefix such as docs/01 for docs/01-product-design.md.
                prefix = cleaned.rstrip("/")
                if "/" in prefix:
                    parent = root / prefix.rsplit("/", 1)[0]
                    stem = prefix.rsplit("/", 1)[-1]
                    if (root / prefix).exists() or any(
                        item.name.startswith(stem + "-") for item in parent.glob("*")
                    ):
                        continue
                if any(not within(root, candidate) for candidate in candidates):
                    add("DOC002", rp, no, f"backticked path escapes repo root: {token}")
                else:
                    add("DOC002", rp, no, f"backticked path does not exist: {token}")


def check_cli_flags(root: Path, files: list[Path], add) -> None:
    code_flags: set[str] = set()
    for target in ("Duiyi", "DuiyiTests", "DuiyiUITests"):
        directory = root / target
        if directory.is_dir():
            for swift in directory.rglob("*.swift"):
                code_flags.update(CLI_FLAG_RE.findall(read_text(swift)))
    doc_flags: set[str] = set()
    for path in files:
        text = read_text(path)
        rp = rel(root, path)
        for no, line in enumerate(text.splitlines(), start=1):
            for match in CLI_FLAG_RE.finditer(line):
                flag = match.group(1)
                doc_flags.add(flag)
                if flag not in code_flags:
                    add("DOC016", rp, no, f"documented flag is absent from Swift sources: {flag}")
    for flag in sorted(code_flags - doc_flags):
        add("DOC016", "docs/verification.md", 1, f"code flag has no documented home: {flag}")


# ---------------------------------------------------------------------------
# DOC003 fences
# ---------------------------------------------------------------------------

def check_fences(root: Path, files: list[Path], add) -> None:
    for path in files:
        count = len(FENCE_RE.findall(read_text(path)))
        if count % 2:
            add("DOC003", rel(root, path), 1, f"unpaired code fence ({count} markers)")


# ---------------------------------------------------------------------------
# DOC004 registration / orphans
# ---------------------------------------------------------------------------

def index_targets(root: Path, index: str, add) -> set[str]:
    path = root / index
    if not path.is_file():
        add("DOC004", index, 1, "required docs index is missing")
        return set()
    targets: set[str] = set()
    for _, target in link_targets(read_text(path)):
        if target.startswith(("http://", "https://", "mailto:", "#", "{{", "/")):
            continue
        local = target.split("#", 1)[0].strip()
        if not local:
            continue
        resolved = (path.parent / local).resolve()
        try:
            targets.add(resolved.relative_to(root.resolve()).as_posix())
        except ValueError:
            continue
    return targets


def check_registration(root: Path, files: list[Path], add) -> None:
    targets = {index: index_targets(root, index, add) for index in INDEX_FILES}
    file_set = {rel(root, p) for p in files}

    def require(index: str, rp: str) -> None:
        if rp not in targets.get(index, set()):
            add("DOC004", rp, 1, f"not registered in {index}")

    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for path in sorted(docs_dir.glob("*.md")):
            rp = rel(root, path)
            if rp not in (DOCS_INDEX, DOCS_AGENTS):
                require(DOCS_INDEX, rp)
        for path in sorted((docs_dir / "agents").glob("*.md")) if (docs_dir / "agents").is_dir() else []:
            require(DOCS_INDEX, rel(root, path))
    for sub, index in (
        ("specs", "docs/specs/README.md"),
        ("research", "docs/research/README.md"),
    ):
        directory = docs_dir / sub
        if directory.is_dir():
            for path in sorted(directory.glob("*.md")):
                rp = rel(root, path)
                if not rp.endswith("/README.md"):
                    require(index, rp)
    for sub, index in (
        ("changes/templates", "docs/changes/README.md"),
        ("archive", "docs/archive/README.md"),
    ):
        directory = docs_dir / sub
        if directory.is_dir():
            for path in sorted(directory.glob("*.md")):
                rp = rel(root, path)
                if not rp.endswith("/README.md"):
                    require(index, rp)

    agents_path = root / ENTRY_AGENTS
    if agents_path.is_file():
        agents_links: set[str] = set()
        for _, target in link_targets(read_text(agents_path)):
            local = target.split("#", 1)[0].strip()
            if not local or target.startswith(("http://", "https://", "mailto:", "#", "{{", "/")):
                continue
            try:
                agents_links.add((agents_path.parent / local).resolve().relative_to(root.resolve()).as_posix())
            except ValueError:
                pass
        for required in ("README.md", "GLOSSARY.md", DOCS_INDEX, DOCS_AGENTS):
            if required in file_set and required not in agents_links:
                add("DOC004", ENTRY_AGENTS, 1, f"router does not link {required}")
        for module_agents in sorted(root.glob("Duiyi/*/AGENTS.md")):
            rp = rel(root, module_agents)
            if rp not in agents_links:
                add("DOC004", rp, 1, "module AGENTS.md is not linked from the root router")
    else:
        add("DOC004", ENTRY_AGENTS, 1, "root router is missing")

    entrypoints = {
        "README.md", ENTRY_AGENTS, "GLOSSARY.md", DOCS_INDEX, DOCS_AGENTS,
        *INDEX_FILES,
    }
    inbound: dict[str, int] = {}
    for path in files:
        for _, target in link_targets(read_text(path)):
            if target.startswith(("http://", "https://", "mailto:", "#", "{{", "/")):
                continue
            local = target.split("#", 1)[0].strip()
            if not local:
                continue
            resolved = (path.parent / local).resolve()
            try:
                rp = resolved.relative_to(root.resolve()).as_posix()
            except ValueError:
                continue
            inbound[rp] = inbound.get(rp, 0) + 1
    for path in files:
        rp = rel(root, path)
        if rp in entrypoints or is_template(rp):
            continue
        if rp.startswith("docs/changes/") and not rp.endswith("/README.md"):
            # A change is registered as one unit via its proposal; its files are
            # not each expected to have an inbound link.
            continue
        if inbound.get(rp, 0) == 0:
            add("DOC004", rp, 1, "orphan: no inbound Markdown link")

    changes_dir = root / "docs/changes"
    if changes_dir.is_dir():
        registered = targets.get("docs/changes/README.md", set())
        for directory in sorted(p for p in changes_dir.iterdir() if p.is_dir() and p.name not in ("archive", "templates")):
            proposal = rel(root, directory / "proposal.md")
            if proposal not in registered:
                add("DOC004", proposal, 1, "active change is not registered in docs/changes/README.md")


# ---------------------------------------------------------------------------
# DOC005 placeholders / DOC007 status headers
# ---------------------------------------------------------------------------

def check_headers_and_placeholders(root: Path, files: list[Path], add) -> dict[str, dict[str, str]]:
    headers: dict[str, dict[str, str]] = {}
    for path in files:
        rp = rel(root, path)
        text = read_text(path)
        fields = header_fields(text)
        headers[rp] = fields
        if is_fact_home(rp):
            status = fields.get("status")
            provenance = fields.get("provenance")
            if not status:
                add("DOC007", rp, 1, "missing `> Status:` header")
            elif status not in ALLOWED_STATUS:
                add("DOC007", rp, 1, f"invalid status {status!r}")
            if not provenance:
                add("DOC007", rp, 1, "missing `> Provenance:` header")
            elif not re.match(r"^(mybuddy|parent|external|local-evidence)[@:]", provenance):
                add("DOC007", rp, 1, "provenance must start with mybuddy@/parent@/external:/local-evidence@")
            if is_evidence_doc(rp) and fields.get("evidence") not in ("portable", "local-only"):
                add("DOC007", rp, 1, "research/case docs require `> Evidence: portable|local-only`")
            if rp.startswith("docs/changes/archive/") and status != "archived":
                add("DOC007", rp, 1, "archived change must declare `Status: archived`")
            if rp.startswith("docs/changes/") and "/archive/" not in rp and status != "draft":
                add("DOC007", rp, 1, "active change must declare `Status: draft`")
        status = fields.get("status", "current")
        if is_template(rp) or not is_fact_home(rp):
            continue
        if status in ("current", "draft"):
            for no, line in enumerate(text.splitlines(), start=1):
                match = PLACEHOLDER_RE.search(line)
                if match:
                    add("DOC005", rp, no, f"forbidden placeholder: {match.group(0)}")
    return headers


# ---------------------------------------------------------------------------
# DOC006 / DOC020 D references
# ---------------------------------------------------------------------------

def check_d_refs(root: Path, files: list[Path], headers: dict[str, dict[str, str]], add) -> None:
    decisions = root / "docs/decisions.md"
    if not decisions.is_file():
        add("DOC006", "docs/decisions.md", 1, "decision table is missing")
        return
    text = read_text(decisions)
    defined = set(re.findall(r"^\|\s*(D\d+)\s*\|", text, re.M))
    superseded: dict[str, str] = {}
    for line in text.splitlines():
        if not re.match(r"^\|\s*D\d+\s*\|", line):
            continue
        ids = re.findall(r"\bD\d+\b", line)
        match = re.search(r"superseded by\s+(D\d+)", line, re.I)
        if match and ids:
            superseded[ids[0]] = match.group(1)
    for path in files:
        rp = rel(root, path)
        if rp == "docs/decisions.md":
            continue
        status = headers.get(rp, {}).get("status", "current")
        historical = status in ("snapshot", "imported", "archived")
        for no, line in enumerate(read_text(path).splitlines(), start=1):
            for ref in D_REF_RE.findall(line):
                if ref not in defined:
                    add("DOC006", rp, no, f"undefined decision reference: {ref}")
                elif ref in superseded and superseded[ref] not in line and not historical:
                    add("DOC006", rp, no, f"{ref} is superseded by {superseded[ref]} but is cited as active")
            for ref in D_OTHER_RE.findall(line):
                if ref not in defined:
                    add("DOC006", rp, no, f"undefined imported decision reference: {ref}")
            if D_RANGE_RE.search(line) and not historical:
                add("DOC020", rp, no, f"hardcoded decision range: {D_RANGE_RE.search(line).group(0)}; link decisions.md instead")


# ---------------------------------------------------------------------------
# DOC008 provenance
# ---------------------------------------------------------------------------

def check_provenance(root: Path, files: list[Path], facts: dict, add) -> None:
    allowed: set[str] = set(facts.get("provenance", {}).get("known_commits", []))
    extract_date = str(facts.get("provenance", {}).get("extract_date", "2026-11-23"))
    git_dir = root / ".git"
    for path in files:
        text = read_text(path)
        rp = rel(root, path)
        for no, line in enumerate(text.splitlines(), start=1):
            for sha in SHA_RE.findall(line):
                if re.search(r"0x" + re.escape(sha), line, re.I):
                    continue
                if sha in allowed:
                    continue
                if any(token in line for token in ("parent@", "external:", "local-evidence", "[parent]")):
                    continue
                if git_dir.exists():
                    result = subprocess.run(
                        ["git", "-C", str(root), "cat-file", "-e", f"{sha}^{{commit}}"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    )
                    if result.returncode == 0:
                        continue
                add("DOC008", rp, no, f"commit {sha} cannot be verified in this repo and is not annotated")
            for date in DATE_RE.findall(line):
                if date < extract_date and not any(
                    token in line for token in ("[parent]", "parent@", "external:")
                ):
                    add("DOC008", rp, no, f"pre-extraction date without [parent]: {date}")
            for match in ABS_PATH_RE.finditer(line):
                add("DOC008", rp, no, f"absolute local path: {match.group(0)}")


# ---------------------------------------------------------------------------
# DOC009 specs / DOC010 changes
# ---------------------------------------------------------------------------

def validate_requirements(text: str, add, rule: str, rp: str, require_purpose: bool) -> None:
    if require_purpose:
        purpose = section_body(text, "Purpose")
        if not purpose:
            add(rule, rp, 1, "spec has no `## Purpose`")
        elif PLACEHOLDER_RE.search(purpose):
            add(rule, rp, find_line(text, "## Purpose"), "Purpose is a placeholder")
    matches = list(re.finditer(r"^### Requirement:\s*(.+)$", text, re.M))
    if not matches:
        add(rule, rp, 1, "no `### Requirement:` blocks")
        return
    seen_r: set[str] = set()
    seen_s: set[str] = set()
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[start:end]
        line = text[: match.start()].count("\n") + 1
        if not re.search(r"\bSHALL\b", body):
            add(rule, rp, line, f"requirement lacks SHALL: {match.group(1).strip()}")
        rid_match = re.search(r"(?:需求|Requirement)\s*ID[：:]\s*(R\d+)", body)
        if not rid_match:
            add(rule, rp, line, f"requirement lacks an R ID: {match.group(1).strip()}")
        else:
            rid = rid_match.group(1)
            if rid in seen_r:
                add(rule, rp, line, f"duplicate requirement ID: {rid}")
            seen_r.add(rid)
        scenarios = list(re.finditer(r"^#### Scenario:\s*(.+)$", body, re.M))
        if not scenarios:
            add(rule, rp, line, f"requirement has no `#### Scenario:`: {match.group(1).strip()}")
        for s_index, scenario in enumerate(scenarios):
            s_start = scenario.end()
            s_end = scenarios[s_index + 1].start() if s_index + 1 < len(scenarios) else len(body)
            s_body = body[s_start:s_end]
            s_line = line + body[: scenario.start()].count("\n")
            if not all(re.search(rf"\b{word}\b", s_body) for word in ("GIVEN", "WHEN", "THEN")):
                add(rule, rp, s_line, f"scenario lacks GIVEN/WHEN/THEN: {scenario.group(1).strip()}")
            sid_match = re.search(r"(?:场景|Scenario)\s*ID[：:]\s*(S\d+\.\d+)", s_body)
            if not sid_match:
                add(rule, rp, s_line, f"scenario lacks an S ID: {scenario.group(1).strip()}")
            else:
                sid = sid_match.group(1)
                if sid in seen_s:
                    add(rule, rp, s_line, f"duplicate scenario ID: {sid}")
                seen_s.add(sid)


def check_specs(root: Path, files: list[Path], headers: dict[str, dict[str, str]], add) -> None:
    for path in files:
        rp = rel(root, path)
        if not rp.startswith("docs/specs/") or rp.endswith("/README.md"):
            continue
        status = headers.get(rp, {}).get("status", "current")
        if status not in ("current", "draft"):
            continue
        validate_requirements(read_text(path), add, "DOC009", rp, require_purpose=True)


def check_changes(root: Path, add) -> None:
    changes = root / "docs/changes"
    if not changes.is_dir():
        return
    for directory in sorted(p for p in changes.iterdir() if p.is_dir() and p.name not in ("archive", "templates")):
        rp_dir = rel(root, directory)
        proposal = directory / "proposal.md"
        design = directory / "design.md"
        tasks = directory / "tasks.md"
        for required in (proposal, design, tasks):
            if not required.is_file():
                add("DOC010", rel(root, required), 1, "required change file is missing")
                continue
            if not header_fields(read_text(required)).get("status"):
                add("DOC007", rel(root, required), 1, "missing `> Status: draft`")
        if proposal.is_file():
            text = read_text(proposal)
            for title in ("Why", "What Changes", "Out of Scope"):
                if not section_body(text, title):
                    add("DOC010", rel(root, proposal), 1, f"proposal section is empty or missing: {title}")
        if design.is_file():
            text = read_text(design)
            for title in ("Decisions", "Risks", "Verification", "Rollback"):
                if not section_body(text, title):
                    add("DOC010", rel(root, design), 1, f"design section is empty or missing: {title}")
            decisions = section_body(text, "Decisions") or ""
            alternatives = len(re.findall(
                r"(?:^|\n)\s*(?:\d+\.|[-*])\s+.*(?:Option|方案|alternative|备选)", decisions, re.I
            ))
            if alternatives < 2 and "无备选" not in decisions:
                add("DOC010", rel(root, design), 1, "design must record at least two alternatives or state 无备选")
        if tasks.is_file():
            text = read_text(tasks)
            contract = section_body(text, "Delivery Contract")
            acceptance_ids: set[str] = set()
            if contract is None:
                add("DOC010", rel(root, tasks), 1, "missing `# Delivery Contract` section")
            else:
                for field in ("Change", "Issue", "Base", "Scope allow", "Scope deny",
                              "Acceptance", "Verify", "Evidence", "Archive gate"):
                    if not re.search(rf"^- {re.escape(field)}:\s*\S", contract, re.M):
                        add("DOC010", rel(root, tasks), 1, f"Delivery Contract lacks {field}")
                acc_line = re.search(r"^- Acceptance:\s*(.+)$", contract, re.M)
                if acc_line:
                    acceptance_ids = set(re.findall(r"\bA\d+\b", acc_line.group(1)))
                if not re.search(r"^- Issue:\s*#\d+", contract, re.M):
                    add("DOC019", rel(root, tasks), 1, "change is not attached to a GitHub issue (`Issue: #N`)")
            task_blocks = list(re.finditer(r"^### Task (\d+):", text, re.M))
            if len(task_blocks) < 3 or len(task_blocks) > 7:
                add("DOC010", rel(root, tasks), len(task_blocks) and find_line(text, "### Task") or 1,
                    f"need 3-7 `### Task N:` blocks, found {len(task_blocks)}")
            total_boxes = re.findall(r"^\s*-\s*\[[ xX]\]", text, re.M)
            if len(total_boxes) != len(task_blocks):
                add("DOC010", rel(root, tasks), 1, "each task must have exactly one task-level checkbox")
            for t_index, block in enumerate(task_blocks):
                start = block.end()
                end = task_blocks[t_index + 1].start() if t_index + 1 < len(task_blocks) else len(text)
                body = text[start:end]
                line = text[: block.start()].count("\n") + 1
                number = block.group(1)
                if not re.search(rf"^\s*-\s*\[[ xX]\]\s*Task\s+{number}:", body, re.M):
                    add("DOC010", rel(root, tasks), line, f"Task {number} lacks its single checkbox")
                for field in ("Files", "Verify", "Expected", "Covers"):
                    if not re.search(rf"{field}:", body):
                        add("DOC010", rel(root, tasks), line, f"Task {number} lacks {field}")
                covers = re.search(r"Covers:\s*(.+)", body)
                if covers:
                    covered = set(re.findall(r"\bA\d+\b", covers.group(1)))
                    acceptance_ids -= covered
            for missing in sorted(acceptance_ids):
                add("DOC010", rel(root, tasks), 1, f"acceptance {missing} is not covered by any task")
        delta_files = sorted((directory / "specs").rglob("*.md")) if (directory / "specs").is_dir() else []
        if not delta_files:
            add("DOC010", rel(root, directory), 1, "change has no spec delta")
        for delta in delta_files:
            text = read_text(delta)
            if not re.search(r"^## (?:ADDED|MODIFIED|REMOVED) Requirements", text, re.M):
                add("DOC010", rel(root, delta), 1, "delta must contain ## ADDED/MODIFIED/REMOVED Requirements")
            if re.search(r"^## (?:ADDED|MODIFIED) Requirements", text, re.M):
                validate_requirements(text, add, "DOC010", rel(root, delta), require_purpose=False)


# ---------------------------------------------------------------------------
# DOC011 archive integrity
# ---------------------------------------------------------------------------

def check_archive(root: Path, add) -> None:
    archive = root / "docs/changes/archive"
    if not archive.is_dir():
        return
    manifest_path = root / ARCHIVE_MANIFEST
    if not manifest_path.is_file():
        add("DOC011", ARCHIVE_MANIFEST, 1, "archive manifest is missing")
        return
    try:
        manifest = json.loads(read_text(manifest_path))
    except json.JSONDecodeError as exc:
        add("DOC011", ARCHIVE_MANIFEST, 1, f"manifest is not JSON: {exc}")
        return
    changes = manifest.get("changes", {})
    for directory in sorted(p for p in archive.iterdir() if p.is_dir()):
        if not re.match(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$", directory.name):
            add("DOC011", rel(root, directory), 1, "archived change directory must be YYYY-MM-DD-<id>")
        entry = changes.get(directory.name)
        if not entry:
            add("DOC011", rel(root, directory), 1, "archived change is not in the manifest")
            continue
        files = entry.get("files", {})
        for name, expected in files.items():
            path = directory / name
            if not path.is_file():
                add("DOC011", rel(root, path), 1, "manifest file is missing")
                continue
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != expected:
                add("DOC011", rel(root, path), 1, "archived file differs from its immutable hash")
        listed = set(files)
        for path in directory.rglob("*"):
            if not path.is_file() or path.name.startswith("."):
                continue
            name = path.relative_to(directory).as_posix()
            if name not in listed:
                add("DOC011", rel(root, path), 1, "unlisted file in archived change")


# ---------------------------------------------------------------------------
# DOC012-DOC014, DOC018 facts and conflicts
# ---------------------------------------------------------------------------

def normalize(value: str) -> str:
    return re.sub(r"[,_\s]", "", str(value)).lower()


def run_probe(root: Path, probe: dict) -> tuple[str | None, str | None]:
    if not isinstance(probe, dict):
        return None, "probe must be an object"
    kind = probe.get("kind", "regex")
    if kind == "manual":
        if not probe.get("review_by"):
            return None, "manual probe requires review_by"
        return "manual", None
    path = root / probe.get("path", "")
    if path.is_dir():
        text = "\n".join(
            read_text(item) for item in sorted(path.rglob("*")) if item.is_file()
        )
    elif path.is_file():
        text = read_text(path)
    else:
        return None, f"code path is missing: {probe.get('path')}"
    pattern = probe.get("pattern")
    if not isinstance(pattern, str):
        return None, "probe.pattern must be a string"
    try:
        if kind == "count":
            return str(len(re.findall(pattern, text, re.M))), None
        if kind == "absent":
            return ("false" if re.search(pattern, text, re.M) else "true"), None
        if kind == "present":
            return ("true" if re.search(pattern, text, re.M) else "false"), None
        match = re.search(pattern, text, re.M)
    except re.error as exc:
        return None, f"invalid probe regex: {exc}"
    if not match:
        return None, "probe pattern did not match"
    if match.groups():
        return match.group(1), None
    return match.group(0), None


def load_facts(root: Path, add) -> dict:
    path = root / FACTS_FILE
    if not path.is_file():
        add("DOC012", FACTS_FILE, 1, "fact registry is missing")
        return {}
    try:
        data = json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        add("DOC012", FACTS_FILE, 1, f"fact registry is not JSON: {exc}")
        return {}
    if not isinstance(data, dict):
        add("DOC012", FACTS_FILE, 1, "fact registry must be a JSON object")
        return {}
    return data


def load_invariants(root: Path, add) -> list[dict[str, str]]:
    path = root / INVARIANTS_FILE
    if not path.is_file():
        add("DOC012", INVARIANTS_FILE, 1, "invariants table is missing")
        return []
    rows: list[dict[str, str]] = []
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            required = {"id", "kind", "code_symbol", "actual_value", "doc_home", "check_rule"}
            if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                add("DOC012", INVARIANTS_FILE, 1, f"invariants header must contain {sorted(required)}")
                return []
            for row in reader:
                rows.append({key: (value or "").strip() for key, value in row.items()})
    except OSError as exc:
        add("DOC012", INVARIANTS_FILE, 1, f"cannot read invariants table: {exc}")
    return rows


def check_facts(root: Path, files: list[Path], headers: dict[str, dict[str, str]], facts: dict, add) -> None:
    if not facts:
        return
    rows = load_invariants(root, add)
    row_by_key = {(row.get("kind", ""), row.get("id", "")): row for row in rows}
    seen: set[str] = set()
    for fact in facts.get("facts", []):
        if not isinstance(fact, dict):
            add("DOC012", FACTS_FILE, 1, "fact entry must be an object")
            continue
        fact_id = fact.get("id")
        home = fact.get("home")
        aliases = fact.get("aliases", [])
        if not isinstance(fact_id, str) or not fact_id:
            add("DOC012", FACTS_FILE, 1, "fact has no id")
            continue
        if fact_id in seen:
            add("DOC012", FACTS_FILE, 1, f"duplicate fact id: {fact_id}")
        seen.add(fact_id)
        if not isinstance(home, str) or not (root / home).is_file():
            add("DOC012", FACTS_FILE, 1, f"{fact_id}: home does not exist: {home!r}")
            continue
        if not isinstance(aliases, list) or not all(isinstance(item, str) and len(item) >= 4 for item in aliases):
            add("DOC012", FACTS_FILE, 1, f"{fact_id}: aliases must be strings of at least 4 chars")
            aliases = []
        value = fact.get("value")
        probe = fact.get("probe")
        if value is None or not isinstance(probe, dict):
            add("DOC012", FACTS_FILE, 1, f"{fact_id}: value and probe are required")
            continue
        row = row_by_key.get(("fact", fact_id))
        if row is None:
            add("DOC012", INVARIANTS_FILE, 1, f"{fact_id}: missing from invariants.tsv")
        else:
            if normalize(row.get("actual_value", "")) != normalize(str(value)):
                add("DOC012", INVARIANTS_FILE, 1,
                    f"{fact_id}: invariants value {row.get('actual_value')!r} != registry {value!r}")
            if row.get("doc_home") != home:
                add("DOC012", INVARIANTS_FILE, 1,
                    f"{fact_id}: invariants home {row.get('doc_home')!r} != registry {home!r}")
        actual, error = run_probe(root, probe)
        if error:
            add("DOC013", FACTS_FILE, 1, f"{fact_id}: {error}")
        elif actual != "manual" and normalize(actual or "") != normalize(str(value)):
            add("DOC013", FACTS_FILE, 1, f"{fact_id}: code has {actual!r}, registry expects {value!r}")
        home_text = read_text(root / home)
        needles = aliases or [str(value)]
        if not any(needle in home_text for needle in needles):
            add("DOC012", home, 1, f"{fact_id}: home does not state the fact ({needles!r})")
        allowed = set(fact.get("scope", [])) | {home}
        for path in files:
            rp = rel(root, path)
            if rp in allowed or rp == FACTS_FILE or is_template(rp):
                continue
            status = headers.get(rp, {}).get("status", "current")
            if status in ("snapshot", "imported", "archived", "draft"):
                continue
            text = read_text(path)
            for alias in aliases:
                if alias in text:
                    add("DOC014", rp, find_line(text, alias), f"{fact_id} is restated outside its home ({home}): {alias!r}")

    for conflict in facts.get("conflicts", []):
        if not isinstance(conflict, dict):
            add("DOC018", FACTS_FILE, 1, "conflict entry must be an object")
            continue
        cid = conflict.get("id", "?")
        status = conflict.get("status")
        issue = str(conflict.get("issue", ""))
        review_by = str(conflict.get("review_by", ""))
        home = conflict.get("home")
        probe = conflict.get("code")
        if status not in ("open", "closed"):
            add("DOC018", FACTS_FILE, 1, f"{cid}: status must be open or closed")
            continue
        if not re.match(r"^(?:#\d+|P\d+)$", issue):
            add("DOC018", FACTS_FILE, 1, f"{cid}: tracker must be #N (filed) or P<N> (planned migration phase)")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", review_by):
            add("DOC018", FACTS_FILE, 1, f"{cid}: review_by must be YYYY-MM-DD")
        elif status == "open":
            try:
                if date.fromisoformat(review_by) < date.today():
                    add("DOC018", FACTS_FILE, 1, f"{cid}: review_by {review_by} has expired")
            except ValueError:
                add("DOC018", FACTS_FILE, 1, f"{cid}: review_by is not a valid date")
        actual, error = run_probe(root, probe) if isinstance(probe, dict) else (None, "missing code probe")
        matched = error is None and actual in ("true", "manual")
        if status == "open" and not matched:
            add("DOC018", FACTS_FILE, 1, f"{cid}: open conflict no longer reproduces in code; close it")
        if status == "closed" and matched:
            add("DOC018", FACTS_FILE, 1, f"{cid}: conflict is marked closed but the code probe still matches")
        if isinstance(home, str) and (root / home).is_file():
            fields = header_fields(read_text(root / home))
            if issue not in fields.get("known conflicts", ""):
                add("DOC018", home, 1, f"{cid}: home header does not list `Known conflicts: {issue}`")
        row = row_by_key.get(("conflict", cid))
        if row is None:
            add("DOC012", INVARIANTS_FILE, 1, f"{cid}: missing from invariants.tsv")
        elif row.get("doc_home") != home:
            add("DOC012", INVARIANTS_FILE, 1, f"{cid}: invariants home {row.get('doc_home')!r} != registry {home!r}")
    known = {fact.get("id") for fact in facts.get("facts", []) if isinstance(fact, dict)}
    known |= {conflict.get("id") for conflict in facts.get("conflicts", []) if isinstance(conflict, dict)}
    for row in rows:
        if row.get("id") not in known:
            add("DOC012", INVARIANTS_FILE, 1, f"{row.get('id')!r}: row has no entry in tools/doc-facts.json")


# ---------------------------------------------------------------------------
# DOC015 assets / DOC017 budgets / DOC019 queue / DOC021 token / DOC022 voices
# ---------------------------------------------------------------------------

def registered_asset(root: Path, rel_path: str) -> bool:
    index = root / DOCS_INDEX
    if not index.is_file():
        return False
    text = read_text(index)
    tokens = re.findall(r"`([^`\n]+)`", text)
    tokens += [match.group(1) for match in re.finditer(r"\]\(([^)\s]+)\)", text)]
    for token in tokens:
        token = token.strip().rstrip(".,;:")
        if "*" in token and fnmatch.fnmatch(rel_path, token):
            return True
    return False


def check_assets(root: Path, files: list[Path], add) -> None:
    corpus = "\n".join(read_text(path) for path in files)
    docs = root / "docs"
    if not docs.is_dir():
        return
    for path in sorted(docs.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in ASSET_SUFFIXES:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        rp = rel(root, path)
        if path.name in corpus or registered_asset(root, rp):
            continue
        add("DOC015", rp, 1, "asset is not referenced by any Markdown file and is not in the docs/README asset registry")


def check_budgets(root: Path, add) -> None:
    checked: set[str] = set()
    for rel_path, budget in BUDGETS.items():
        path = root / rel_path
        if not path.is_file():
            continue
        checked.add(rel_path)
        lines = len(read_text(path).splitlines())
        if lines > budget:
            add("DOC017", rel_path, 1, f"{lines} lines exceeds budget {budget}")
    for pattern, budget in BUDGET_GLOBS.items():
        for path in sorted(root.glob(pattern)):
            if not path.is_file() or path.name == "README.md":
                continue
            rp = rel(root, path)
            if rp in checked:
                continue
            checked.add(rp)
            lines = len(read_text(path).splitlines())
            if lines > budget:
                add("DOC017", rp, 1, f"{lines} lines exceeds budget {budget}")


def check_one_queue(root: Path, files: list[Path], headers: dict[str, dict[str, str]], add) -> None:
    path = root / QUEUE_FILE
    if not path.is_file():
        add("DOC019", QUEUE_FILE, 1, "work-queue policy page is missing")
    else:
        text = read_text(path)
        for no, line in enumerate(text.splitlines(), start=1):
            if re.search(r"\bW-\d{3}\b", line):
                add("DOC019", QUEUE_FILE, no, "repo-local queue item id (W-###); GitHub issues are the only queue")
            if re.match(r"^\|\s*(?:now|next|blocked|done)\s*\|", line, re.I):
                add("DOC019", QUEUE_FILE, no, "queue state table row; the policy page must not track items")

    roadmap = root / "docs/04-roadmap.md"
    if roadmap.is_file():
        lines = read_text(roadmap).splitlines()
        in_view = False
        level = 0
        for no, line in enumerate(lines, start=1):
            heading = re.match(r"^(#{1,6})\s+(.*)$", line)
            if heading:
                title = heading.group(2).strip().lower()
                in_view = bool(re.search(r"\b(now|next|later)\b|现在|接下来", title))
                level = len(heading.group(1))
                continue
            if not in_view:
                continue
            if heading and len(heading.group(1)) <= level:
                in_view = False
            stripped = line.strip()
            if not stripped.startswith("|"):
                continue
            if re.match(r"^\|\s*[-: ]+\|", stripped) or re.match(r"^\|\s*(?:item|主题|theme)", stripped, re.I):
                continue
            if not re.search(r"#\d+", stripped):
                add("DOC019", "docs/04-roadmap.md", no, "now/next/later row does not link a GitHub issue (#N)")

    for md in files:
        rp = rel(root, md)
        status = headers.get(rp, {}).get("status", "current")
        if status in ("snapshot", "imported", "draft", "archived") or is_template(rp):
            continue
        if rp.startswith("docs/changes/"):
            continue
        for no, line in enumerate(read_text(md).splitlines(), start=1):
            match = LIVE_STATUS_RE.search(line)
            if match:
                add("DOC019", rp, no, f"live status outside the issue queue: {match.group(0)}")
    for spec in sorted((root / "docs/specs").glob("*.md")) if (root / "docs/specs").is_dir() else []:
        rp = rel(root, spec)
        if rp.endswith("/README.md"):
            continue
        for no, line in enumerate(read_text(spec).splitlines(), start=1):
            if re.search(r"(?:见|see)\s+issue\s+#\d+", line, re.I):
                add("DOC019", rp, no, "spec points at an issue as its home; the spec body must carry the contract")


def check_stale_tokens(root: Path, files: list[Path], headers: dict[str, dict[str, str]], add) -> None:
    for md in files:
        rp = rel(root, md)
        status = headers.get(rp, {}).get("status", "current")
        if status in ("snapshot", "imported", "archived"):
            continue
        for no, line in enumerate(read_text(md).splitlines(), start=1):
            if STALE_TOKEN_RE.search(line):
                add("DOC021", rp, no, "retired canvas token #12141A in a live doc")
    docs = root / "docs"
    if docs.is_dir():
        for svg in sorted(docs.rglob("*.svg")):
            if any(part in SKIP_DIRS for part in svg.relative_to(root).parts):
                continue
            for no, line in enumerate(read_text(svg).splitlines(), start=1):
                if STALE_TOKEN_RE.search(line):
                    add("DOC021", rel(root, svg), no, "retired canvas token #12141A in an SVG asset")


def check_sole_source(root: Path, files: list[Path], add) -> None:
    for path in files:
        rp = rel(root, path)
        if rp in SOLE_SOURCE_ALLOWED:
            continue
        for no, line in enumerate(read_text(path).splitlines(), start=1):
            match = SOLE_SOURCE_RE.search(line)
            if match:
                add("DOC022", rp, no, f"sole-source claim outside the allowed files: {match.group(0)}")


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

class GitPlumbingError(RuntimeError):
    """A git command required by H1 failed."""


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    except OSError as exc:
        return subprocess.CompletedProcess(["git", *args], 2, b"", str(exc).encode("utf-8", "replace"))


def _decode_path(raw: bytes) -> str:
    return raw.decode("utf-8", "surrogateescape")


def _git_available(root: Path) -> bool:
    if not (root / ".git").exists():
        return False
    if _git(root, "rev-parse", "--git-dir").returncode != 0:
        raise GitPlumbingError("cannot read the git repository")
    return True


def _staged_entries(root: Path, pathspec: str | None) -> list[tuple[str, str]] | None:
    command = [
        "-c", "core.quotePath=false", "diff", "--cached", "--name-status",
        "-z", "--no-renames",
    ]
    if pathspec is not None:
        command += ["--", pathspec]
    result = _git(root, *command)
    if result.returncode != 0:
        return None
    parts = result.stdout.split(b"\0")
    if parts and parts[-1] == b"":
        parts.pop()
    if len(parts) % 2 != 0:
        return None
    entries: list[tuple[str, str]] = []
    for index in range(0, len(parts), 2):
        try:
            status = parts[index].decode("ascii")
        except UnicodeDecodeError:
            return None
        if not status or status[0] in "RC":
            return None
        entries.append((status, _decode_path(parts[index + 1])))
    return entries


def _head_skill_paths(root: Path) -> tuple[list[str], list[str], bool]:
    """Return (canonical, non-canonical, has_head). Unborn HEAD returns ([], [], False)."""
    if _git(root, "rev-parse", "--verify", "-q", "HEAD").returncode != 0:
        if _git(root, "symbolic-ref", "--quiet", "HEAD").returncode == 0:
            return [], [], False
        raise GitPlumbingError("cannot read HEAD")
    result = _git(root, "ls-tree", "-r", "-z", "--name-only", "HEAD")
    if result.returncode != 0:
        raise GitPlumbingError("cannot read the HEAD tree")
    canonical: list[str] = []
    noncanonical: list[str] = []
    for raw in result.stdout.split(b"\0"):
        if not raw:
            continue
        path = _decode_path(raw)
        folded = path.casefold()
        if not (folded.startswith(".claude/skills/") and folded.endswith("/skill.md")):
            continue
        if SKILL_PATH_RE.fullmatch(path):
            canonical.append(path)
        else:
            noncanonical.append(path)
    return canonical, noncanonical, True


def _index_entries(root: Path, path: str | None = None) -> list[tuple[str, str, str, str]]:
    command = ["ls-files", "-s", "-z"]
    if path is not None:
        command += ["--", path]
    result = _git(root, *command)
    if result.returncode != 0:
        return []
    entries: list[tuple[str, str, str, str]] = []
    for raw in result.stdout.split(b"\0"):
        if not raw:
            continue
        meta, sep, name = raw.partition(b"\t")
        if not sep:
            continue
        fields = meta.decode("ascii", "replace").split()
        if len(fields) != 3:
            continue
        entries.append((fields[0], fields[1], fields[2], _decode_path(name)))
    return entries


def _blob_size(root: Path, oid: str) -> int | None:
    result = _git(root, "cat-file", "-s", oid)
    if result.returncode != 0:
        return None
    try:
        return int(result.stdout.strip())
    except ValueError:
        return None


def _content_at(root: Path, path: str) -> bytes | None:
    """Index content for an added/modified path, else HEAD; None when deleted or absent."""
    entries = _staged_entries(root, path)
    if entries is not None:
        statuses = {status for status, name in entries if name == path}
        if "D" in statuses:
            return None
        if statuses & {"A", "M"}:
            result = _git(root, "show", f":{path}")
            return result.stdout if result.returncode == 0 else None
    result = _git(root, "show", f"HEAD:{path}")
    return result.stdout if result.returncode == 0 else None


def _looks_like_path_token(token: str) -> bool:
    return (
        "/" in token
        or "\\" in token
        or "://" in token
        or token.startswith("~")
        or re.match(r"[A-Za-z]:[\\/]", token) is not None
        or re.search(r"\.(?:md|swift|py|sh|json|ya?ml|txt|csv|tsv)$", token) is not None
        or token in (".", "..")
        or "%" in token
        or "<" in token
        or ">" in token
    )


def _pointer_target(body: str) -> tuple[list[str], str | None]:
    errors: list[str] = []
    spans = [
        (match.group(0), match.group(1).strip())
        for match in re.finditer(r"`([^`\n]+)`", body)
    ]
    targets: set[str] = set()
    for _raw, span in spans:
        if PROGRAM_PAGE_RE.fullmatch(span):
            targets.add(span)
        elif _looks_like_path_token(span):
            errors.append(f"SA6 backticked path is not the program-page pointer: {span}")
    if len(targets) != 1:
        errors.append("SA6 body must contain exactly one distinct docs/agents program-page pointer")
        target = None
    else:
        target = next(iter(targets))
    stripped = body
    for raw, _span in spans:
        stripped = stripped.replace(raw, "")
    if LINK_RE.search(stripped) or re.search(r"^\s*\[[^\]]+\]:", stripped, re.M):
        errors.append("SA6 Markdown links are not allowed in the body")
    if re.search(r"(?<!\w)#[A-Za-z0-9_-]+", stripped):
        errors.append("SA6 fragments are not allowed in the body")
    if "://" in stripped or "mailto:" in stripped or "www." in stripped:
        errors.append("SA6 external URLs are not allowed in the body")
    if "docs/" in stripped:
        errors.append("SA6 docs references must be the single backticked program-page pointer")
    if re.search(r"(?:^|[\s/])\.\.(?:[\s/]|$)", stripped):
        errors.append("SA6 .. is not allowed in the body")
    if re.search(r"(?<![\w./-])[\w.-]+\.(?:md|swift|py|sh|json|ya?ml|txt|csv|tsv)\b", stripped):
        errors.append("SA6 path-shaped tokens are not allowed in the body")
    return list(dict.fromkeys(errors)), target


def _parse_skill_document(data: bytes, name: str) -> tuple[list[str], str | None]:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return ["SA4 file is not valid UTF-8"], None
    if text.startswith("﻿"):
        return ["SA4 frontmatter must not start with a BOM"], None
    if "\r" in text:
        return ["SA4 file must use LF line endings"], None
    if any(ord(char) < 0x20 and char != "\n" for char in text):
        return ["SA5 body contains a control character"], None
    if any(char in text for char in ("\u2028", "\u2029", "\x85", "\x0b", "\x0c")):
        return ["SA5 body contains a non-LF line separator"], None
    if not text.startswith("---\n"):
        return ["SA4 frontmatter must start with ---"], None
    lines = text.split("\n")
    try:
        close = lines.index("---", 1)
    except ValueError:
        return ["SA4 frontmatter has no closing ---"], None
    front = lines[1:close]
    if len(front) != 3:
        return ["SA4 frontmatter must contain exactly name, description and disable-model-invocation"], None
    if not front[0].startswith("name: ") or front[0][len("name: "):] != name:
        return ["SA4 name must match the skill directory"], None
    prefix = 'description: "'
    if not front[1].startswith(prefix) or not front[1].endswith('"'):
        return ["SA4 description must be one double-quoted line"], None
    description = front[1][len(prefix):-1]
    if '"' in description or "\\" in description or not (1 <= len(description) <= SKILL_DESCRIPTION_MAX_CHARS):
        return [f"SA4 description must be 1-{SKILL_DESCRIPTION_MAX_CHARS} characters without quotes or backslashes"], None
    if front[2] != "disable-model-invocation: true":
        return ["SA4 disable-model-invocation: true is required"], None
    if not text.endswith("\n") or text.endswith("\n\n"):
        return ["SA5 body must end with exactly one newline"], None
    body_lines = lines[close + 1:]
    if body_lines and body_lines[-1] == "":
        body_lines.pop()
    if body_lines and body_lines[0] == "":
        body_lines.pop(0)
    if len(body_lines) > SKILL_BODY_MAX_LINES:
        return [f"SA5 body exceeds {SKILL_BODY_MAX_LINES} lines"], None
    if sum(len(line) for line in body_lines) > SKILL_BODY_MAX_CHARS:
        return [f"SA5 body exceeds {SKILL_BODY_MAX_CHARS} characters"], None
    body = "\n".join(body_lines)
    errors: list[str] = []
    if re.search(r"/(?:Users|home)/|(?:^|\s)~/|[A-Za-z]:[\\/]", body):
        errors.append("SA5 body must not contain absolute local paths")
    pointer_errors, target = _pointer_target(body)
    errors.extend(pointer_errors)
    return errors, target


def _normalise_registry_target(token: str) -> str | None:
    token = token.strip().strip("`")
    if token.startswith("docs/"):
        return token
    if token.startswith("agents/"):
        return "docs/" + token
    return None


def _skills_map_rows(text: str) -> list[tuple[str, bool, set[str]]]:
    rows: list[tuple[str, bool, set[str]]] = []
    in_comment = False
    for _no, line, in_fence in masked_lines(text):
        if in_fence:
            continue
        if in_comment:
            if "-->" in line:
                in_comment = False
            continue
        if "<!--" in line:
            before, _marker, after = line.partition("<!--")
            if "-->" not in after:
                in_comment = True
            line = before
        if line.startswith("    ") or line.startswith("\t"):
            continue
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        match = re.fullmatch(r"`([a-z0-9]+(?:-[a-z0-9]+)*)`( \(repo skill\))?", cells[0])
        if not match:
            continue
        tokens = [span.strip() for span in re.findall(r"`([^`\n]+)`", line)]
        tokens += [target.strip() for target in LINK_RE.findall(line)]
        targets = {
            normalised for token in tokens
            if (normalised := _normalise_registry_target(token))
        }
        rows.append((match.group(1), bool(match.group(2)), targets))
    return rows


def _registry_row_added(root: Path, name: str, target: str) -> bool:
    entries = _staged_entries(root, "docs/skills-map.md")
    if not entries or not any(
        status in ("A", "M") and path == "docs/skills-map.md" for status, path in entries
    ):
        return False
    index_data = _content_at(root, "docs/skills-map.md")
    if index_data is None:
        return False
    index_rows = _skills_map_rows(index_data.decode("utf-8", "replace"))
    if not any(row_name == name and target in targets for row_name, _is_repo, targets in index_rows):
        return False
    head = _git(root, "show", "HEAD:docs/skills-map.md")
    if head.returncode == 0:
        head_rows = _skills_map_rows(head.stdout.decode("utf-8", "replace"))
        if any(row_name == name and target in targets for row_name, _is_repo, targets in head_rows):
            return False
    return True


def _standing_findings(
    root: Path,
    staged_skills: list[str],
    head_paths: list[str],
    has_head: bool,
) -> list[Finding]:
    findings: list[Finding] = []
    if not has_head:
        return findings
    skill_paths = list(head_paths)
    for path in staged_skills:
        if path not in skill_paths:
            skill_paths.append(path)
    tracked: dict[str, str] = {}
    for path in skill_paths:
        match = SKILL_PATH_RE.fullmatch(path)
        if not match:
            continue
        key = match.group(1).casefold()
        if key in tracked:
            findings.append(Finding("H1", path, 0, "SA8 duplicate tracked skill name"))
            continue
        tracked[key] = path
    map_data = _content_at(root, "docs/skills-map.md")
    if map_data is None:
        for path in tracked.values():
            findings.append(Finding("H1", path, 0, "SA8 docs/skills-map.md is missing"))
        return findings
    rows = _skills_map_rows(map_data.decode("utf-8", "replace"))
    row_names = {name for name, _is_repo, _targets in rows}
    for _key, path in tracked.items():
        name = SKILL_PATH_RE.fullmatch(path).group(1)
        if name not in row_names:
            findings.append(Finding("H1", path, 0, "SA8 tracked skill has no skills-map row"))
            continue
        if name in LEGACY_SKILLS:
            continue
        targets: set[str] = set()
        for row_name, _is_repo, row_targets in rows:
            if row_name == name:
                targets |= {target for target in row_targets if target.startswith("docs/agents/")}
        if len(targets) != 1:
            findings.append(Finding("H1", path, 0, "SA8 admitted skill row must name exactly one docs/agents program page"))
            continue
        target = next(iter(targets))
        if _content_at(root, target) is None:
            findings.append(Finding("H1", path, 0, f"SA8 program page is not tracked: {target}"))
            continue
        skill_data = _content_at(root, path)
        if skill_data is None:
            findings.append(Finding("H1", path, 0, "SA8 cannot read the tracked SKILL.md"))
            continue
        _errors, skill_target = _parse_skill_document(skill_data, name)
        if skill_target != target:
            findings.append(Finding("H1", path, 0, "SA8 SKILL.md pointer does not match the registry row"))
    for name, is_repo, _targets in rows:
        if is_repo and name.casefold() not in tracked:
            findings.append(Finding("H1", "docs/skills-map.md", 0, f"SA8 (repo skill) row has no tracked skill: {name}"))
    return findings


def collect_skill_findings(root: Path) -> tuple[int, list[Finding]]:
    """Collect H1 findings for the staged skill set and standing invariants."""
    try:
        if not _git_available(root):
            return 0, []
        head_paths, noncanonical, has_head = _head_skill_paths(root)
        staged_all = _staged_entries(root, None)
    except GitPlumbingError:
        return 2, []
    if staged_all is None:
        return 2, []
    findings: list[Finding] = []
    for path in noncanonical:
        findings.append(Finding("H1", path, 0, "SA1 tracked skill path is not canonical"))
    claude_staged = [
        (status, path) for status, path in staged_all
        if path.casefold().startswith(".claude/")
    ]
    staged_paths = {path for _status, path in claude_staged}
    head_path_set = set(head_paths) | set(noncanonical)
    candidates: list[str] = []
    for status, path in claude_staged:
        match = SKILL_PATH_RE.fullmatch(path)
        if status == "A" and match:
            candidates.append(path)
            continue
        findings.append(Finding(
            "H1", path, 0,
            "SA2 only new canonical .claude/skills/<kebab>/SKILL.md paths may be staged",
        ))
    for mode, oid, stage, path in _index_entries(root, None):
        if not path.casefold().startswith(".claude/"):
            continue
        if path in staged_paths or path in head_path_set:
            continue
        size = _blob_size(root, oid)
        if SKILL_PATH_RE.fullmatch(path) and mode == "100644" and stage == "0" and size == 0:
            findings.append(Finding("H1", path, 0, "SA3 intent-to-add SKILL.md is an empty blob"))
        else:
            findings.append(Finding("H1", path, 0, "SA2 index path is not a staged addition"))
    head_names = {
        match.group(1).casefold()
        for path in head_paths
        if (match := SKILL_PATH_RE.fullmatch(path))
    }
    for path in candidates:
        name = SKILL_PATH_RE.fullmatch(path).group(1)
        if name.casefold() in head_names:
            findings.append(Finding("H1", path, 0, "SA1 skill name already exists"))
        entries = _index_entries(root, path)
        if len(entries) != 1 or entries[0][0] != "100644" or entries[0][2] != "0":
            findings.append(Finding("H1", path, 0, "SA3 SKILL.md must be a regular 100644 file at stage 0"))
            continue
        size = _blob_size(root, entries[0][1])
        if size is None or size <= 0:
            findings.append(Finding("H1", path, 0, "SA3 SKILL.md blob is empty or unreadable"))
            continue
        if size > SKILL_MAX_BYTES:
            findings.append(Finding("H1", path, 0, "SA5 SKILL.md blob exceeds 16 KB"))
            continue
        data = _content_at(root, path)
        if data is None:
            findings.append(Finding("H1", path, 0, "SA3 cannot read SKILL.md from the index"))
            continue
        errors, target = _parse_skill_document(data, name)
        findings.extend(Finding("H1", path, 0, error) for error in errors)
        if target is None:
            continue
        target_entries = _staged_entries(root, target)
        if not target_entries or not any(
            status in ("A", "M") and item == target for status, item in target_entries
        ):
            findings.append(Finding("H1", path, 0, "SA7 program page must be added or modified in the same commit"))
            continue
        target_index = _index_entries(root, target)
        if len(target_index) != 1 or target_index[0][0] != "100644" or target_index[0][2] != "0":
            findings.append(Finding("H1", path, 0, "SA7 program page must be a regular 100644 file at stage 0"))
            continue
        target_size = _blob_size(root, target_index[0][1])
        if target_size is None or target_size <= 0:
            findings.append(Finding("H1", path, 0, "SA7 program page blob is empty"))
            continue
        if not _registry_row_added(root, name, target):
            findings.append(Finding("H1", path, 0, "SA7 docs/skills-map.md must add a (repo skill) row for the program page"))
    findings.extend(_standing_findings(root, candidates, head_paths, has_head))
    seen: set[str] = set()
    unique: list[Finding] = []
    for finding in findings:
        key = finding.key()
        if key in seen:
            continue
        seen.add(key)
        unique.append(finding)
    return 0, unique


def guard_skills(root: Path) -> int:
    """H1: project-skill admission and tracked SKILL.md immutability."""
    try:
        if not _git_available(root):
            print("[OK] H1 no git repository; guard not applicable")
            return 0
    except GitPlumbingError:
        print("[FAIL] H1 cannot read the git repository")
        return 2
    code, findings = collect_skill_findings(root)
    if code == 2:
        print("[FAIL] H1 cannot read HEAD or the git index")
        return 2
    for finding in findings:
        print(f"[FAIL] H1 {finding.message}: {finding.path}")
    if findings:
        return 1
    print("[OK] H1 skill admission clean")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="check-docs: MyBuddy documentation gate")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--rules", default="", help="comma-separated rule IDs to run")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--warn-only", action="store_true")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--write-baseline", type=Path)
    parser.add_argument(
        "--guard-skills", action="store_true",
        help="H1: enforce project-skill admission (SA1-SA8) and tracked SKILL.md immutability",
    )
    args = parser.parse_args(argv)

    root = args.root.expanduser().resolve()
    if not root.is_dir():
        print(f"[FAIL] root does not exist: {root}")
        return 2

    if args.guard_skills:
        return guard_skills(root)

    selected = {item.strip() for item in args.rules.split(",") if item.strip()} or None

    def enabled(rule: str) -> bool:
        return selected is None or rule in selected

    findings: list[Finding] = []

    def add(rule: str, path: str, line: int, message: str) -> None:
        if enabled(rule):
            findings.append(Finding(rule, path, line, message))

    if selected is None or "H1" in selected:
        h1_code, h1_findings = collect_skill_findings(root)
        if h1_code == 2:
            print("[FAIL] H1 cannot read the git index")
            return 2
        findings.extend(h1_findings)

    files = iter_markdown(root)
    facts: dict = {}
    need_facts = any(enabled(rule) for rule in ("DOC008", "DOC012", "DOC013", "DOC014", "DOC018"))
    if need_facts:
        facts = load_facts(root, add)

    if enabled("DOC001") or enabled("DOC008"):
        check_links(root, files, add)
    if enabled("DOC002"):
        check_backtick_paths(root, files, add)
    if enabled("DOC016"):
        check_cli_flags(root, files, add)
    if enabled("DOC003"):
        check_fences(root, files, add)
    if enabled("DOC004"):
        check_registration(root, files, add)
    headers: dict[str, dict[str, str]] = {}
    if any(enabled(rule) for rule in ("DOC005", "DOC006", "DOC007", "DOC009", "DOC014", "DOC019", "DOC021")):
        headers = check_headers_and_placeholders(root, files, add)
    if enabled("DOC006") or enabled("DOC020"):
        check_d_refs(root, files, headers, add)
    if enabled("DOC008"):
        check_provenance(root, files, facts, add)
    if enabled("DOC009"):
        check_specs(root, files, headers, add)
    if enabled("DOC010") or enabled("DOC019"):
        check_changes(root, add)
    if enabled("DOC011"):
        check_archive(root, add)
    if any(enabled(rule) for rule in ("DOC012", "DOC013", "DOC014", "DOC018")):
        check_facts(root, files, headers, facts, add)
    if enabled("DOC015"):
        check_assets(root, files, add)
    if enabled("DOC017"):
        check_budgets(root, add)
    if enabled("DOC019"):
        check_one_queue(root, files, headers, add)
    if enabled("DOC021"):
        check_stale_tokens(root, files, headers, add)
    if enabled("DOC022"):
        check_sole_source(root, files, add)
    if enabled("DOC023"):
        check_research_headers(root, files, add)
    if enabled("DOC024"):
        check_anchors(root, files, add)

    findings.sort(key=lambda item: (item.rule, item.path, item.line, item.message))

    if args.write_baseline:
        payload = {"version": 1, "violations": [item.to_json() for item in findings]}
        args.write_baseline.parent.mkdir(parents=True, exist_ok=True)
        args.write_baseline.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[OK] wrote baseline with {len(findings)} entries to {args.write_baseline}")
        return 0

    baseline_counts: Counter[str] = Counter()
    if args.baseline:
        if not args.baseline.is_file():
            print(f"[FAIL] baseline is unreadable: {args.baseline}")
            return 2
        try:
            payload = json.loads(read_text(args.baseline))
            baseline_counts = Counter(
                f"{item['rule']}|{item['path']}|{item['message']}"
                for item in payload.get("violations", [])
            )
        except (json.JSONDecodeError, KeyError, TypeError):
            print(f"[FAIL] baseline is unreadable: {args.baseline}")
            return 2

    # A baseline entry suppresses exactly one occurrence. Reusing a set would
    # hide a second identical finding in the same file (same rule/path/message).
    remaining = baseline_counts.copy()
    new: list[Finding] = []
    for item in findings:
        if item.rule == "H1":
            new.append(item)
            continue
        key = item.key()
        if remaining.get(key, 0) > 0:
            remaining[key] -= 1
        else:
            new.append(item)
    suppressed = len(findings) - len(new)
    new_blocking = [item for item in new if item.rule not in ADVISORY_RULES]

    if args.json:
        print(json.dumps({
            "root": str(root),
            "scanned": len(files),
            "total": len(findings),
            "baseline_suppressed": suppressed,
            "new": [item.to_json() for item in new],
            "counts": {
                rule: sum(1 for item in findings if item.rule == rule)
                for rule in sorted({item.rule for item in findings})
            },
        }, ensure_ascii=False, indent=2))
    else:
        for item in new:
            marker = "WARN" if item.rule in ADVISORY_RULES else "FAIL"
            print(f"[{marker}] {item.rule} {item.path}:{item.line} {item.message}")
        counts = {
            rule: sum(1 for item in findings if item.rule == rule)
            for rule in sorted({item.rule for item in findings})
        }
        summary = ", ".join(f"{rule}={count}" for rule, count in counts.items()) or "none"
        status = "OK" if not new_blocking else "FAIL"
        print(f"[{status}] scanned {len(files)} markdown files; {len(findings)} findings "
              f"({summary}); baseline suppressed {suppressed}; new blocking {len(new_blocking)}")

    if new_blocking and (not args.warn_only or any(item.rule == "H1" for item in new_blocking)):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
