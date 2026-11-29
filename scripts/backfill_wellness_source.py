"""과거 daily_wellness 값의 출처 백필 (ADR-073) — 기본 dry-run, --apply 로만 쓴다(적용 전 DB 백업).

규칙: daily_wellness 에 값이 있고, 원본 응답(source_payloads)에서 그 날짜·항목 값을 가진 서비스가
정확히 하나일 때만 그 서비스를 기록한다. 둘 이상이면 비워 둔다(값 비교로 추정하지 않는다).
이미 기록된 출처는 덮지 않는다.

사용: python3 scripts/backfill_wellness_source.py --db <경로> [--apply]
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.db_schema_v52 import ensure_v52  # noqa: E402
from src.sync.extractors import get_extractor  # noqa: E402
from src.sync.garmin_daily_extensions import weigh_in_kg  # noqa: E402
from src.sync.intervals_wellness_sync import WELLNESS_FIELDS  # noqa: E402
from src.utils import wellness_source  # noqa: E402
from src.db_setup import get_db_path  # noqa: E402

_INTERVALS_TYPES = ("wellness", "wellness_day")


def _columns(source: str, payloads: dict[str, object]) -> set[str]:
    """한 서비스의 하루치 원본 응답에 값이 있는 daily_wellness 컬럼."""
    cols: set[str] = set()
    if source == "intervals":
        for etype in _INTERVALS_TYPES:
            raw = payloads.get(etype) or {}
            cols |= {c for c, key in WELLNESS_FIELDS.items() if raw.get(key) is not None}
            if raw:
                core = get_extractor(source).extract_wellness_core("", wellness=raw)
                cols |= {k for k, v in core.items() if v is not None}
    elif source == "garmin":
        core = get_extractor(source).extract_wellness_core("", **payloads)
        cols |= {k for k, v in core.items() if v is not None}
        summary = payloads.get("user_summary_day") or {}
        if summary.get("totalSteps") or summary.get("steps"):
            cols.add("steps")
        if (weigh := payloads.get("weigh_ins_day")) and weigh_in_kg(weigh):
            cols.add("weight_kg")
    cols.discard("date")
    return cols


def run_backfill(conn: sqlite3.Connection, *, apply: bool) -> dict:
    """{"recorded": {provider: n}, "ambiguous": n, "unknown": n, "errors": n}."""
    by_day: dict[str, dict[str, dict]] = defaultdict(lambda: defaultdict(dict))
    errors = 0
    rows = conn.execute(
        "SELECT source, entity_type, COALESCE(entity_date, entity_id), payload FROM source_payloads "
        "WHERE source IN ('garmin', 'intervals') AND (entity_type LIKE 'wellness%' "
        "OR entity_type IN ('user_summary_day', 'weigh_ins_day')) ORDER BY fetched_at")
    for source, etype, day, payload in rows:
        try:
            by_day[str(day)[:10]][source][etype] = json.loads(payload)
        except (TypeError, ValueError):
            errors += 1

    if apply:
        ensure_v52(conn)
    cur = conn.execute("SELECT * FROM daily_wellness")
    names = [d[0] for d in cur.description]
    recorded: Counter = Counter()
    ambiguous = unknown = 0
    for values in cur.fetchall():
        row = dict(zip(names, values))
        day = row["date"]
        having: dict[str, list[str]] = defaultdict(list)
        for source, payloads in by_day.get(day, {}).items():
            try:
                for col in _columns(source, payloads):
                    having[col].append(source)
            except (AttributeError, KeyError, TypeError, ValueError):
                errors += 1
                # 한 서비스를 해석하지 못하면 '하나뿐'을 확인할 수 없다 — 그 날짜는 통째로 건너뛴다
                having = None
                break
        if having is None:
            continue
        known = wellness_source.providers_for(conn, day)
        for col, value in row.items():
            if col in ("id", "date", "created_at", "updated_at") or value is None or col in known:
                continue
            sources = having.get(col, [])
            if len(sources) == 1:
                recorded[sources[0]] += 1
                if apply:
                    wellness_source.record(conn, day, [col], sources[0])
            elif sources:
                ambiguous += 1
            else:
                unknown += 1
    if apply:
        conn.commit()
    return {"recorded": dict(recorded), "ambiguous": ambiguous, "unknown": unknown, "errors": errors}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="웰니스 값 출처 백필(기본 dry-run)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--db", help="DB 경로 직접 지정")
    g.add_argument("--user", help="사용자 ID")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    path = Path(a.db) if a.db else get_db_path(a.user, create=False)
    if not path.is_file():
        print(f"DB 없음: {path}", file=sys.stderr)
        return 1
    uri = path.resolve().as_uri() + ("" if a.apply else "?mode=ro")
    conn = sqlite3.connect(uri, uri=True, timeout=60)
    try:
        if a.apply:
            bak = path.with_name(f"{path.name}.bak-wellness-source-{datetime.now():%Y%m%d%H%M%S}")
            with sqlite3.connect(bak) as b:
                conn.backup(b)
            print("backup:", bak)
        print("applied" if a.apply else "dry-run", path, run_backfill(conn, apply=a.apply))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
