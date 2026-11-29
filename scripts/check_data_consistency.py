#!/usr/bin/env python3
"""RunPulse 데이터 정합성 검증 v1.5

SSOT (metric_registry.py) ↔ DDL (db_setup.py) ↔ 실제 DB ↔ 설계문서 ↔ Extractor 교차 검증.

검증 항목:
  1. SSOT activity_summary ↔ DDL
  2. SSOT wellness ↔ DDL
  3. daily_fitness 삭제 여부
  4. 카테고리 정합성 (SSOT 내)
  5. MetricDef 필드 유효성
  6. MetricDef 중복 이름
  7. alias 충돌
  8. scope 일관성
  9. 실제 DB 검증 (선택)
 10. Extractor _metric() category 값 검증 (16-domain 기준)
 11. Extractor _metric() 미등록 메트릭 이름 검출
 12. Extractor _metric() 폐기 예정 메트릭 이름 검출
 13. Garmin wellness entity_type 이름 일관성 (wellness_* 설계 spec)
 14. Calculator category 속성 16-domain 준수 (rp_* 등 구버전 방지)
 15. Calculator produces ↔ METRIC_REGISTRY 등록 일치
 16. DataValidator _check_* 메서드 수 (설계: 12개) 및 CheckResult 필드 정합성
 17. 등급 경계 단일 정의 — 프론트에 등급 판정 함수가 없어야 함(src/metrics/bands.py)

사용법:
    python scripts/check_data_consistency.py [--db PATH]

종료 코드:
    0 = 모든 검증 통과
    1 = 경고만 (🟠🟡)
    2 = 오류 있음 (🔴)
"""
import argparse
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.utils.metric_registry import (
    METRIC_REGISTRY, METRIC_CATEGORIES, get_by_storage, MetricDef
)
from scripts.consistency_parsers import (  # noqa: F401 — 기존 import 경로 호환 재노출
    parse_ddl_tables, parse_db_schema, parse_arch_categories, _check_adj_accepted, _check_group_once,
)
from scripts.consistency_code_checks import (
    check_extractors, check_wellness_types, check_calculators, check_validator,
)



# ─────────────────────────────────────────────
# 4. 검증 로직
# ─────────────────────────────────────────────

