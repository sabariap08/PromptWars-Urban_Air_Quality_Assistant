#!/usr/bin/env python3
"""Check that tracked repository content stays within the submission size budget."""

from __future__ import annotations

import os
import subprocess
import sys

MAX_TOTAL_BYTES = 5 * 1024 * 1024
MAX_TRACKED_FILE_BYTES = 500 * 1024
EXEMPT_FILES = {"frontend/package-lock.json"}


def tracked_paths() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        check=True,
        stdout=subprocess.PIPE,
    )
    return [item.decode("utf-8", "surrogateescape") for item in result.stdout.split(b"\0") if item]


def git_blob_size(path: str) -> int | None:
    for spec in (f":{path}", f"HEAD:{path}"):
        result = subprocess.run(
            ["git", "cat-file", "-s", spec],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        if result.returncode == 0:
            return int(result.stdout.strip())
    return None


def main() -> int:
    failures: list[str] = []
    total = 0
    paths = tracked_paths()

    for path in paths:
        if os.path.isfile(path):
            size = os.path.getsize(path)
        else:
            size = git_blob_size(path)
            if size is None:
                failures.append(f"{path}: tracked file has no working copy or git blob")
                continue

        total += size
        if path not in EXEMPT_FILES and size > MAX_TRACKED_FILE_BYTES:
            failures.append(
                f"{path}: {size} bytes exceeds the {MAX_TRACKED_FILE_BYTES} byte per-file limit"
            )

    if total > MAX_TOTAL_BYTES:
        failures.append(
            f"tracked total: {total} bytes exceeds the {MAX_TOTAL_BYTES} byte repository limit"
        )

    if failures:
        print(f"FAIL: {len(paths)} tracked files, {total} bytes; {len(failures)} issue(s)")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print(f"PASS: {len(paths)} tracked files, {total} bytes; within both size limits")
    return 0


if __name__ == "__main__":
    sys.exit(main())
