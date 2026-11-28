"""check_docs 검사 1~7 — BACKLOG·files_index·줄수·pytest 수집·metric_dictionary·calculator/semantic 수."""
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
#  1. BACKLOG.md NOW 항목 수
# ════════════════════════════════════════
@check("1. BACKLOG.md NOW 항목 수", ["general"])
def check_backlog():
    backlog = ROOT / "BACKLOG.md"
    if not backlog.exists():
        warn("BACKLOG.md 없음 (선택 사항)")
        return
    text = backlog.read_text(encoding="utf-8")
    now_match = re.search(r"## NOW.*?\n(.*?)(?=\n## |\Z)", text, re.DOTALL)
    if now_match:
        now_items = re.findall(r"^- \[ \]", now_match.group(1), re.MULTILINE)
        count = len(now_items)
        if count <= 5:
            ok(f"NOW 항목: {count}개 (최대 5개)")
        else:
            warn(f"NOW 항목: {count}개 (최대 5개 권장)")
    else:
        ok("NOW 섹션 없음 (정상)")


# ════════════════════════════════════════
#  2. files_index.md 동기화 검증
# ════════════════════════════════════════
@check("2. files_index.md 동기화", ["code"])
def check_files_index():
    index_path = ROOT / "v0.3" / "data" / "files_index.md"
    if not index_path.exists():
        error("files_index.md 없음 — python3 scripts/gen_files_index.py 실행 필요")
        return

    text = index_path.read_text(encoding="utf-8")

    # files_index.md에 등록된 파일명 추출
    documented = set()
    for m in re.finditer(r"### `([a-zA-Z_][a-zA-Z0-9_]*\.py)`", text):
        documented.add(m.group(1))

    # 실제 파일 — SCAN_DIRS + tests + scripts 전부 포함
    all_dirs = SCAN_DIRS + ["tests", "scripts"]
    actual = set()
    for dir_key in all_dirs:
        dir_path = ROOT / dir_key
        if not dir_path.exists():
            continue
        for f in dir_path.iterdir():
            if f.suffix == ".py" and f.name != "__init__.py":
                actual.add(f.name)

    missing_in_doc = actual - documented
    missing_on_disk = documented - actual

    if missing_in_doc:
        for p in sorted(missing_in_doc):
            error(f"파일 존재하나 files_index.md에 미등록: {p}")
    if missing_on_disk:
        for p in sorted(missing_on_disk):
            warn(f"files_index.md에 등록되었으나 파일 없음: {p}")
    if not missing_in_doc and not missing_on_disk:
        ok(f"files_index.md 정합 ({len(documented)}개 파일)")



# ════════════════════════════════════════
#  3. 300줄 초과 파일
# ════════════════════════════════════════
@check("3. 300줄 초과 .py 파일", ["code"])
def check_line_count():
    over_limit = []
    src_dir = ROOT / "src"
    for py_file in sorted(src_dir.rglob("*.py")):
        if py_file.name == "__init__.py":
            continue
        try:
            line_count = len(py_file.read_text(encoding="utf-8").splitlines())
            if line_count > MAX_LINES:
                rel = py_file.relative_to(ROOT)
                over_limit.append((str(rel), line_count))
        except Exception:
            pass
    if over_limit:
        for path, count in over_limit:
            warn(f"{path}: {count}줄")
        print(f"  총 {len(over_limit)}개 파일이 {MAX_LINES}줄 초과")
    else:
        ok(f"모든 파일이 {MAX_LINES}줄 이하")


# ════════════════════════════════════════
#  4. pytest 수집 수
# ════════════════════════════════════════
@check("4. pytest 테스트 수집", ["code"])
def check_pytest_collect():
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "-q", "tests/"],
            capture_output=True, text=True, cwd=str(ROOT), timeout=60
        )
        lines_out = result.stdout.strip().splitlines()
        if lines_out:
            last = lines_out[-1]
            match = re.search(r"(\d+)\s+test", last)
            if match:
                ok(f"수집된 테스트: {match.group(1)}개")
            else:
                print(f"  [INFO] {last}")
    except subprocess.TimeoutExpired:
        warn("pytest 수집 타임아웃 (60초)")
    except FileNotFoundError:
        warn("pytest 미설치")


