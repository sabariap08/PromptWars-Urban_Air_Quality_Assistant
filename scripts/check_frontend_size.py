#!/usr/bin/env python3
"""Check frontend source size limits for components and modules."""

from __future__ import annotations

import pathlib
import sys

MAX_COMPONENT_LINES = 120
MAX_MODULE_LINES = 150
EXEMPT_FILES = {"src/types/api.generated.ts"}


def main() -> int:
    root = pathlib.Path("frontend")
    components: list[tuple[str, int]] = []
    modules: list[tuple[str, int]] = []

    for path in sorted((root / "src").rglob("*")):
        if path.suffix not in {".ts", ".tsx"}:
            continue
        relative = path.relative_to(root).as_posix()
        if ".test." in path.name or relative.startswith("src/test/"):
            continue
        if relative in EXEMPT_FILES:
            continue
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if path.suffix == ".tsx" and lines > MAX_COMPONENT_LINES:
            components.append((relative, lines))
        if lines > MAX_MODULE_LINES:
            modules.append((relative, lines))

    failures: list[str] = []
    if components:
        failures.append(
            f"components over {MAX_COMPONENT_LINES} lines: {components}"
        )
    if modules:
        failures.append(f"modules over {MAX_MODULE_LINES} lines: {modules}")

    if failures:
        print("FAIL: frontend size audit")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print(
        "PASS: frontend size audit",
        f"components<={MAX_COMPONENT_LINES}, modules<={MAX_MODULE_LINES}",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
