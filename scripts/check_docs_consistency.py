"""check_docs 검사 8~13 — 테스트 파일 수·outdated 표현·스키마 DDL·카테고리 삼중·db_helpers 의존."""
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
#  8. 테스트 파일 수
# ════════════════════════════════════════
@check("8. 테스트 파일 수 검증", ["code"])
def check_test_file_count():
    actual = len(list((ROOT / "tests").glob("test_*.py")))
    files_index = ROOT / "v0.3" / "data" / "files_index.md"
    if files_index.exists():
        text = files_index.read_text(encoding="utf-8")
        # files_index.md의 tests/ 섹션에서 파일 수 세기
        in_tests = False
        doc_count = 0
        for line in text.split("\n"):
            if line.startswith("## `tests/`"):
                in_tests = True
                continue
            if in_tests and line.startswith("## "):
                break
            if in_tests and line.startswith("### `test_"):
                doc_count += 1
        if doc_count > 0 and doc_count != actual:
            warn(f"files_index.md 테스트 파일 수: 문서={doc_count}, 실제={actual}")
        elif doc_count > 0:
            ok(f"테스트 파일 수 일치: {actual}")
        else:
            ok(f"실제 테스트 파일: {actual}개")
    else:
        ok(f"실제 테스트 파일: {actual}개")


# ════════════════════════════════════════
#  9. Outdated 표현 스캔
# ════════════════════════════════════════
@check("9. Outdated 표현 스캔", ["general"])
def check_outdated():
    outdated_patterns = [
        (r"12개 파이프라인", "11개 파이프라인 + 5개 앱 = 16개 테이블"),
        (r"13개 테이블", "11개 파이프라인 + 5개 앱 = 16개 테이블"),
        (r"44컬럼|44개 컬럼|44 col", "38컬럼 (id 포함)"),
        (r"computed_metrics", "metric_store"),
        (r"darp_5k(?!.*alias)", "race_pred_5k"),
        (r"GUIDE\.md", "files_index.md + docstring"),
    ]
    scan_dirs = [ROOT / "v0.3" / "data", ROOT / "src" / "metrics"]
    found = False
    for scan_dir in scan_dirs:
        if not scan_dir.exists():
            continue
        for md_file in scan_dir.glob("*.md"):
            # files_index.md는 자동 생성이라 건너뛰기
            if md_file.name == "files_index.md":
                continue
            text = md_file.read_text(encoding="utf-8")
            for pattern, replacement in outdated_patterns:
                for m in re.finditer(pattern, text):
                    line_start = text.rfind("\n", 0, m.start()) + 1
                    line_end = text.find("\n", m.end())
                    if line_end < 0:
                        line_end = len(text)
                    line_text = text[line_start:line_end]
                    if any(skip in line_text for skip in
                           ["→", "흡수", "잔존", "변경", "기존:", "기존 ", "aliases", "canonicalize",
                            "자동 생성", "수동 편집 금지", "삭제"]):
                        continue
                    rel = md_file.relative_to(ROOT)
                    line_num = text[:m.start()].count("\n") + 1
                    warn(f"{rel}:{line_num} — '{pattern}' 발견 (→ {replacement})")
                    found = True
    if not found:
        ok("outdated 표현 없음")


# ════════════════════════════════════════
#  10. phase_summary.md 소스 파일 목록 vs 실제
# ════════════════════════════════════════
@check("10. phase_summary.md 파일 목록 정합성", ["phase"])
def check_phase_summary_files():
    # phase_summary.md 삭제됨 (2026-04-05). architecture.md + phase-N.md로 대체.
    ok("phase_summary.md 삭제됨 — architecture.md + phase-N.md로 대체")


# ════════════════════════════════════════
#  11. architecture.md DDL vs db_setup.py DDL 컬럼 수
# ════════════════════════════════════════
@check("11. 스키마 DDL 컬럼 수 정합성", ["schema"])
def check_schema_columns():
    arch_path = ROOT / "v0.3" / "data" / "architecture.md"
    phase1_path = ROOT / "v0.3" / "data" / "phase-1.md"
    setup_path = ROOT / "src" / "db_setup.py"

    if not setup_path.exists():
        warn("db_setup.py 없음")
        return

    setup_text = setup_path.read_text(encoding="utf-8")

    doc_sources = {}
    if arch_path.exists():
        doc_sources["architecture.md"] = arch_path.read_text(encoding="utf-8")
    if phase1_path.exists():
        doc_sources["phase-1.md"] = phase1_path.read_text(encoding="utf-8")

    if not doc_sources:
        warn("architecture.md, phase-1.md 모두 없음")
        return

    for table in ["activity_summaries", "daily_wellness", "daily_fitness", "metric_store"]:
        setup_cols = _parse_columns_from_ddl(setup_text, table)
        if not setup_cols:
            warn(f"db_setup.py에서 {table} DDL을 찾을 수 없음")
            continue

        for doc_name, doc_text in doc_sources.items():
            doc_cols = _parse_columns_from_ddl(doc_text, table)
            if not doc_cols:
                continue

            if len(doc_cols) != len(setup_cols):
                doc_set, setup_set = set(doc_cols), set(setup_cols)
                only_doc = doc_set - setup_set
                only_setup = setup_set - doc_set
                error(f"{table} 컬럼 수 불일치: {doc_name}={len(doc_cols)}, db_setup.py={len(setup_cols)}")
                if only_doc:
                    print(f"    {doc_name}에만 있음: {sorted(only_doc)}")
                if only_setup:
                    print(f"    db_setup.py에만 있음: {sorted(only_setup)}")
            else:
                doc_set, setup_set = set(doc_cols), set(setup_cols)
                if doc_set != setup_set:
                    diff = doc_set.symmetric_difference(setup_set)
                    error(f"{table} 컬럼명 불일치 ({doc_name}): {sorted(diff)}")
                else:
                    ok(f"{table}: {doc_name} vs db_setup.py 일치 ({len(doc_cols)}개)")