def check_all(db_path: str | None = None) -> list[tuple[str, str]]:
    """전체 검증. 반환: [(severity, message), ...]"""
    results = []
    ddl = parse_ddl_tables()

    # ── Check 1: SSOT activity_summary ↔ DDL ──
    registry_as = {md.name for md in get_by_storage("activity_summary")}
    ddl_as = set(ddl.get("activity_summaries", []))
    mgmt = {"id", "source", "source_id", "matched_group_id", "created_at", "updated_at"}
    ddl_data = ddl_as - mgmt

    only_ssot = registry_as - ddl_data
    only_ddl = ddl_data - registry_as
    if only_ssot:
        results.append(("🔴", f"activity_summaries: SSOT에만 — {', '.join(sorted(only_ssot))}"))
    if only_ddl:
        results.append(("🔴", f"activity_summaries: DDL에만 (→ metric_store로 이전 필요) — {', '.join(sorted(only_ddl))}"))

    # ── Check 2: SSOT wellness ↔ DDL ──
    registry_wl = {md.name for md in get_by_storage("wellness")}
    ddl_wl = set(ddl.get("daily_wellness", [])) - {"id", "date", "created_at", "updated_at"}
    only_ssot_wl = registry_wl - ddl_wl
    only_ddl_wl = ddl_wl - registry_wl
    if only_ssot_wl:
        results.append(("🔴", f"daily_wellness: SSOT에만 — {', '.join(sorted(only_ssot_wl))}"))
    if only_ddl_wl:
        results.append(("🔴", f"daily_wellness: DDL에만 — {', '.join(sorted(only_ddl_wl))}"))

    # ── Check 3: daily_fitness 삭제 확인 ──
    if "daily_fitness" in ddl:
        results.append(("🔴", "daily_fitness: DDL에 존재 — 삭제 대상 (metric_store로 대체됨)"))

    # ── Check 4: 카테고리 정합성 ──
    cats_used = set(md.category for md in METRIC_REGISTRY.values())
    cats_defined = set(METRIC_CATEGORIES.keys()) - {"_unmapped"}
    if cats_used - cats_defined:
        results.append(("🔴", f"카테고리 미정의: {', '.join(sorted(cats_used - cats_defined))}"))
    unused = cats_defined - cats_used
    if unused:
        results.append(("🟡", f"카테고리 미사용: {', '.join(sorted(unused))}"))

    # ── Check 5: MetricDef 필드 검증 ──
    valid_storages = {"activity_summary", "wellness", "metric"}
    valid_scopes = {"activity", "daily", "weekly", "athlete"}
    for name, md in METRIC_REGISTRY.items():
        if md.storage not in valid_storages:
            results.append(("🔴", f"MetricDef '{name}': 잘못된 storage='{md.storage}'"))
        if md.scope not in valid_scopes:
            results.append(("🔴", f"MetricDef '{name}': 잘못된 scope='{md.scope}'"))
        if md.category not in METRIC_CATEGORIES:
            results.append(("🔴", f"MetricDef '{name}': 미정의 category='{md.category}'"))

    # ── Check 6: 중복 이름 ──
    from collections import Counter
    names = [md.name for md in METRIC_REGISTRY.values()]
    dupes = {k: v for k, v in Counter(names).items() if v > 1}
    for name, count in dupes.items():
        results.append(("🔴", f"MetricDef 중복: '{name}' × {count}"))

    # ── Check 7: alias 충돌 ──
    alias_map = {}
    for md in METRIC_REGISTRY.values():
        for src, raw in md.aliases.items():
            key = f"{src}::{raw}"
            if key in alias_map and alias_map[key] != md.name:
                results.append(("🔴", f"alias 충돌: {key} → '{alias_map[key]}' vs '{md.name}'"))
            alias_map[key] = md.name

    # ── Check 8: scope 일관성 ──
    for md in METRIC_REGISTRY.values():
        if md.storage == "wellness" and md.scope != "daily":
            results.append(("🟠", f"wellness '{md.name}': scope이 '{md.scope}'이나 'daily'여야 함"))
        if md.storage == "activity_summary" and md.scope != "activity":
            results.append(("🟠", f"activity_summary '{md.name}': scope이 '{md.scope}'이나 'activity'여야 함"))

    # ── Check 9: 실제 DB 검증 (선택) ──
    if db_path:
        db_schema = parse_db_schema(db_path)
        if db_schema:
            for tname in ["activity_summaries", "daily_wellness", "metric_store"]:
                ddl_cols = set(ddl.get(tname, []))
                db_cols = set(db_schema.get(tname, []))
                if ddl_cols and db_cols:
                    only_ddl_t = ddl_cols - db_cols
                    only_db_t = db_cols - ddl_cols
                    if only_ddl_t:
                        results.append(("🔴", f"DB '{tname}': DDL에만 — {', '.join(sorted(only_ddl_t))}"))
                    if only_db_t:
                        results.append(("🔴", f"DB '{tname}': DB에만 — {', '.join(sorted(only_db_t))}"))
                elif not db_cols and ddl_cols:
                    results.append(("🟠", f"DB '{tname}': DDL에 있으나 DB에 없음"))
        else:
            results.append(("🟡", f"DB 파일 없음: {db_path}"))

    check_extractors(results)
    check_wellness_types(results)
    check_calculators(results)
    check_validator(results)

    # ── Check 17: 등급 경계 단일 정의(src/metrics/bands.py) — 프론트 등급표 재발 방지 ──
    grade_fn = re.compile(r"export function (meaningFor|tsbStatus|readinessStatus|formBand)\b")
    fe_hits = [str(f.relative_to(ROOT)) for f in (ROOT / "frontend" / "src").rglob("*.ts")
               if grade_fn.search(f.read_text(encoding="utf-8"))]
    if fe_hits:
        results.append(("🔴", f"프론트에 등급 경계 함수 — 서버 bands.py status를 쓸 것: {', '.join(fe_hits)}"))
    else:
        results.append(("✅", "등급 경계: 프론트 등급표 없음(bands.py 단일 정의)"))

    # ── Check 18·19: activity 계산 그룹당 1회(21 design §7.3 C3) · SEMANTIC_GROUPS 멤버 실재 ──
    if db_path:
        results += _check_group_once(db_path)
        results += _check_adj_accepted(db_path)
        from scripts.check_race_invariants import check_race_invariants
        results += check_race_invariants(db_path)

    return results


# ─────────────────────────────────────────────
# 5. 출력
# ─────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="RunPulse 데이터 정합성 검증")
    parser.add_argument("--db", default=None, help="SQLite DB 경로 (선택)")
    args = parser.parse_args()

    results = check_all(args.db)

    red = [r for r in results if r[0] == "🔴"]
    orange = [r for r in results if r[0] == "🟠"]
    yellow = [r for r in results if r[0] == "🟡"]

    print(f"\n{'='*60}")
    print(f"  RunPulse 데이터 정합성 검증 결과")
    print(f"{'='*60}")
    print(f"  MetricDefs: {len(METRIC_REGISTRY)}")
    print(f"  Categories: {len(METRIC_CATEGORIES) - 1}")
    print(f"  검증 항목: 19")
    print(f"{'='*60}")
    print(f"  🔴 오류:  {len(red)}")
    print(f"  🟠 경고:  {len(orange)}")
    print(f"  🟡 참고:  {len(yellow)}")
    print(f"{'='*60}\n")

    for sev, msg in results:
        if sev == "✅":
            continue  # OK 항목은 요약에서 생략
        print(f"  {sev} {msg}")

    if not results:
        print("  ✅ 모든 검증 통과!")

    print()

    if red:
        sys.exit(2)
    elif orange or yellow:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
