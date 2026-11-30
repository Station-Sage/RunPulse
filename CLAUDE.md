# CLAUDE.md - RunPulse

Garmin·Strava·Intervals.icu·Runalyze 러닝 데이터를 통합해 지표와 코칭을 제공한다. Flask + SvelteKit, SQLite.

## 비밀과 데이터
- `.env`, `config.json`, `.mcp.json`, `data/` 는 비밀·실데이터다. 커밋하지 않고 외부로 보내지 않는다.

## 테스트와 검사
- 바꾼 부분의 테스트만 실행한다. 전체 `pytest tests/` 는 사용자가 요청할 때만. 인터프리터와 실행 위치는 실행 환경의 안내를 따른다.
- 문서: `python3 scripts/check_docs.py`

## 코드와 문서
- 파일 찾기: `v0.3/data/files_index.md` 를 grep (통째로 읽지 않음). 파일·폴더 설명의 원본은 docstring.
- 영역별 규칙은 `.claude/rules/` 에 있고, 해당 파일을 다룰 때 올라온다.
- 작업 목록은 콘솔(별도 저장소)에 있고 이 저장소에 목록 파일을 두지 않는다. 작업 설명의 `P7/` 는 `v0.3/data/phase-7-ui-renewal/`.

| 필요할 때만 읽는 것 | 위치 |
|---|---|
| v2 화면 설계 | `v0.3/data/phase-7-ui-renewal/design-2026-10/README.md` |
| 설계 결정(새 결정도 여기) | `v0.3/data/decisions.md` |
| 스키마·레이어 | `v0.3/data/architecture.md` |
| 지표 | `v0.3/data/metric_dictionary.md`, 계산식 원본 `v0.2/.ai/metrics.md` |

## 작업 방식
- 세션을 시작할 때 파일을 미리 읽지 않는다. 문서는 필요한 부분만 읽는다.
- 임시방편보다 근본 해결책을 제안한다. 설명은 핵심만.
