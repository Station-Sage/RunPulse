"""가드 — daily_wellness 를 직접 쓰는 곳은 출처를 함께 기록해야 한다(ADR-073)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_WRITE = re.compile(r"(INSERT\s+(OR\s+\w+\s+)?INTO|UPDATE|REPLACE\s+INTO)\s+daily_wellness\b(?!_)", re.I)
# 파일 → 출처를 함께 처리하는 것이 확인된 직접 SQL 개수
ALLOWED = {
    "src/utils/db_helpers.py": 2,            # upsert_daily_wellness → record
    "src/utils/wellness_source.py": 1,       # fill_if_null → record
    "src/sync/intervals_wellness_sync.py": 1,  # INSERT 직후 record
}


def test_direct_writes_are_known():
    found = {}
    for base in ("src", "scripts"):
        for p in (ROOT / base).rglob("*.py"):
            if n := len(_WRITE.findall(p.read_text(encoding="utf-8"))):
                found[p.relative_to(ROOT).as_posix()] = n
    assert found == ALLOWED
    for name in ALLOWED:
        assert "record(" in (ROOT / name).read_text(encoding="utf-8")
