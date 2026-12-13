#!/usr/bin/env python3
"""Repository secret & tracked-.env scanner for local and CI security checks."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SKIP_SUFFIXES = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".ico",
        ".svg",
        ".woff",
        ".woff2",
        ".pkl",
        ".db",
        ".sqlite",
        ".lock",
    }
)
SKIP_FILES = frozenset({"scripts/secret-scan.py", "package-lock.json", "backend/uv.lock"})

ENV_FILE_RE = re.compile(r"(?:^|/)\.env(?:\..+)?$")

HIGH_CONFIDENCE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{36,}\b")),
    ("github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("live_api_sk", re.compile(r"\bsk_(?:live|test)_[0-9a-zA-Z]{24,}\b")),
]

SENSITIVE_ASSIGN_RE = re.compile(
    r"""(?i)\b(?:FRED_API_KEY|TRADINGECONOMICS_KEY|AISSTREAM_API_KEY|OPENAI_API_KEY|SECRET_KEY|JWT_SECRET)\s*=\s*['"]?([A-Za-z0-9_./+=-]{12,})['"]?"""
)
PLACEHOLDER_HINTS = ("your_", "changeme", "placeholder", "example", "dummy", "sample", "xxxx")


def list_tracked_files() -> list[str]:
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return [p for p in out.decode("utf-8", errors="replace").split("\0") if p]


def scan() -> int:
    findings: list[str] = []
    tracked = list_tracked_files()

    for rel in tracked:
        norm = rel.replace("\\", "/")
        if ENV_FILE_RE.search(norm) and not norm.endswith(".env.example"):
            findings.append(f"{norm}: tracked dotenv file must not be committed")
            continue

        if norm in SKIP_FILES:
            continue

        path = ROOT / rel
        if not path.is_file() or path.suffix.lower() in SKIP_SUFFIXES:
            continue

        raw = path.read_bytes()
        if b"\x00" in raw:
            continue

        text = raw.decode("utf-8", errors="replace")
        for idx, line in enumerate(text.splitlines(), start=1):
            for name, pattern in HIGH_CONFIDENCE_PATTERNS:
                if pattern.search(line):
                    findings.append(f"{norm}:{idx}: potential {name} detected")

            if not norm.endswith(".env.example") and "/tests/" not in f"/{norm}":
                m = SENSITIVE_ASSIGN_RE.search(line)
                if m:
                    val = m.group(1).lower()
                    if not any(h in val for h in PLACEHOLDER_HINTS):
                        findings.append(f"{norm}:{idx}: potential hardcoded API credential")

    if findings:
        print(f"Secret scan found {len(findings)} issue(s):")
        for item in findings:
            print(f"  - {item}")
        return 1

    print(f"Secret scan passed ({len(tracked)} tracked files checked, 0 issues).")
    return 0


if __name__ == "__main__":
    sys.exit(scan())