# ════════════════════════════════════════
#  5. metric_dictionary.md 동기화
# ════════════════════════════════════════
@check("5. metric_dictionary.md 동기화", ["metric"])
def check_metric_dictionary():
    try:
        from scripts.gen_metric_dictionary import get_structural_fingerprint
        fp = get_structural_fingerprint()
    except ImportError:
        warn("gen_metric_dictionary.py import 실패 — 검증 건너뜀")
        return

    dict_path = ROOT / "v0.3" / "data" / "metric_dictionary.md"
    if not dict_path.exists():
        error("metric_dictionary.md 없음 — python3 scripts/gen_metric_dictionary.py 실행 필요")
        return

    dict_text = dict_path.read_text(encoding="utf-8")

    calc_match = re.search(r"(\d+) calculators", dict_text)
    if calc_match:
        doc_calc = int(calc_match.group(1))
        if doc_calc != fp["calculator_count"]:
            error(f"calculator 수 불일치: 문서={doc_calc}, 코드={fp['calculator_count']}")
        else:
            ok(f"Calculator 수 일치: {doc_calc}")

    group_match = re.search(r"(\d+) semantic groups", dict_text)
    if group_match:
        doc_groups = int(group_match.group(1))
        if doc_groups != fp["group_count"]:
            error(f"group 수 불일치: 문서={doc_groups}, 코드={fp['group_count']}")
        else:
            ok(f"Semantic group 수 일치: {doc_groups}")

    missing_calcs = [n for n in fp["calculator_names"] if n not in dict_text]
    if missing_calcs:
        error(f"dictionary에 누락된 calculator: {missing_calcs}")
    else:
        ok(f"모든 calculator ({fp['calculator_count']}개) 문서에 포함")


# ════════════════════════════════════════
#  6. 문서 간 calculator 수 일치
# ════════════════════════════════════════
@check("6. 문서 간 calculator 수 일치", ["metric"])
def check_calculator_count():
    try:
        from src.metrics.engine import ALL_CALCULATORS
        code_count = len(ALL_CALCULATORS)
    except ImportError:
        warn("ALL_CALCULATORS import 실패")
        return

    doc_files = {
        "files_index.md": ROOT / "v0.3" / "data" / "files_index.md",
        "architecture.md": ROOT / "v0.3" / "data" / "architecture.md",
    }
    for doc_name, doc_path in doc_files.items():
        if not doc_path.exists():
            continue
        text = doc_path.read_text(encoding="utf-8")
        matches = re.findall(r"(?<![A-Za-z])(\d+)개?\s*calculator", text, re.IGNORECASE)
        if not matches:
            matches = re.findall(r"(?<![A-Za-z])(\d+)\s+calculators?", text, re.IGNORECASE)
        for m in matches:
            doc_num = int(m)
            if doc_num != code_count:
                error(f"{doc_name}: calculator 수 불일치 (문서={doc_num}, 코드={code_count})")
                break
        else:
            if matches:
                ok(f"{doc_name}: calculator 수 일치 ({code_count})")


# ════════════════════════════════════════
#  7. SEMANTIC_GROUPS 수 일치
# ════════════════════════════════════════
@check("7. Semantic groups 수 일치", ["metric"])
def check_semantic_groups():
    try:
        from src.utils.metric_groups import SEMANTIC_GROUPS
        code_count = len(SEMANTIC_GROUPS)
    except ImportError:
        warn("SEMANTIC_GROUPS import 실패")
        return

    doc_files = {
        "files_index.md": ROOT / "v0.3" / "data" / "files_index.md",
        "architecture.md": ROOT / "v0.3" / "data" / "architecture.md",
    }
    for doc_name, doc_path in doc_files.items():
        if not doc_path.exists():
            continue
        text = doc_path.read_text(encoding="utf-8")
        matches = re.findall(
            r"(\d+)개?\s*(?:시맨틱\s*)?(?:그룹|semantic\s*group|group)",
            text, re.IGNORECASE,
        )
        for m in matches:
            doc_num = int(m)
            if doc_num != code_count:
                error(f"{doc_name}: semantic group 수 불일치 (문서={doc_num}, 코드={code_count})")
                break
        else:
            if matches:
                ok(f"{doc_name}: group 수 일치 ({code_count})")


