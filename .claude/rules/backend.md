---
paths:
  - "src/**"
  - "tests/**"
---
# 백엔드 (src, tests)

- 구성: `api`(v2 JSON `/api/v1`), `web`(Flask 셸·남은 v1 라우트), `services`, `sync`, `metrics`, `training`, `ai`·`ai_worker`, `auth`, `ops`
- 테스트: `~/.venvs/runpulse/bin/python -m pytest tests/<파일>` (콘솔 폴더에서는 `.venv/bin/python`)
- 쓰기 요청(POST/PUT/PATCH/DELETE)을 보내는 test_client 호출에는 `headers={"Origin": "http://localhost"}` (conftest 가 Origin 관문을 enforce 로 고정)
- 테스트는 `data/users` 를 읽거나 만들지 않는다. `db_conn` 픽스처나 `tmp_path` 를 쓴다.
- AI 응답 파싱 실패는 규칙 기반으로 폴백한다. 지표 데이터가 없으면 오류 대신 "데이터 수집 중".
- 지표는 `metric_store` 한 곳에 provider 로 구분해 저장하고, 대표값은 `metric_priority` 가 정한다.
- 스키마를 바꾸면 `db_setup.py` 의 `SCHEMA_VERSION` 과 `db_schema_v<N>.py`, ADR 을 함께 갱신한다.
- v1 에서 유지하는 경로: Strava OAuth `/connect/strava/*`, `/training/export.ics`, `/api/garmin/local-sync`
- 동기화 CLI: `python3 src/sync.py --source all --days 7`
