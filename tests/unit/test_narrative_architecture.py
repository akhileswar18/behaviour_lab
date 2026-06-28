from __future__ import annotations

import ast
from pathlib import Path

NARRATIVE_ROOT = Path("app/narrative")
BANNED_IMPORT_ROOTS = {
    "httpx",
    "openai",
    "random",
    "requests",
    "socket",
    "urllib",
}
BANNED_MUTATION_METHODS = {"add", "add_all", "commit", "delete", "flush", "merge"}
BANNED_CLOCK_CALLS = {
    "date.today",
    "datetime.now",
    "datetime.today",
    "datetime.utcnow",
    "time.monotonic",
    "time.perf_counter",
    "time.time",
}


def _qualified_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _qualified_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return ""


def test_narrative_package_has_no_generation_or_mutation_dependencies() -> None:
    violations: list[str] = []
    for path in sorted(NARRATIVE_ROOT.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".", 1)[0] in BANNED_IMPORT_ROOTS:
                        violations.append(f"{path}:{node.lineno} imports {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                if node.module.split(".", 1)[0] in BANNED_IMPORT_ROOTS:
                    violations.append(f"{path}:{node.lineno} imports {node.module}")
            elif isinstance(node, ast.Call):
                name = _qualified_name(node.func)
                if name in BANNED_CLOCK_CALLS:
                    violations.append(f"{path}:{node.lineno} calls {name}")
                if isinstance(node.func, ast.Attribute) and node.func.attr in BANNED_MUTATION_METHODS:
                    violations.append(f"{path}:{node.lineno} calls mutation method {name}")

    assert violations == []
