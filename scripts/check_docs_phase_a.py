"""check_docs 검사 14~17 — 설계서 숫자·docstring 누락·Phase 2 Extractor·Phase 3 Sync."""
import ast
import os
import re
import subprocess
import sys
from pathlib import Path

from scripts.check_docs_core import (
    MAX_LINES, ROOT, SCAN_DIRS, _get_docstring, _parse_columns_from_ddl, check, error, ok, warn,
)


# ════════════════════════════════════════
#  14. 설계서 숫자 표현 일치
# ════════════════════════════════════════
@check("14. 설계서 숫자 표현 일치", ["schema"])
def check_doc_numbers():
    setup_path = ROOT / "src" / "db_setup.py"
    if not setup_path.exists():
        warn("db_setup.py 없음")
        return

    setup_text = setup_path.read_text(encoding="utf-8")
    actual_counts = {}
    for table in ["activity_summaries", "daily_wellness", "daily_fitness", "metric_store"]:
        cols = _parse_columns_from_ddl(setup_text, table)
        if cols:
            actual_counts[table] = len(cols)

    doc_paths = [
        ROOT / "v0.3" / "data" / "architecture.md",
        ROOT / "v0.3" / "data" / "phase-1.md",
    ]

    for doc_path in doc_paths:
        if not doc_path.exists():
            continue
        text = doc_path.read_text(encoding="utf-8")
        rel = doc_path.relative_to(ROOT)

        for table, actual in actual_counts.items():
            patterns = [
                rf"{table}\s*[\(（]\s*(\d+)\s*(?:컬럼|cols?|columns?)",
                rf"{table}.*?(\d+)\s*(?:컬럼|cols?|columns?)",
            ]
            for pat in patterns:
                for m in re.finditer(pat, text, re.IGNORECASE):
                    doc_num = int(m.group(1))
                    if doc_num != actual:
                        line_num = text[:m.start()].count("\n") + 1
                        error(f"{rel}:{line_num} — {table} 컬럼 수: 문서={doc_num}, 코드={actual}")
                    break

    if not actual_counts:
        warn("db_setup.py에서 DDL 파싱 실패")
    else:
        ok(f"숫자 표현 검사 완료 (테이블 {len(actual_counts)}개)")


# ════════════════════════════════════════
#  15. docstring 누락 검사
# ════════════════════════════════════════
@check("15. docstring 누락 검사", ["code"])
def check_docstrings():
    missing = []

    for dir_key in SCAN_DIRS:
        dir_path = ROOT / dir_key
        if not dir_path.exists():
            continue

        # __init__.py docstring
        init_file = dir_path / "__init__.py"
        if init_file.exists() and not _get_docstring(init_file):
            missing.append(f"{dir_key}/__init__.py")

        # 각 모듈 docstring
        for f in sorted(dir_path.iterdir()):
            if f.suffix == ".py" and f.name != "__init__.py":
                if not _get_docstring(f):
                    rel = f.relative_to(ROOT)
                    missing.append(str(rel))

    if missing:
        for p in missing:
            warn(f"docstring 누락: {p}")
        print(f"  총 {len(missing)}개 파일에 docstring 없음")
    else:
        ok("모든 .py 파일에 docstring 있음")


# ════════════════════════════════════════
#  16. Phase 2 Extractor 파일 존재 & 인터페이스
# ════════════════════════════════════════
@check("16. Phase 2 Extractor 파일 존재 & 인터페이스", ["phase"])
def check_phase2_extractors():
    extractors_dir = ROOT / "src" / "sync" / "extractors"

    # 필수 파일 존재 확인
    required = [
        "base.py", "__init__.py",
        "garmin_extractor.py", "strava_extractor.py",
        "intervals_extractor.py", "runalyze_extractor.py",
    ]
    missing = [f for f in required if not (extractors_dir / f).exists()]
    if missing:
        for f in missing:
            error(f"src/sync/extractors/{f} 없음")
        return
    ok(f"Extractor 파일 {len(required)}개 전부 존재")

    # get_extractor() 팩토리 함수 확인
    init_text = (extractors_dir / "__init__.py").read_text(encoding="utf-8")
    if "def get_extractor" not in init_text:
        error("get_extractor() 없음 — src/sync/extractors/__init__.py")
    else:
        ok("get_extractor() 팩토리 함수 존재")

    # activity_types.py 존재 확인
    if not (ROOT / "src" / "utils" / "activity_types.py").exists():
        error("src/utils/activity_types.py 없음")
    else:
        ok("activity_types.py 존재")

    # 각 extractor에 SOURCE 클래스 변수 및 필수 메서드 확인
    ext_files = [
        ("garmin_extractor.py", "garmin"),
        ("strava_extractor.py", "strava"),
        ("intervals_extractor.py", "intervals"),
        ("runalyze_extractor.py", "runalyze"),
    ]
    for fname, source in ext_files:
        text = (extractors_dir / fname).read_text(encoding="utf-8")
        if f'SOURCE = "{source}"' not in text:
            warn(f"{fname}: SOURCE = \"{source}\" 없음")
        if "def extract_activity_core" not in text:
            error(f"{fname}: extract_activity_core() 미구현")
        if "def extract_activity_metrics" not in text:
            error(f"{fname}: extract_activity_metrics() 미구현")

    ok("4개 Extractor SOURCE, extract_activity_core/metrics 구현 확인")


