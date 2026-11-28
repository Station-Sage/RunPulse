"""check_docs 공용 상태·헬퍼 — 검사 등록 데코레이터, error/warn/ok 카운터, DDL·docstring 파서."""
import ast
import re
import sys
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SCAN_DIRS = [
    "src/services", "src/metrics", "src/sync", "src/sync/extractors",
    "src/ai", "src/web", "src/training", "src/utils", "src/validation", "src/mcp_remote", "src/api",
]
MAX_LINES = 300
errors = 0
warnings = 0

_checks: list[tuple[str, list[str], Callable]] = []


def check(title: str, tags: list[str]):
    def decorator(fn: Callable):
        _checks.append((title, tags, fn))
        return fn
    return decorator


def section(title: str) -> None:
    print(f"\n{'='*60}\n  {title}\n{'='*60}")


def error(msg: str) -> None:
    global errors
    print(f"  [ERROR] {msg}")
    errors += 1


def warn(msg: str) -> None:
    global warnings
    print(f"  [WARN] {msg}")
    warnings += 1


def ok(msg: str) -> None:
    print(f"  [OK] {msg}")


def _parse_columns_from_ddl(ddl_text: str, table_name: str) -> list[str]:
    pattern = rf"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?{table_name}\s*\((.*?)\);"
    m = re.search(pattern, ddl_text, re.DOTALL | re.IGNORECASE)
    if not m:
        return []
    body = m.group(1)
    cols = []
    for line in body.split("\n"):
        line = line.strip().rstrip(",")
        if not line:
            continue
        if re.match(r"^(UNIQUE|FOREIGN|CHECK|CONSTRAINT)\b", line, re.IGNORECASE):
            continue
        col_match = re.match(r"^(\w+)\s+", line)
        if col_match:
            cols.append(col_match.group(1))
    return cols


def _get_docstring(filepath: Path) -> str:
    try:
        tree = ast.parse(filepath.read_text(encoding="utf-8"))
        ds = ast.get_docstring(tree)
        return ds.strip() if ds else ""
    except (SyntaxError, UnicodeDecodeError):
        return ""

