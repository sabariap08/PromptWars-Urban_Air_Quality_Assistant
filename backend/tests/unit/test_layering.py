"""Layering rule: pure domain modules must not import I/O or framework code."""

from __future__ import annotations

import ast
from pathlib import Path

DOMAIN = Path(__file__).resolve().parents[1] / "app" / "domain"
FORBIDDEN = {"clients", "repositories", "services", "fastapi", "motor", "pymongo", "httpx"}


def test_domain_has_no_forbidden_imports() -> None:
    offenders: list[str] = []
    for path in DOMAIN.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                roots = {(node.module or "").split(".")[0]}
            else:
                continue
            if roots & FORBIDDEN:
                offenders.append(f"{path.name}: {sorted(roots & FORBIDDEN)}")
    assert offenders == []


def test_domain_modules_stay_under_size_budget() -> None:
    oversized = [
        path.name
        for path in DOMAIN.glob("*.py")
        if len(path.read_text(encoding="utf-8").splitlines()) > 260
    ]
    assert oversized == []
