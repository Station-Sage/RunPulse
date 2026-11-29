# CLAUDE.md - RunPulse

Garmin·Strava·Intervals.icu·Runalyze 러닝 데이터를 통합해 지표와 코칭을 제공한다. Flask + SvelteKit, SQLite.

## 폴더와 브랜치
| 폴더 | 용도 | 브랜치 |
|---|---|---|
| `~/projects/RunPulse` | 앱 개발 + 운영 | `renew/data-architecture` (운영 소스) |
| `~/projects/RunPulse-console` | 콘솔·감사·오토파일럿·작업자 실행기 | `ops/autopilot-host` (바꾸지 않음) |

- 병합·push·운영 반영은 사용자가 지시할 때만 한다.
- `main`·`dev` 는 현재 쓰지 않는다. 작업 브랜치는 `feat/*`, `fix/*`, `chore/*`.

## 운영 주의 (RunPulse 폴더)
- 폴더가 앱 컨테이너(`runpulse-runpulse-1`)에 그대로 연결돼 있다. `src/` 는 저장하면, `frontend/` 는 `npm run build` 하면 바로 운영에 반영된다.
- `.env`, `config.json`, `.mcp.json`, `data/` 는 비밀·실데이터다. 커밋하지 않는다. `enc:` 자격증명은 컨테이너 안에서만 복호화된다.
- 재시작 `docker restart runpulse-runpulse-1`, 로그 `docker logs --since 5m runpulse-runpulse-1`

## 테스트와 검사
- 앱: `~/.venvs/runpulse/bin/python -m pytest tests/<대상>` (시스템 python3 에는 flask 가 없다)
- 콘솔 영역: `scripts/test_ops.sh`
- 전체 `pytest tests/` 는 사용자가 요청할 때만
- 문서: `python3 scripts/check_docs.py`

## 코드와 문서
- 파일 찾기: `v0.3/data/files_index.md` 를 grep (통째로 읽지 않음). 파일·폴더 설명의 원본은 docstring.
- 영역별 규칙은 `.claude/rules/` 에 있고, 해당 파일을 다룰 때 올라온다.

| 필요할 때만 읽는 것 | 위치 |
|---|---|
| 현재 작업·버그 | `BACKLOG.md` (콘솔: `docs/ops/BACKLOG.md`) |
| v2 화면 설계 | `v0.3/data/phase-7-ui-renewal/design-2026-10/README.md` |
| 설계 결정(새 결정도 여기) | `v0.3/data/decisions.md` |
| 스키마·레이어 | `v0.3/data/architecture.md` |
| 지표 | `v0.3/data/metric_dictionary.md`, 계산식 원본 `v0.2/.ai/metrics.md` |

`LATER.md` 는 사용자가 지시할 때만 읽는다.

## 작업 방식
- 세션을 시작할 때 파일을 미리 읽지 않는다. 문서는 필요한 부분만 읽는다.
- 코드를 고치기 전에 계획을 보여주고 승인받는다. 설계 변경은 확인한다.
- 임시방편보다 근본 해결책을 제안한다. 설명은 핵심만.
