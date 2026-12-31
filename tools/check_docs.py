"""Generate/check the repository's structural documentation with Python's standard library.

Run from any directory: python3 tools/check_docs.py [--write]
The snapshot is intentionally structural; it cannot verify behavior, access control or product intent.
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/CODE-INVENTORY.md"


def source(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def parsed(path: str) -> ast.Module:
    return ast.parse(source(path), filename=path)


def route_rows(paths: list[str], prefixes: dict[str, str]) -> list[list[str]]:
    rows = []
    for path in paths:
        for node in ast.walk(parsed(path)):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in node.decorator_list:
                if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute):
                    continue
                obj = decorator.func.value
                method = decorator.func.attr
                if (
                    not isinstance(obj, ast.Name)
                    or obj.id not in prefixes
                    or method not in {"get", "post", "patch", "put", "delete", "websocket"}
                    or not decorator.args
                ):
                    continue
                route = decorator.args[0]
                if not isinstance(route, ast.Constant) or not isinstance(route.value, str):
                    continue
                guard = next((ast.unparse(k.value) for k in decorator.keywords if k.arg == "dependencies"), "")
                rows.append([method.upper(), prefixes[obj.id] + route.value, node.name, path, guard or "—"])
    return sorted(rows, key=lambda row: (row[1], row[0], row[2]))


def class_fields(path: str, names: set[str] | None = None, *, table_names: bool = False) -> list[list[str]]:
    rows = []
    for node in parsed(path).body:
        if not isinstance(node, ast.ClassDef) or (names is not None and node.name not in names):
            continue
        fields = []
        table = None
        for item in node.body:
            if isinstance(item, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "__tablename__" for target in item.targets
            ):
                if isinstance(item.value, ast.Constant):
                    table = str(item.value.value)
            if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                if table_names and not (
                    isinstance(item.value, ast.Call)
                    and isinstance(item.value.func, ast.Name)
                    and item.value.func.id == "mapped_column"
                ):
                    continue
                fields.append(item.target.id)
        if table_names and table:
            rows.append([table, node.name, ", ".join(fields)])
        elif not table_names and fields:
            rows.append([node.name, ", ".join(fields)])
    return rows


def table(header: list[str], rows: list[list[str]]) -> list[str]:
    def line(items: list[str]) -> str:
        return "| " + " | ".join(item.replace("|", "\\|") for item in items) + " |"

    return [line(header), line(["---"] * len(header)), *(line(row) for row in rows), ""]


def listing(pattern: str) -> list[str]:
    return [f"- `{path.relative_to(ROOT).as_posix()}`" for path in sorted(ROOT.glob(pattern)) if path.is_file()]


def index_errors() -> list[str]:
    index = ROOT / "docs/DOCUMENTATION.md"
    if not index.is_file():
        return ["Missing docs/DOCUMENTATION.md"]
    rows = re.findall(r"^\|\s*(\d+)\s*\|([^\n]*)$", index.read_text(encoding="utf-8"), re.M)
    if [int(num) for num, _ in rows] != list(range(1, 16)):
        return ["Documentation index must contain exactly 15 numbered areas in order"]
    errors = []
    for num, row in rows:
        # Columns: area | canonical entry point | supporting references.
        fields = row.split("|")
        if len(fields) < 2:
            errors.append(f"Area {num} has no canonical document")
            continue
        matches = re.findall(r"\[[^\]]+\]\(([^()]+)\)", fields[1])
        if not matches:
            errors.append(f"Area {num} has no canonical document link")
        for link in matches:
            target = (index.parent / link.split("#", 1)[0]).resolve()
            if not target.is_relative_to(ROOT) or not target.is_file():
                errors.append(f"Area {num} has invalid link: {link}")
    return errors


def generate() -> str:
    lines = [
        "# Delta Desk code inventory",
        "",
        "Generated from tracked source by `python3 tools/check_docs.py --write`. Do not edit by hand.",
        "This describes static declarations, not a running service, tested provider, or live execution.",
        "See [API](API.md), [database](DATABASE.md), [architecture](ARCHITECTURE.md) and [maintenance](DOCS-MAINTENANCE.md).",
        "",
        "## HTTP and WebSocket decorators",
        "",
        "Decorated dependencies show explicit OWNER bindings only, not every authorization or safety check.",
        "",
    ]
    lines += table(
        ["Method", "Path", "Handler", "Source", "Decorator dependencies"],
        route_rows(["deltadesk/server/app.py"], {"app": ""}),
    )
    lines += ["## Page route table", ""]
    for node in parsed("deltadesk/server/app.py").body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "PAGE_ROUTES" for target in node.targets
        ):
            lines += table(["Path", "File"], [[key, f"web/pages/{value}"] for key, value in ast.literal_eval(node.value).items()])
    lines += ["## Typed contracts (annotated fields)", ""]
    lines += table(["Class", "Fields"], class_fields("deltadesk/schemas.py"))
    lines += ["## Settings / risk limits (names only)", ""]
    for name, fields in class_fields("deltadesk/config.py", {"Settings", "Limits"}):
        lines += [f"### {name}", ""]
        lines += [f"- `{'DD_' if name == 'Settings' else ''}{field.upper() if name == 'Settings' else field}`"
                  for field in fields.split(", ")]
        lines += [""]
    lines += ["## Test modules (presence, not results)", "", *listing("tests/test_*.py"), *listing("tests/*.test.mjs"), ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the structural inventory")
    args = parser.parse_args()
    errors = index_errors()
    generated = generate()
    if args.write and not errors:
        OUT.write_text(generated, encoding="utf-8")
        print(f"Updated {OUT.relative_to(ROOT)}")
    elif not OUT.is_file() or OUT.read_text(encoding="utf-8") != generated:
        errors.append("Structural inventory stale: run python3 tools/check_docs.py --write and review the impacted docs")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Documentation index: 15/15; structural inventory matches source")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
