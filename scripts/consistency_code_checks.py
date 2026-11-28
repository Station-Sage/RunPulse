"""Extractor·wellness entity_type·Calculator·DataValidator 구조 검사 — check_data_consistency 에서 분리."""
import re
from pathlib import Path

from src.utils.metric_registry import METRIC_REGISTRY, METRIC_CATEGORIES

ROOT = Path(__file__).resolve().parent.parent


def check_extractors(results: list) -> None:
    """Check 10~12: Extractor _metric() category·미등록·폐기 예정 메트릭."""
    # ── Check 10: Extractor _metric() category 값 검증 ──
    # _metric() 호출에서 category= kwarg가 16-domain 카테고리 내인지 확인.
    extractor_dir = ROOT / "src" / "sync" / "extractors"
    valid_cats = set(METRIC_CATEGORIES.keys())  # 16개 + _unmapped
    for ext_file in sorted(extractor_dir.glob("*_extractor.py")):
        text = ext_file.read_text(encoding="utf-8")
        for m in re.finditer(r'category=["\'](\w+)["\']', text):
            cat = m.group(1)
            if cat not in valid_cats:
                line_num = text[:m.start()].count('\n') + 1
                results.append(("🔴", f"Extractor 구버전 category — {ext_file.name}:{line_num} — '{cat}'"))

    # ── Check 11: Extractor _metric() 미등록 메트릭 이름 검출 ──
    # _metric("name", ...) 첫 인자가 METRIC_REGISTRY에 없고 어떤 alias 값에도 없으면 미등록.
    # 미등록 메트릭은 _unmapped category로 저장되어 검색/집계 불가.
    registered_names = set(METRIC_REGISTRY.keys())
    alias_values: set[str] = set()
    for md in METRIC_REGISTRY.values():
        for raw in md.aliases.values():
            alias_values.add(raw)
    for ext_file in sorted(extractor_dir.glob("*_extractor.py")):
        text = ext_file.read_text(encoding="utf-8")
        for m in re.finditer(r'self\._metric\(["\'](\w+)["\']\s*,', text):
            name = m.group(1)
            if name not in registered_names and name not in alias_values:
                line_num = text[:m.start()].count('\n') + 1
                results.append(("🔴", f"Extractor 미등록 메트릭 — {ext_file.name}:{line_num} — '{name}'"))

    # ── Check 12: Extractor _metric() 폐기 예정 메트릭 이름 검출 ──
    # 제거가 확정된 메트릭이 extractor에 다시 추가되지 않도록 방어.
    deprecated: dict[str, str] = {
        # 예시: "metric_name": "제거 사유"
    }
    for ext_file in sorted(extractor_dir.glob("*_extractor.py")):
        text = ext_file.read_text(encoding="utf-8")
        for m in re.finditer(r'self\._metric\(["\'](\w+)["\']\s*,', text):
            name = m.group(1)
            if name in deprecated:
                line_num = text[:m.start()].count('\n') + 1
                results.append(("🟠", f"Extractor 폐기 예정 메트릭 — {ext_file.name}:{line_num} — '{name}' ({deprecated[name]})"))


def check_wellness_types(results: list) -> None:
    """Check 13: Garmin wellness entity_type 이름 일관성."""
    # ── Check 13: Garmin wellness entity_type 이름 일관성 ──
    # garmin_wellness_sync.py의 WELLNESS_ENDPOINTS 키와
    # reprocess.py의 wellness_types가 동일한 wellness_* 이름을 사용하는지 확인.
    # 설계 spec: wellness_sleep, wellness_hrv, wellness_body_battery,
    #            wellness_stress, wellness_user_summary, wellness_training_readiness
    REQUIRED_WELLNESS_TYPES = {
        "wellness_sleep", "wellness_hrv", "wellness_body_battery",
        "wellness_stress", "wellness_user_summary", "wellness_training_readiness",
    }
    OLD_WELLNESS_TYPES = {"sleep_day", "hrv_day", "body_battery_day",
                          "stress_day", "user_summary_day"}

    sync_dir = ROOT / "src" / "sync"
    gws_path = sync_dir / "garmin_wellness_sync.py"
    rp_path = sync_dir / "reprocess.py"

    if gws_path.exists():
        text = gws_path.read_text(encoding="utf-8")
        missing = [t for t in REQUIRED_WELLNESS_TYPES if t not in text]
        old_found = [t for t in OLD_WELLNESS_TYPES if f'"{t}"' in text or f"'{t}'" in text]
        if missing:
            results.append(("🔴", f"garmin_wellness_sync.py: 설계 entity_type 누락 — {', '.join(sorted(missing))}"))
        if old_found:
            results.append(("🔴", f"garmin_wellness_sync.py: 구버전 entity_type 사용 — {', '.join(old_found)}"))
        if not missing and not old_found:
            pass  # OK — 출력은 check_docs.py에서 담당

    if rp_path.exists():
        text = rp_path.read_text(encoding="utf-8")
        old_found = [t for t in OLD_WELLNESS_TYPES if f'"{t}"' in text or f"'{t}'" in text]
        if old_found:
            results.append(("🔴", f"reprocess.py: 구버전 wellness entity_type 사용 — {', '.join(old_found)}"))


