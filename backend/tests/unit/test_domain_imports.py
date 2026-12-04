import ast
from pathlib import Path

DOMAIN_DIR = Path(__file__).resolve().parents[2] / "app" / "domain"
FORBIDDEN = {"aiowebostv", "fastapi", "pydantic"}


def imported_roots(source: str) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def test_domain_does_not_import_frameworks() -> None:
    for path in DOMAIN_DIR.glob("*.py"):
        assert not imported_roots(path.read_text(encoding="utf-8")) & FORBIDDEN, path.name
