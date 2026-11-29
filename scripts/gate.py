#!/usr/bin/env python3
"""Run the full repository gate from the project root."""

from __future__ import annotations

import pathlib
import subprocess
import sys
from typing import TypeAlias

Step: TypeAlias = tuple[str, pathlib.Path, list[str]]
ROOT = pathlib.Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
PYTHON = sys.executable
NPM = "npm.cmd" if sys.platform == "win32" else "npm"


def steps() -> list[Step]:
    return [
        ("Repo size", ROOT, [PYTHON, "scripts/check_repo_size.py"]),
        ("Backend ruff check", BACKEND, [PYTHON, "-m", "ruff", "check", "."]),
        (
            "Backend ruff format",
            BACKEND,
            [PYTHON, "-m", "ruff", "format", "--check", "."],
        ),
        ("Backend bandit", BACKEND, [PYTHON, "-m", "bandit", "-q", "-r", "app"]),
        ("Backend mypy", BACKEND, [PYTHON, "-m", "mypy", "app"]),
        (
            "Backend architecture",
            BACKEND,
            [PYTHON, "-m", "pytest", "-q", "tests/architecture"],
        ),
        (
            "Backend vulture",
            BACKEND,
            [PYTHON, "-m", "vulture", "app", "tests", "scripts/vulture_whitelist.py"],
        ),
        ("Backend quality audit", BACKEND, [PYTHON, "-m", "scripts.audit_quality"]),
        (
            "Backend statement audit",
            BACKEND,
            [PYTHON, "-m", "scripts.audit_statements"],
        ),
        (
            "Backend radon complexity",
            BACKEND,
            [PYTHON, "-m", "radon", "cc", "-n", "C", "app"],
        ),
        (
            "Backend duplicate code",
            BACKEND,
            [PYTHON, "-m", "pylint", "--disable=all", "--enable=duplicate-code", "app"],
        ),
        (
            "Backend coverage",
            BACKEND,
            [
                PYTHON,
                "-m",
                "pytest",
                "-q",
                "--cov=app",
                "--cov-report=term",
                "--cov-fail-under=96",
                "--cov-precision=2",
            ],
        ),
        ("Backend smoke flow", BACKEND, [PYTHON, "-m", "scripts.smoke_flow"]),
        (
            "Backend dependency audit",
            BACKEND,
            [
                PYTHON,
                "-m",
                "pip_audit",
                "-r",
                "requirements.lock.txt",
                "--disable-pip",
                "--no-deps",
                "--progress-spinner",
                "off",
                "--timeout",
                "60",
            ],
        ),
        ("Frontend size audit", ROOT, [PYTHON, "scripts/check_frontend_size.py"]),
        ("Frontend format", FRONTEND, [NPM, "run", "format:check"]),
        ("Frontend lint", FRONTEND, [NPM, "run", "lint"]),
        ("Frontend typecheck", FRONTEND, [NPM, "run", "typecheck"]),
        ("Frontend coverage", FRONTEND, [NPM, "run", "test:coverage"]),
        (
            "Frontend dependency audit",
            FRONTEND,
            [NPM, "audit", "--audit-level=high"],
        ),
        ("Frontend build", FRONTEND, [NPM, "run", "build"]),
        ("Secret scan", ROOT, [PYTHON, "scripts/scan_secrets.py"]),
    ]


def main() -> int:
    all_steps = steps()
    for index, (label, cwd, command) in enumerate(all_steps, start=1):
        print(f"[{index}/{len(all_steps)}] {label}")
        try:
            subprocess.run(command, cwd=cwd, check=True)
        except subprocess.CalledProcessError as error:
            print(f"FAIL: {label} exited with {error.returncode}")
            return error.returncode or 1
    print("PASS: full repository gate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