# ════════════════════════════════════════
#  17. Phase 3 Sync 핵심 파일 존재 검증
# ════════════════════════════════════════
@check("17. Phase 3 Sync 핵심 파일 존재 검증", ["phase"])
def check_phase3_sync():
    sync_dir = ROOT / "src" / "sync"
    required = [
        "sync_result.py", "rate_limiter.py", "raw_store.py", "_helpers.py",
        "dedup.py", "orchestrator.py", "reprocess.py",
        "garmin_activity_sync.py", "garmin_wellness_sync.py",
        "strava_activity_sync.py", "intervals_activity_sync.py",
        "runalyze_activity_sync.py",
    ]
    missing = [f for f in required if not (sync_dir / f).exists()]
    if missing:
        for f in missing:
            error(f"src/sync/{f} 없음")
    else:
        ok(f"Phase 3 핵심 파일 {len(required)}개 전부 존재")


    # full_sync() 존재 확인
    orch = sync_dir / "orchestrator.py"
    if orch.exists():
        text = orch.read_text(encoding="utf-8")
        if "def full_sync" not in text:
            warn("orchestrator.py: full_sync() 없음")
        else:
            ok("orchestrator.py: full_sync() 존재")

    # dedup.run() 존재 + Union-Find 설계 확인
    dedup = sync_dir / "dedup.py"
    if dedup.exists():
        text = dedup.read_text(encoding="utf-8")
        if "def run" not in text:
            warn("dedup.py: run() 없음")
        else:
            ok("dedup.py: run() 존재")
        if "parent" not in text or "union" not in text:
            error("dedup.py: Union-Find 알고리즘 없음 (설계: Union-Find로 기존 그룹 보존 + 신규 매칭 추가)")
        else:
            ok("dedup.py: Union-Find 기반 그룹 보존 확인")

    # reprocess_all() 존재 확인
    rp = sync_dir / "reprocess.py"
    if rp.exists():
        text = rp.read_text(encoding="utf-8")
        if "def reprocess_all" not in text:
            warn("reprocess.py: reprocess_all() 없음")
        else:
            ok("reprocess.py: reprocess_all() 존재")

    # wellness entity_type 이름 검증 (설계: wellness_* prefix)
    OLD_WELLNESS_TYPES = {"sleep_day", "hrv_day", "body_battery_day",
                          "stress_day", "user_summary_day"}
    gws = sync_dir / "garmin_wellness_sync.py"
    if gws.exists():
        text = gws.read_text(encoding="utf-8")
        old_found = [t for t in OLD_WELLNESS_TYPES if f'"{t}"' in text or f"'{t}'" in text]
        if old_found:
            error(f"garmin_wellness_sync.py: 구버전 entity_type 사용 — {', '.join(old_found)} (→ wellness_* 로 변경)")
        else:
            ok("garmin_wellness_sync.py: wellness_* entity_type 사용 확인")
    if rp.exists():
        text = (sync_dir / "reprocess.py").read_text(encoding="utf-8")
        old_found = [t for t in OLD_WELLNESS_TYPES if f'"{t}"' in text or f"'{t}'" in text]
        if old_found:
            error(f"reprocess.py: 구버전 wellness entity_type 사용 — {', '.join(old_found)}")
        else:
            ok("reprocess.py: wellness_* entity_type 사용 확인")