def check_calculators(results: list) -> None:
    """Check 14~15: Calculator category·produces."""
    # ── Check 14: Calculator category 속성 16-domain 준수 ──
    # 구버전 rp_* 카테고리 재유입 방지.
    try:
        from src.metrics.engine import ALL_CALCULATORS as _all_calcs
        valid_calc_cats = set(METRIC_CATEGORIES.keys()) - {"_unmapped"}
        for _calc in _all_calcs:
            _cat = getattr(_calc, "category", None)
            _name = getattr(_calc, "name", "?")
            if _cat and _cat not in valid_calc_cats:
                results.append(("🔴", f"Calculator '{_name}': 16-domain 외 category='{_cat}'"))
        _bad = [getattr(c, "name", "?") for c in _all_calcs
                if getattr(c, "category", None) not in valid_calc_cats]
        if not _bad:
            results.append(("✅", f"Calculator category 전체 16-domain 준수 ({len(_all_calcs)}개)"))
    except ImportError as e:
        results.append(("🟡", f"ALL_CALCULATORS import 실패 — Check 14 건너뜀: {e}"))

    # ── Check 15: Calculator produces ↔ METRIC_REGISTRY 등록 일치 ──
    # Calculator가 생성하는 메트릭이 METRIC_REGISTRY에 등록되어 있어야 함.
    try:
        from src.metrics.engine import ALL_CALCULATORS as _all_calcs2
        _registered = set(METRIC_REGISTRY.keys())
        _missing_produces = []
        for _calc in _all_calcs2:
            _cname = getattr(_calc, "name", "?")
            _produces = getattr(_calc, "produces", None) or [_cname]
            for _metric in _produces:
                if isinstance(_metric, str) and _metric not in _registered:
                    _missing_produces.append(f"'{_cname}' → '{_metric}'")
        if _missing_produces:
            for mp in _missing_produces:
                results.append(("🔴", f"Calculator produces 미등록: {mp}"))
        else:
            results.append(("✅", "Calculator produces 전체 METRIC_REGISTRY 등록 확인"))
    except ImportError as e:
        results.append(("🟡", f"ALL_CALCULATORS import 실패 — Check 15 건너뜀: {e}"))


def check_validator(results: list) -> None:
    """Check 16: DataValidator 구조 일관성."""
    # ── Check 16: DataValidator 구조 일관성 ──
    # _check_* 메서드가 설계대로 12개인지, CheckResult 필드가 올바른지 검증.
    validator_path = ROOT / "src" / "validation" / "validator.py"
    if not validator_path.exists():
        results.append(("🔴", "src/validation/validator.py 없음 — Phase 6 미구현"))
    else:
        import re as _re
        v_text = validator_path.read_text(encoding="utf-8")

        # _check_* 메서드 수
        check_methods = _re.findall(r"def (_check_\w+)", v_text)
        if len(check_methods) != 12:
            results.append(("🔴", f"DataValidator: _check_* 메서드 수 {len(check_methods)}개 (설계: 12개) — {check_methods}"))
        else:
            results.append(("✅", f"DataValidator: _check_* 메서드 12개 확인"))

        # CheckResult 필드 — name, status, expected, actual, message
        for field in ("name", "status", "expected", "actual", "message"):
            if field not in v_text:
                results.append(("🔴", f"CheckResult: '{field}' 필드 없음"))

        # run_all() 반환 타입 힌트 — list[CheckResult]
        if "def run_all" not in v_text:
            results.append(("🔴", "DataValidator.run_all() 없음"))

        # PASS/WARN/FAIL 상태 문자열 모두 사용 중인지
        for status in ("PASS", "WARN", "FAIL"):
            if f'"{status}"' not in v_text and f"'{status}'" not in v_text:
                results.append(("🟠", f"DataValidator: '{status}' 상태 미사용"))

        # GarminBulkLoader와의 연계 — source_payloads / metric_store 쿼리
        for table in ("source_payloads", "metric_store", "activity_summaries"):
            if table not in v_text:
                results.append(("🟠", f"DataValidator: '{table}' 테이블 미참조 (체크 누락 가능성)"))
