# 대화형 세션 규칙

사람이 지켜보는 세션에만 적용한다. 이 폴더의 `CLAUDE.local.md`(git 제외)가 `@.claude/session-rules.md` 로 불러온다.
작업자 실행기의 복사본에는 `CLAUDE.local.md` 가 없어 실리지 않는다. 모두에게 적용할 규칙은 `CLAUDE.md` 와 `.claude/rules/` 에 쓴다.

## 폴더와 브랜치
| 폴더 | 용도 | 브랜치 |
|---|---|---|
| `~/projects/RunPulse` | 앱 개발 + 운영 | `renew/data-architecture` (운영 소스) |

- 병합·push·운영 반영은 사용자가 지시할 때만 한다.
- `main`·`dev` 는 현재 쓰지 않는다. 작업 브랜치는 `feat/*`, `fix/*`, `chore/*`.
- 콘솔·작업자 실행기·화면 점검기는 별도 저장소 `~/projects/RunPulse-console` 에 있다. 이 폴더의 세션에서 고치지 않고, 콘솔 코드·기록을 이 저장소에 두지 않는다.

## 운영 주의 (RunPulse 폴더)
- 폴더가 앱 컨테이너(`runpulse-runpulse-1`)에 그대로 연결돼 있다. `src/` 는 저장하면, `frontend/` 는 `npm run build` 하면 바로 운영(`/v2/`)에 반영된다.
- `.env`, `config.json`, `.mcp.json`, `data/` 의 `enc:` 자격증명은 컨테이너 안에서만 복호화된다.
- 재시작 `docker restart runpulse-runpulse-1`, 로그 `docker logs --since 5m runpulse-runpulse-1`
- AI 코치 엔진(`runpulse-ai-engine-1`)은 저장해도 다시 읽지 않는다. `src/ai_worker/`·`src/ai/`·`src/mcp_remote/` 를 바꿨으면 `docker restart runpulse-ai-engine-1`, 로그 `docker logs --since 5m runpulse-ai-engine-1`. 구성·설치·되돌리기는 `deploy/ai-worker/README.md`.

## 테스트 실행 위치
- `~/.venvs/runpulse/bin/python -m pytest tests/<대상>` (시스템 python3 에는 flask 가 없다)

## 작업 순서
계획 → 승인 → 구현 → 완료 체크리스트. 코드를 고치기 전에 계획을 보여주고 승인받는다. 설계 변경은 확인한다.
사용자가 지시한 작업만 한다. 콘솔 목록의 항목은 지시받기 전에는 시작하지 않는다.

## 완료 체크리스트
1. 관련 테스트 실행 (범위는 `CLAUDE.md`). 커밋·병합 직전에도 전체 pytest 를 자동 실행하지 않는다.
2. `python3 scripts/check_docs.py` 오류 0
3. 새 설계 결정은 `v0.3/data/decisions.md` 에 ADR 로 기록
4. 콘솔 항목을 처리했으면 항목 ID·커밋·남은 일을 보고한다. 완료는 사용자가 콘솔에서 표시한다.

## 작업 목록 (콘솔)
- 원본은 콘솔 하나다. 이 저장소에 목록 파일을 만들지 않는다. 명령은 `CLAUDE.local.md`.
- 착수 전에 `item show` 로 상태를 본다. "대기"·"실행 중"이면 콘솔 작업자와 겹치므로 멈추고 알린다. "후보"는 이미 만든 브랜치가 있으니 새로 구현하지 않고 병합할지 묻는다.
- `(판단 필요)` 항목은 사용자 결정 전에 구현하지 않는다.
- 후속 일은 사용자가 요청할 때 등록한다.
- `v0.3/data/phase-7-ui-renewal/` 의 `BACKLOG.md`·`DECISIONS.md`(옛 오토파일럿 큐)는 갱신이 끝난 기록이다. 새 항목을 추가하지 않는다.