# ════════════════════════════════════════
#  12. 카테고리 삼중 정합성
# ════════════════════════════════════════
@check("12. 카테고리 삼중 정합성", ["metric"])
def check_category_triple():
    calc_categories = {}
    try:
        from src.metrics.engine import ALL_CALCULATORS
        for calc in ALL_CALCULATORS:
            name = getattr(calc, "name", None)
            cat = getattr(calc, "category", None)
            if name and cat:
                calc_categories[name] = cat
                produces = getattr(calc, "produces", None)
                if produces:
                    for p in produces:
                        if isinstance(p, str):
                            calc_categories[p] = cat
    except ImportError:
        warn("ALL_CALCULATORS import 실패")
        return

    reg_categories = {}
    try:
        from src.utils.metric_registry import METRIC_REGISTRY
        for name, md in METRIC_REGISTRY.items():
            reg_categories[name] = md.category
    except ImportError:
        warn("METRIC_REGISTRY import 실패")

    dict_categories = {}
    dict_path = ROOT / "v0.3" / "data" / "metric_dictionary.md"
    if dict_path.exists():
        text = dict_path.read_text(encoding="utf-8")
        current_metric = None
        for line in text.split("\n"):
            name_match = re.match(r"^[-*]+\s*\*\*(\w+)\*\*", line)
            if name_match:
                current_metric = name_match.group(1)
            cat_match = re.search(r"\|\s*카테고리\s*\|\s*`(\w+)`", line)
            if cat_match and current_metric:
                dict_categories[current_metric] = cat_match.group(1)

    mismatches = []
    for name, calc_cat in sorted(calc_categories.items()):
        reg_cat = reg_categories.get(name)
        dict_cat = dict_categories.get(name)
        issues = []
        if reg_cat and reg_cat != calc_cat:
            issues.append(f"registry={reg_cat}")
        if dict_cat and dict_cat != calc_cat:
            issues.append(f"dictionary={dict_cat}")
        if issues:
            mismatches.append(f"{name}: calculator={calc_cat}, {', '.join(issues)}")

    if mismatches:
        for m in mismatches:
            error(f"카테고리 불일치 — {m}")
    else:
        ok(f"카테고리 삼중 정합: {len(calc_categories)}개 메트릭 일치")


# ════════════════════════════════════════
#  13. db_helpers 의존 함수 존재 검증
# ════════════════════════════════════════
@check("13. db_helpers 의존 함수 존재 검증", ["phase"])
def check_db_helpers_functions():
    required_db_helpers = [
        "upsert_activity", "upsert_metric", "upsert_metrics_batch",
        "get_primary_metric", "get_primary_metrics", "get_all_providers",
        "get_metrics_by_category", "get_metric_history",
        "upsert_daily_wellness",
    ]
    required_metric_priority = [
        "resolve_primary", "resolve_for_scope", "resolve_all_primaries",
    ]

    helpers_path = ROOT / "src" / "utils" / "db_helpers.py"
    if not helpers_path.exists():
        error("src/utils/db_helpers.py 없음")
        return
    text = helpers_path.read_text(encoding="utf-8")
    defined = set(re.findall(r"^def (\w+)", text, re.MULTILINE))
    missing = [f for f in required_db_helpers if f not in defined]
    if missing:
        for f in missing:
            error(f"db_helpers.py에 {f}() 없음")
    else:
        ok(f"db_helpers.py 필수 함수 {len(required_db_helpers)}개 전부 존재")

    priority_path = ROOT / "src" / "utils" / "metric_priority.py"
    if not priority_path.exists():
        error("src/utils/metric_priority.py 없음")
        return
    text2 = priority_path.read_text(encoding="utf-8")
    defined2 = set(re.findall(r"^def (\w+)", text2, re.MULTILINE))
    missing2 = [f for f in required_metric_priority if f not in defined2]
    if missing2:
        for f in missing2:
            error(f"metric_priority.py에 {f}() 없음")
    else:
        ok(f"metric_priority.py 필수 함수 {len(required_metric_priority)}개 전부 존재")



