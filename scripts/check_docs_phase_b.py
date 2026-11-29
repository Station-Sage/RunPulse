"""check_docs 검사 18~22 — Phase 4 Metrics·Phase 5 서비스·Phase 6 적재·감사 인벤토리·결정-상태 불변식."""
import ast
import os
import re
import subprocess
import sys
from pathlib import Path

from scripts.check_docs_core import (
    MAX_LINES, ROOT, SCAN_DIRS, _get_docstring, _parse_columns_from_ddl, check, error, ok, warn,
)



@check("18. Phase 4 Metrics Engine 파일 존재 & 인터페이스 검증", ["phase"])
def check_phase4_metrics():
    metrics_dir = ROOT / "src" / "metrics"

    # 핵심 파일 확인 — reprocess 는 src/sync/reprocess.py 가 담당(검사 17). src/metrics/reprocess.py 는 호출자 0 이라 삭제(S4-90)
    required = [
        "base.py", "engine.py", "cli.py",
        "trimp.py", "hrss.py", "pmc.py", "acwr.py", "cirs.py",
        "utrs.py", "vdot.py", "darp.py", "classifier.py",
    ]
    missing = [f for f in required if not (metrics_dir / f).exists()]
    if missing:
        for f in missing:
            error(f"src/metrics/{f} 없음")
    else:
        ok(f"Phase 4 핵심 파일 {len(required)}개 전부 존재")

    # engine.py: ALL_CALCULATORS 수 + topological_sort + 핵심 함수
    engine = metrics_dir / "engine.py"
    if engine.exists():
        text = engine.read_text(encoding="utf-8")
        if "ALL_CALCULATORS" not in text:
            error("engine.py: ALL_CALCULATORS 없음")
        else:
            ok("engine.py: ALL_CALCULATORS 존재")
        if "_topological_sort" not in text:
            error("engine.py: _topological_sort() 없음")
        else:
            ok("engine.py: _topological_sort() 존재")
        required_fns = ["recompute_recent", "recompute_all", "clear_runpulse_metrics"]
        missing_fns = [f for f in required_fns if f"def {f}" not in text]
        if missing_fns:
            for fn in missing_fns:
                error(f"engine.py: {fn}() 없음")
        else:
            ok(f"engine.py: 실행 함수 {required_fns} 전부 존재")
        # ALL_CALCULATORS 수 검증 (설계: 38개)
        try:
            from src.metrics.engine import ALL_CALCULATORS
            if len(ALL_CALCULATORS) != 38:
                error(f"ALL_CALCULATORS 수: {len(ALL_CALCULATORS)}개 (설계: 38개)")
            else:
                ok(f"ALL_CALCULATORS 수: {len(ALL_CALCULATORS)}개 (설계 38개 일치)")
        except Exception:
            warn("ALL_CALCULATORS import 실패 — 수 검증 건너뜀")

    # base.py: CalcContext 전체 API (14개) + CalcResult + ConfidenceBuilder
    base = metrics_dir / "base.py"
    if base.exists():
        text = base.read_text(encoding="utf-8")
        required_apis = [
            "def get_metric", "def get_metric_json", "def get_metric_text",
            "def get_wellness", "def get_streams", "def get_laps",
            "def get_activities_in_range", "def get_activity_metric",
            "def get_activity_metric_text", "def get_activity_metric_series",
            "def get_daily_load", "def get_daily_metric_series",
            "def get_wellness_series", "def update_metric_cache",
        ]
        missing_api = [api for api in required_apis if api not in text]
        if missing_api:
            for api in missing_api:
                error(f"base.py: CalcContext {api}() 없음")
        else:
            ok(f"base.py: CalcContext API {len(required_apis)}개 전부 존재")
        for cls in ["CalcResult", "ConfidenceBuilder"]:
            if f"class {cls}" not in text:
                error(f"base.py: {cls} 없음")
            else:
                ok(f"base.py: {cls} 존재")

    # SEMANTIC_GROUPS 확인 (metric_groups.py)
    mg = ROOT / "src" / "utils" / "metric_groups.py"
    if not mg.exists():
        error("src/utils/metric_groups.py 없음")
    else:
        text = mg.read_text(encoding="utf-8")
        if "SEMANTIC_GROUPS" not in text:
            error("metric_groups.py: SEMANTIC_GROUPS 없음")
        else:
            ok("metric_groups.py: SEMANTIC_GROUPS 존재")


# ════════════════════════════════════════
#  19. Phase 5 서비스 레이어 파일 존재 검증
# ════════════════════════════════════════
@check("19. Phase 5 서비스 레이어 파일 존재 검증", ["phase"])
def check_phase5_services():
    # 서비스 파일 → 대표 함수
    required_services = [
        ("src/services/activity_service.py",  "get_activity_list"),
        ("src/services/dashboard_service.py", "get_dashboard_data"),
        ("src/services/wellness_service.py",  "get_wellness_detail"),
    ]
    # 헬퍼 파일 → 대표 함수
    required_helpers = [
        ("src/ai/ai_context_legacy.py",       "build_context"),
        ("src/utils/template_helpers.py",       "format_pace"),
    ]
    # dedup 확장 — group 관리 함수
    required_dedup = [
        ("src/utils/dedup.py",                "assign_group_to_activities"),
        ("src/utils/dedup.py",                "remove_from_group"),
    ]

    missing_files = []
    missing_fns = []

    for rel_path, fn_name in required_services + required_helpers + required_dedup:
        path = ROOT / rel_path
        if not path.exists():
            if rel_path not in missing_files:
                missing_files.append(rel_path)
        else:
            text = path.read_text(encoding="utf-8")
            if f"def {fn_name}" not in text:
                missing_fns.append(f"{rel_path}: {fn_name}() 없음")


    if missing_files:
        for f in missing_files:
            error(f"Phase 5 파일 없음: {f}")
    if missing_fns:
        for m in missing_fns:
            error(f"Phase 5 미구현 함수: {m}")
    if not missing_files and not missing_fns:
        ok(f"Phase 5 서비스 파일 {len(required_services)}개 + 헬퍼 {len(required_helpers)}개 전부 존재")


