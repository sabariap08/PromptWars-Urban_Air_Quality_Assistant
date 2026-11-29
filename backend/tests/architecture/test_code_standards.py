"""AST-enforced code standards for backend application code."""

from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "app"
ANY_BOUNDARY = "app/clients/open_meteo.py"
FORBIDDEN_DOMAIN_PREFIXES = (
    "app.api",
    "app.clients",
    "app.repositories",
    "app.services",
    "fastapi",
)


def _python_files() -> Iterator[Path]:
    """Yield every Python module under the backend app package."""
    yield from sorted(APP.rglob("*.py"))


def _parse(path: Path) -> ast.Module:
    """Parse a module from disk into an AST."""
    return ast.parse(path.read_text(encoding="utf-8"))


def _functions(tree: ast.Module) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef]:
    """Yield function and async function nodes from a module AST."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node


def _statement_count(function: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Count statements in a function without descending into nested definitions."""
    count = 0
    stack = list(function.body)
    while stack:
        item = stack.pop()
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(item, ast.stmt):
            count += 1
        stack.extend(ast.iter_child_nodes(item))
    return count


def _parameter_count(function: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Count all declared parameters, including variadic parameters."""
    args = function.args
    return (
        len(args.posonlyargs)
        + len(args.args)
        + len(args.kwonlyargs)
        + int(args.vararg is not None)
        + int(args.kwarg is not None)
    )


def _relative(path: Path) -> str:
    """Return a stable POSIX path relative to the backend root."""
    return path.relative_to(APP.parent).as_posix()


def test_modules_are_under_200_lines() -> None:
    """Every backend module must stay below 200 physical lines."""
    offenders = [
        (_relative(path), len(path.read_text(encoding="utf-8").splitlines()))
        for path in _python_files()
        if len(path.read_text(encoding="utf-8").splitlines()) > 200
    ]
    assert offenders == []


def test_functions_are_small() -> None:
    """Functions must be at most 30 lines and 25 statements."""
    offenders = []
    for path in _python_files():
        tree = _parse(path)
        for function in _functions(tree):
            length = (function.end_lineno or function.lineno) - function.lineno + 1
            statements = _statement_count(function)
            if length > 30 or statements > 25:
                offenders.append((_relative(path), function.name, length, statements))
    assert offenders == []


def test_plan_flow_uses_four_modules() -> None:
    """Plan generation must use four cohesive service modules."""
    modules = sorted(path.name for path in (APP / "services").glob("*plan*.py"))
    assert modules == ["plan.py", "plan_assembly.py", "plan_bundle.py", "plan_context.py"]


def test_functions_take_at_most_five_parameters() -> None:
    """Every backend function must take at most five declared parameters."""
    offenders = [
        (_relative(path), function.name, _parameter_count(function))
        for path in _python_files()
        for function in _functions(_parse(path))
        if _parameter_count(function) > 5
    ]
    assert offenders == []


def test_public_definitions_are_documented() -> None:
    """Every public module, class and callable must have a docstring."""
    offenders = []
    for path in _python_files():
        tree = _parse(path)
        if ast.get_docstring(tree) is None:
            offenders.append((_relative(path), 1, "module"))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if node.name.startswith("_"):
                continue
            if ast.get_docstring(node) is None:
                offenders.append((_relative(path), node.lineno, node.name))
    assert offenders == []


def test_any_is_limited_to_raw_json_boundary() -> None:
    """Explicit Any is allowed only in the raw provider JSON boundary."""
    offenders = []
    total = 0
    for path in _python_files():
        for node in ast.walk(_parse(path)):
            if isinstance(node, ast.Name) and node.id == "Any":
                total += 1
                if _relative(path) != ANY_BOUNDARY:
                    offenders.append((_relative(path), node.lineno))
    assert total <= 5
    assert offenders == []


def test_domain_does_not_depend_on_outer_layers() -> None:
    """Domain modules must not import services, clients, repositories, API or FastAPI."""
    offenders = []
    for path in sorted((APP / "domain").rglob("*.py")):
        for node in ast.walk(_parse(path)):
            module = ""
            if isinstance(node, ast.Import):
                module = ", ".join(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                module = node.module
            if module.startswith(FORBIDDEN_DOMAIN_PREFIXES):
                offenders.append((_relative(path), node.lineno, module))
    assert offenders == []
