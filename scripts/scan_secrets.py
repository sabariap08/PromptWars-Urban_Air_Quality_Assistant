#!/usr/bin/env python3
"""Scan tracked files for common provider secret patterns without printing matches."""

from __future__ import annotations

import re
import subprocess
import sys

RULES: list[tuple[str, re.Pattern[str]]] = [
    ("GROQ_KEY", re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b")),
    ("OPENAI_KEY", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    (
        "MONGODB_SRV_URI",
        re.compile(
            r"\bmongodb\+srv://[^\s:/@]+:[^\s:/@]+@"
            r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"
        ),
    ),
    ("GITHUB_TOKEN", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b")),
    ("HUGGINGFACE_TOKEN", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
]


def tracked_paths() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        check=True,
        stdout=subprocess.PIPE,
    )
    return [item.decode("utf-8", "surrogateescape") for item in result.stdout.split(b"\0") if item]


def main() -> int:
    findings: list[tuple[str, str]] = []
    scanned = 0

    for path in tracked_paths():
        try:
            with open(path, "rb") as handle:
                content = handle.read()
        except FileNotFoundError:
            result = subprocess.run(
                ["git", "show", f"HEAD:{path}"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            content = result.stdout if result.returncode == 0 else b""

        if not content or b"\0" in content:
            continue

        scanned += 1
        text = content.decode("utf-8", errors="replace")
        for rule_id, pattern in RULES:
            if pattern.search(text):
                findings.append((path, rule_id))

    if findings:
        print(f"FAIL: scanned {scanned} tracked text files; {len(findings)} finding(s)")
        for path, rule_id in findings:
            print(f"  - {path}: {rule_id}")
        return 1

    print(f"PASS: scanned {scanned} tracked text files; no secret patterns found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
