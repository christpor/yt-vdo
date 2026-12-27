#!/usr/bin/env python3
"""Validate an agent-skill package using only the Python standard library."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FRONTMATTER_RE = re.compile(r"\A---\s*\n(?P<body>.*?)\n---\s*\n", re.DOTALL)
MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
BANNED_MARKERS = (
    re.compile(r"\bTODO\b(?!\.md\b)", re.IGNORECASE),
    re.compile(r"\bTBD\b", re.IGNORECASE),
    re.compile(r"\bFIXME\b", re.IGNORECASE),
    re.compile(r"<placeholder>", re.IGNORECASE),
    re.compile(r"\[insert(?:\s+[^\]]*)?\]", re.IGNORECASE),
    re.compile(r"lorem" + r" ipsum", re.IGNORECASE),
    re.compile(r"coming soon", re.IGNORECASE),
)
SECRET_ASSIGNMENT_RE = re.compile(
    r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password|private[_-]?key)\b\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{12,}"
)

GENERATOR_REQUIRED = (
    "SKILL.md",
    "manifest.json",
    "references/01-domain-heuristics.md",
    "references/02-folder-scaffolding.md",
    "references/03-anti-slop-guardrails.md",
    "references/04-tdd-eval-methodology.md",
    "templates/artifact-templates/skill_artifact_contract.json",
    "scripts/create_skill.py",
    "scripts/validate_skill.py",
    "scripts/run_skill_evals.py",
    "scripts/package_skill.py",
    "evals/eval_matrix.json",
)

GENERATED_REQUIRED = (
    "SKILL.md",
    "manifest.json",
    "references/01-mental-model.md",
    "references/02-execution-runbook.md",
    "references/03-security-and-edge.md",
    "scripts/validate.py",
    "scripts/run_evals.py",
    "evals/eval_matrix.json",
)
GENERATED_CONTRACT_CANDIDATES = (
    "assets/artifact_contract.json",
    "templates/artifact-templates/artifact_contract.json",
)


def record(checks: list[dict[str, str]], name: str, status: str, detail: str) -> None:
    checks.append({"name": name, "status": status, "detail": detail})


def load_json(path: Path, errors: list[str], checks: list[dict[str, str]]) -> Any | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"invalid JSON in {path.relative_to(path.parent.parent if path.parent.name == 'evals' else path.parent)}: {exc}")
        record(checks, f"json:{path.name}", "fail", str(exc))
        return None
    record(checks, f"json:{path.name}", "pass", "parseable JSON")
    return value


def parse_frontmatter(text: str) -> dict[str, str] | None:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None
    values: dict[str, str] = {}
    for raw_line in match.group("body").splitlines():
        if not raw_line or raw_line[0].isspace() or ":" not in raw_line:
            continue
        key, value = raw_line.split(":", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def iter_markdown_files(target: Path) -> Iterable[Path]:
    yield from sorted(target.rglob("*.md"))


def is_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def check_markdown_links(target: Path, errors: list[str], checks: list[dict[str, str]]) -> None:
    bad_links: list[str] = []
    for markdown_path in iter_markdown_files(target):
        text = markdown_path.read_text(encoding="utf-8")
        for raw_destination in MARKDOWN_LINK_RE.findall(text):
            destination = raw_destination.strip().split(maxsplit=1)[0]
            destination = destination.split("#", 1)[0]
            if not destination or destination.startswith(("http://", "https://", "mailto:", "tel:")):
                continue
            if destination.startswith("<") and destination.endswith(">"):
                destination = destination[1:-1]
            candidate = (markdown_path.parent / destination).resolve()
            if Path(destination).is_absolute() or not is_inside(candidate, target) or not candidate.exists():
                bad_links.append(f"{markdown_path.relative_to(target)} -> {raw_destination}")
    if bad_links:
        errors.extend(f"invalid relative link: {item}" for item in bad_links)
        record(checks, "markdown-links", "fail", "; ".join(bad_links))
    else:
        record(checks, "markdown-links", "pass", "all local links resolve inside target")


def scan_banned_content(target: Path, errors: list[str], checks: list[dict[str, str]]) -> None:
    findings: list[str] = []
    for path in sorted(target.rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".json"}:
            continue
        rel = path.relative_to(target).as_posix()
        if rel.startswith("evals/") or rel.endswith("03-anti-slop-guardrails.md"):
            continue
        text = path.read_text(encoding="utf-8")
        for marker in BANNED_MARKERS:
            if marker.search(text):
                findings.append(f"{rel}: {marker.pattern}")
        if SECRET_ASSIGNMENT_RE.search(text):
            findings.append(f"{rel}: secret-like assignment")
    if findings:
        errors.extend(f"anti-slop violation: {item}" for item in findings)
        record(checks, "anti-slop", "fail", "; ".join(findings))
    else:
        record(checks, "anti-slop", "pass", "no prohibited markers or secret-like assignments")


def check_closed_schemas(value: Any, location: str, findings: list[str]) -> None:
    if isinstance(value, dict):
        if value.get("type") == "object" and value.get("additionalProperties") is not False:
            findings.append(location)
        for key, child in value.items():
            check_closed_schemas(child, f"{location}.{key}", findings)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            check_closed_schemas(child, f"{location}[{index}]", findings)


def check_schema_closure(target: Path, manifest: Any, errors: list[str], checks: list[dict[str, str]]) -> None:
    findings: list[str] = []
    if not isinstance(manifest, dict) or manifest.get("additionalProperties") is not False:
        findings.append("manifest root")
    for path in sorted(target.rglob("*.json")):
        value = load_json(path, errors, checks)
        if value is not None:
            check_closed_schemas(value, path.relative_to(target).as_posix(), findings)
    if findings:
        errors.extend(f"open object schema: {item}" for item in findings)
        record(checks, "strict-schema", "fail", "; ".join(findings))
    else:
        record(checks, "strict-schema", "pass", "all declared object schemas are closed")


def validate(target: Path) -> dict[str, Any]:
    target = target.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    checks: list[dict[str, str]] = []
    metrics: dict[str, Any] = {"target": str(target)}

    if not target.is_dir():
        return {
            "status": "fail",
            "errors": [f"target directory does not exist: {target}"],
            "warnings": warnings,
            "checks": checks,
            "metrics": metrics,
        }

    manifest_path = target / "manifest.json"
    manifest = load_json(manifest_path, errors, checks) if manifest_path.exists() else None
    profile = "generator" if isinstance(manifest, dict) and manifest.get("name") == "manus-creator" else "generated"
    required = GENERATOR_REQUIRED if profile == "generator" else GENERATED_REQUIRED
    metrics["profile"] = profile
    missing = [item for item in required if not (target / item).is_file()]
    if profile == "generated" and not any((target / c).is_file() for c in GENERATED_CONTRACT_CANDIDATES):
        missing.append("assets/artifact_contract.json (or legacy templates/artifact-templates/artifact_contract.json)")
    if missing:
        errors.extend(f"missing required file: {item}" for item in missing)
        record(checks, "required-files", "fail", "; ".join(missing))
    else:
        record(checks, "required-files", "pass", f"{len(required) + (1 if profile == 'generated' else 0)} required files present")

    skill_path = target / "SKILL.md"
    if skill_path.is_file():
        skill_text = skill_path.read_text(encoding="utf-8")
        frontmatter = parse_frontmatter(skill_text)
        if frontmatter is None:
            errors.append("SKILL.md lacks valid YAML frontmatter")
            record(checks, "frontmatter", "fail", "missing opening and closing --- markers")
        else:
            name = frontmatter.get("name", "")
            description = frontmatter.get("description", "")
            if not NAME_RE.fullmatch(name) or len(name) > 64:
                errors.append("frontmatter name must be lowercase kebab-case and at most 64 characters")
            if not description or len(description) > 1024 or "<" in description or ">" in description:
                errors.append("frontmatter description is missing or invalid")
            elif len(description) // 4 > 60:
                errors.append(f"frontmatter description exceeds 60-token budget ({len(description) // 4} tok)")
            if errors and any("frontmatter" in item for item in errors):
                record(checks, "frontmatter", "fail", "; ".join(item for item in errors if "frontmatter" in item))
            else:
                record(checks, "frontmatter", "pass", "name and description are valid")
        body_start = skill_text.find("---", 4)
        body = skill_text[body_start + 3 :] if body_start >= 0 else skill_text
        token_count = len(re.findall(r"\S+", body))
        budget = 1500
        if isinstance(manifest, dict):
            budget = int(manifest.get("token_budget", {}).get("router_max_tokens", budget))
        metrics["router_tokens"] = token_count
        metrics["router_budget"] = budget
        if token_count >= budget:
            errors.append(f"router token budget exceeded: {token_count} >= {budget}")
            record(checks, "context-budget", "fail", f"{token_count} tokens against limit {budget}")
        else:
            record(checks, "context-budget", "pass", f"{token_count} tokens below limit {budget}")
    else:
        errors.append("missing required file: SKILL.md")

    check_markdown_links(target, errors, checks)
    scan_banned_content(target, errors, checks)
    if manifest is not None:
        check_schema_closure(target, manifest, errors, checks)

    return {
        "status": "pass" if not errors else "fail",
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
        "metrics": metrics,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=".", help="skill directory to validate")
    parser.add_argument("--pretty", action="store_true", help="indent JSON output")
    args = parser.parse_args()
    result = validate(Path(args.target))
    print(json.dumps(result, indent=2 if args.pretty else None, sort_keys=True))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