# ════════════════════════════════════════
#  20. Phase 6 초기 적재 & 검증 파일 존재 & 인터페이스 검증
# ════════════════════════════════════════
@check("20. Phase 6 초기 적재 & 검증 파일 존재 & 인터페이스 검증", ["phase"])
def check_phase6_load_validate():
    # ── GarminBulkLoader ──
    bulk_path = ROOT / "src" / "sync" / "garmin_bulk_loader.py"
    if not bulk_path.exists():
        error("src/sync/garmin_bulk_loader.py 없음")
    else:
        text = bulk_path.read_text(encoding="utf-8")
        if "class GarminBulkLoader" not in text:
            error("garmin_bulk_loader.py: GarminBulkLoader 클래스 없음")
        else:
            ok("garmin_bulk_loader.py: GarminBulkLoader 클래스 존재")
        if "def load" not in text:
            error("garmin_bulk_loader.py: load() 없음")
        else:
            ok("garmin_bulk_loader.py: load() 존재")
        for const in ("_SUMMARY_SUFFIX", "_DETAIL_SUFFIX"):
            if const not in text:
                error(f"garmin_bulk_loader.py: {const} 상수 없음")
            else:
                ok(f"garmin_bulk_loader.py: {const} 존재")

    # ── DataValidator & validation 패키지 ──
    val_pkg = ROOT / "src" / "validation"
    for fname in ("__init__.py", "validator.py", "__main__.py"):
        if not (val_pkg / fname).exists():
            error(f"src/validation/{fname} 없음")

    validator_path = val_pkg / "validator.py"
    if validator_path.exists():
        text = validator_path.read_text(encoding="utf-8")
        if "class DataValidator" not in text:
            error("validator.py: DataValidator 클래스 없음")
        else:
            ok("validator.py: DataValidator 클래스 존재")
        if "def run_all" not in text:
            error("validator.py: run_all() 없음")
        else:
            ok("validator.py: run_all() 존재")
        if "class CheckResult" not in text:
            error("validator.py: CheckResult 없음")
        else:
            ok("validator.py: CheckResult 존재")
        # 12개 _check_* 메서드 확인
        check_methods = re.findall(r"def (_check_\w+)", text)
        if len(check_methods) != 12:
            error(f"validator.py: _check_* 메서드 수 {len(check_methods)}개 (설계: 12개) — {check_methods}")
        else:
            ok(f"validator.py: _check_* 메서드 12개 확인")

    # ── db_status.py ──
    db_status_path = ROOT / "src" / "utils" / "db_status.py"
    if not db_status_path.exists():
        error("src/utils/db_status.py 없음")
    else:
        text = db_status_path.read_text(encoding="utf-8")
        for fn in ("get_status", "print_status"):
            if f"def {fn}" not in text:
                error(f"db_status.py: {fn}() 없음")
            else:
                ok(f"db_status.py: {fn}() 존재")

    # ── snapshot.sh ──
    snapshot = ROOT / "scripts" / "snapshot.sh"
    if not snapshot.exists():
        warn("scripts/snapshot.sh 없음 (선택 사항)")
    else:
        ok("scripts/snapshot.sh 존재")


# ════════════════════════════════════════
#  21. 감사 커버리지 인벤토리 ↔ 실제 화면 라우트 일치 (API 는 pytest 가 검증)
# ════════════════════════════════════════
@check("21. 감사 커버리지 인벤토리 화면 목록 일치", ["code"])
def check_audit_inventory():
    import json
    inv_path = ROOT / "v0.3" / "data" / "audit" / "coverage_inventory.json"
    if not inv_path.exists():
        error("coverage_inventory.json 없음 — `.venv/bin/python scripts/audit/inventory.py --write`")
        return
    sys.path.insert(0, str(ROOT))
    from scripts.audit.inventory import frontend_screens
    committed = set(json.loads(inv_path.read_text(encoding="utf-8"))["screens"])
    live = set(frontend_screens())
    if committed == live:
        ok(f"인벤토리 화면 {len(live)}개 일치")
    else:
        error(f"인벤토리 불일치: 추가 {sorted(live - committed)}, 삭제 {sorted(committed - live)}")


# ════════════════════════════════════════
#  22. 결정-상태 불변식 (DECISIONS.md 대기 vs BACKLOG.md stage)
# ════════════════════════════════════════
@check("22. 결정-상태 불변식 (DECISIONS.md 대기 vs BACKLOG.md stage)", ["general"])
def check_decision_stage_consistency():
    from scripts.audit import decision_guard
    from scripts.autopilot import settings
    # 어느 체크아웃에서 실행하든 라이브 큐(AUTOPILOT_HOST_DIR)를 본다 — ROOT 상대경로는
    # 이 스크립트를 실행 중인 체크아웃의 BACKLOG.md 사본을 가리켜, external 선언이 있어도
    # 그 사본 옆에는 queue_state.json 이 없어 StateError 로 깨진다.
    bl = settings.QUEUE_PATH
    if not bl.exists():
        warn("BACKLOG.md 없음 — 건너뜀")
        return
    problems = decision_guard.find_mismatches(bl, settings.DECISIONS_PATH)
    if problems:
        for p in problems:
            error(p)
    else:
        ok("DECISIONS.md 대기 기록과 BACKLOG.md stage 일치")
