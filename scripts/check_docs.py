#!/usr/bin/env python3
"""문서 정합성 검증 스크립트 (v0.3 Phase 6 확장판).

검사 항목:
 1. BACKLOG.md NOW 항목 수 (5개 이하)                    [general]
 2. files_index.md 동기화 검증                            [code]
 3. 300줄 초과 파일 목록                                  [code]
 4. pytest 수집 수 출력                                   [code]
 5. metric_dictionary.md 동기화 검증                      [metric]
 6. ALL_CALCULATORS 수 vs 문서 기재 수 비교               [metric]
 7. SEMANTIC_GROUPS 수 vs 문서 기재 수 비교               [metric]
 8. 테스트 파일 수 vs files_index.md 비교                 [code]
 9. Outdated 표현 스캔                                    [general]
10. (삭제됨) phase_summary.md → architecture.md 대체     [phase]
11. architecture.md DDL vs db_setup.py DDL 컬럼 수        [schema]
12. 카테고리 삼중 정합성 (calculator vs registry vs dict)  [metric]
13. 서비스 레이어 의존 함수 존재 검증                      [phase]
14. 설계서 숫자 표현 일치 (테이블 수, 컬럼 수)            [schema]
15. docstring 누락 검사                                   [code]
16. Phase 2 Extractor 파일 존재 & 인터페이스 검증          [phase]
17. Phase 3 Sync 핵심 파일 존재 검증                      [phase]
18. Phase 4 Metrics Engine 파일 존재 & 인터페이스 검증    [phase]
19. Phase 5 서비스 레이어 파일 존재 검증                  [phase]
20. Phase 6 초기 적재 & 검증 파일 존재 & 인터페이스 검증  [phase]
21. 감사 커버리지 인벤토리 화면 목록 일치                 [code]
22. 결정-상태 불변식 (DECISIONS.md 대기 vs BACKLOG.md stage) [general]

사용법:
  python3 scripts/check_docs.py              # 전체 실행
  python3 scripts/check_docs.py --tag metric  # metric 관련만
  python3 scripts/check_docs.py --tag schema  # 스키마 관련만
  python3 scripts/check_docs.py --tag phase   # Phase 문서 관련만
  python3 scripts/check_docs.py --tag code    # 코드 규칙만
  python3 scripts/check_docs.py --list        # 검사 목록 출력
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts import check_docs_core as core  # noqa: E402
# import 순서 = 검사 등록 순서(출력 번호 순)
from scripts import (  # noqa: E402,F401
    check_docs_general, check_docs_consistency, check_docs_phase_a, check_docs_phase_b,
)


def main():
    parser = argparse.ArgumentParser(description="문서 정합성 검증")
    parser.add_argument("--tag", type=str, default=None,
                        help="특정 태그만 실행 (metric, schema, phase, code, general)")
    parser.add_argument("--list", action="store_true", dest="list_checks",
                        help="검사 목록만 출력")
    args = parser.parse_args()

    if args.list_checks:
        print("등록된 검사 목록:")
        for title, tags, _ in core._checks:
            print(f"  [{', '.join(tags)}] {title}")
        print(f"\n총 {len(core._checks)}개 검사")
        return

    run_tag = args.tag.lower() if args.tag else None
    ran = 0

    for title, tags, fn in core._checks:
        if run_tag and run_tag not in tags:
            continue
        core.section(title)
        ran += 1
        try:
            fn()
        except Exception as e:
            core.error(f"검사 실행 중 예외: {e}")

    core.section("결과 요약")
    tag_label = f" (태그: {run_tag})" if run_tag else ""
    print(f"  실행{tag_label}: {ran}개 검사")
    print(f"  Errors: {core.errors}")
    print(f"  Warnings: {core.warnings}")
    if core.errors == 0:
        print("  [PASS] 모든 필수 검사 통과")
    else:
        print(f"  [FAIL] {core.errors}개 필수 문제 발견")
    if core.warnings > 0:
        print(f"  [INFO] {core.warnings}개 경고 (권장 수정)")
    sys.exit(1 if core.errors else 0)


if __name__ == "__main__":
    main()
