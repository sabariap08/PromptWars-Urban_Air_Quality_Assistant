"""Audit backend structural quality limits without third-party dependencies."""

from __future__ import annotations

import ast
import pathlib
import sys

MAX_MODULE_LINES = 200
MAX_FUNCTION_LINES = 30
MAX_ANY_USES = 5

ModuleIssue = tuple[str, int]
FunctionIssue = tuple[str, int, str, int]
NameIssue = tuple[str, int]


def collect(
    path: pathlib.Path,
) -> tuple[list[ModuleIssue], list[FunctionIssue], list[NameIssue], list[FunctionIssue]]:
    source = path.read_text(encoding="utf-8")
    modules: list[ModuleIssue] = []
    functions: list[FunctionIssue] = []
    any_uses: list[NameIssue] = []
    missing_docs: list[FunctionIssue] = []

    if len(source.splitlines()) > MAX_MODULE_LINES:
        modules.append((path.as_posix(), len(source.splitlines())))

    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Name) and node.id == "Any":
            any_uses.append((path.as_posix(), node.lineno))
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and not node.name.startswith("_")
            and not ast.get_docstring(node)
        ):
            missing_docs.append((path.as_posix(), node.lineno, node.name, 0))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > MAX_FUNCTION_LINES:
                functions.append((path.as_posix(), node.lineno, node.name, length))

    return modules, functions, any_uses, missing_docs


def main() -> int:
    modules: list[ModuleIssue] = []
    functions: list[FunctionIssue] = []
    any_uses: list[NameIssue] = []
    missing_docs: list[FunctionIssue] = []

    for path in sorted(pathlib.Path("app").rglob("*.py")):
        path_modules, path_functions, path_any, path_docs = collect(path)
        modules.extend(path_modules)
        functions.extend(path_functions)
        any_uses.extend(path_any)
        missing_docs.extend(path_docs)

    failures: list[str] = []
    if modules:
        failures.append(f"modules over {MAX_MODULE_LINES} lines: {modules}")
    if functions:
        failures.append(f"functions over {MAX_FUNCTION_LINES} lines: {functions}")
    if len(any_uses) > MAX_ANY_USES:
        failures.append(f"Any uses {len(any_uses)} exceeds {MAX_ANY_USES}: {any_uses}")
    if missing_docs:
        failures.append(f"missing public docstrings: {missing_docs}")

    if failures:
        print("FAIL: backend quality audit")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print(
        "PASS: backend quality audit",
        f"modules<={MAX_MODULE_LINES}, functions<={MAX_FUNCTION_LINES},",
        f"Any<={MAX_ANY_USES}, public docstrings complete",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
