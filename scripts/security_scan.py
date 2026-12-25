#!/usr/bin/env python3
"""Local secret, private-path and release-hygiene scanner for OJP Model.

This is a deterministic engineering check, not an independent security audit.
It scans text files under the repository tree for common credential patterns,
absolute developer paths, quarantined dataset identifiers and unexpected binary
or weight artefacts. Standard-library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_PATTERNS = [
    ("macOS absolute path", re.compile(r"/Users/[A-Za-z0-9._-]+/")),
    ("Linux home absolute path", re.compile(r"/home/[A-Za-z0-9._-]+/")),
    ("GitHub personal access token", re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("GitHub fine-grained token", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("secret-style API key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private key", re.compile(r"BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY")),
    ("quarantined dataset ID", re.compile(r"OJP-V040-(?:AUTO|SEED|DRAFT|TOOL|SP|EXP)-")),
]
FORBIDDEN_SUFFIXES = {".safetensors", ".gguf", ".pem", ".key", ".p12", ".bin", ".pt", ".npz"}
EXCLUDED_DIRS = {".git", "__pycache__", ".venv", "weights", "training", "datasets", "dist", "build"}
TEXT_SUFFIXES = {
    ".md", ".txt", ".py", ".json", ".yaml", ".yml", ".jinja", ".sh", ".svg",
    ".cmd", ".ps1", ".cff", ".toml", ".cfg", ".ini",
}


def scan(root: Path) -> dict:
    findings = []
    files_scanned = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        if path.name in {".DS_Store"}:
            continue
        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            findings.append(
                {"path": rel.as_posix(), "kind": "forbidden binary/weight file", "match": path.suffix.lower()}
            )
            continue
        if path.stat().st_size > 2_000_000:
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.suffix != "":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        files_scanned += 1
        for line_number, line in enumerate(text.splitlines(), 1):
            for label, pattern in FORBIDDEN_PATTERNS:
                match = pattern.search(line)
                if match:
                    findings.append(
                        {
                            "path": rel.as_posix(),
                            "line": line_number,
                            "kind": label,
                            "match": match.group(0)[:80],
                        }
                    )
    return {"ok": not findings, "files_scanned": files_scanned, "findings": findings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = scan(Path(args.root).resolve())
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        if report["ok"]:
            print(f"Security scan passed: {report['files_scanned']} text files scanned, 0 findings")
        else:
            print("Security scan FAILED:", file=sys.stderr)
            for finding in report["findings"]:
                print(f"  - {finding}", file=sys.stderr)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
