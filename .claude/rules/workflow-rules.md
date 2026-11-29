# 워크플로 규칙

> 콘솔·감사·오토파일럿 작업에서는 `BACKLOG.md`·`DONE.md` 를 `docs/ops/` 의 같은 이름 파일로 읽는다. 오토파일럿 큐(`v0.3/data/phase-7-ui-renewal/BACKLOG.md`)는 별개다.

## 작업 순서
계획 → 승인 → 구현 → 완료 체크리스트. BACKLOG 에 없는 작업을 임의로 시작하지 않는다.

## 완료 체크리스트
1. 관련 테스트 실행 (범위는 CLAUDE.md). 커밋·병합 직전에도 전체 pytest 를 자동 실행하지 않는다.
2. `python3 scripts/check_docs.py` 오류 0
3. 새 설계 결정은 `v0.3/data/decisions.md` 에 ADR 로 기록
4. `BACKLOG.md` 갱신: 끝난 항목은 지우고 `DONE.md` 에 한 줄

## BACKLOG 운영
- 열린 항목만, 항목당 한두 줄(`[ID] 남은 일 → 문서`). 진행 이력·결과는 설계 문서에 적는다.
- NOW 최대 5, NEXT 최대 10. NEXT → NOW 승격은 사용자 확인 후.
- `(판단 필요)` 항목은 사용자 지시 없이 진행하지 않는다.
- 미룬 항목은 `LATER.md`. 승격은 사용자 지시로만.
- 긴급 1건은 직접 지시로 진행하고 `DONE.md` 에 기록한다.
- `DONE.md` 는 20건까지 (이전 이력은 git log).
