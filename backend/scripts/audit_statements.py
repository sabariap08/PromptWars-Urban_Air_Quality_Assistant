"""Audit backend function statement counts without third-party dependencies."""

from __future__ import annotations

import ast
import pathlib
import sys

MAX_STATEMENTS = 25


def count_statements(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    count = 0
    stack: list[ast.AST] = list(node.body)
    while stack:
        item = stack.pop()
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(item, ast.stmt):
            count += 1
        stack.extend(ast.iter_child_nodes(item))
    return count


def main() -> int:
    offenders: list[tuple[str, int, str, int]] = []
    for path in sorted(pathlib.Path("app").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            statements = count_statements(node)
            if statements > MAX_STATEMENTS:
                offenders.append((path.as_posix(), node.lineno, node.name, statements))

    if offenders:
        print(f"FAIL: functions over {MAX_STATEMENTS} statements: {offenders}")
        return 1

    print(f"PASS: all functions have at most {MAX_STATEMENTS} statements")
    return 0


if __name__ == "__main__":
    sys.exit(main())
