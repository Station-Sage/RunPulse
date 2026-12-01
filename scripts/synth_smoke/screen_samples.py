"""화면 주소의 동적 구간(`[param]`)에 넣는 샘플 값 — 콘솔 저장소의 화면 점검기가 대상 커밋에서 읽는다.

`SQL`: {(라우트 접두어, 파라미터): 합성 DB 에서 값 1개를 고르는 조회}. 가장 긴 접두어의 것을 쓴다.
`DEFAULTS`: {파라미터: 조회가 없거나 결과가 없을 때의 값}.
화면에 새 `[param]` 을 만들거나 합성 DB 가 쓰는 테이블을 바꾸면 여기도 고친다(`tests/test_screen_samples.py`).
조회는 running.db 한 연결로 한다 — 대화 표(coach 파일)의 `threadId` 는 기본값(합성 첫 스레드 1)을 쓴다.
"""
from __future__ import annotations

import time

SQL = {
    ("/library/shoes", "id"): "SELECT id FROM user_shoes LIMIT 1",
    ("/coach/plan", "id"): "SELECT DISTINCT COALESCE(goal_id, 1) FROM planned_workouts LIMIT 1",
    ("/library", "id"): "SELECT id FROM activity_summaries ORDER BY start_time DESC LIMIT 1",
    ("", "date"): "SELECT date FROM daily_wellness ORDER BY date DESC LIMIT 1",
}
DEFAULTS = {"id": "1", "threadId": "1", "date": time.strftime("%Y-%m-%d"), "provider": "garmin",
            "group": "garmin-strava", "slug": "cirs", "period": "week", "ym": time.strftime("%Y-%m")}
