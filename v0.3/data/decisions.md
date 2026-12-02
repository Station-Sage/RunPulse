# Architecture Decision Records (ADR)

## ADR-001: weather_cache UNIQUE 제약에서 ROUND() 제거
- **날짜**: 2026-04-03
- **맥락**: SQLite는 PRIMARY KEY / UNIQUE 제약조건에 표현식(함수 호출)을 허용하지 않음
- **결정**: UNIQUE(date, hour, latitude, longitude, source)로 단순화하고, 좌표 반올림은 INSERT 전 Python에서 수행
- **결과**: 모든 SQLite 버전에서 호환, 정밀도 관리를 애플리케이션 레이어로 이동

## ADR-002: 동적 인덱스 생성 (_safe_create_indexes)
- **날짜**: 2026-04-03
- **맥락**: v0.2 실 DB에 gear_id, source 등 신규 컬럼이 없어 정적 CREATE INDEX가 실패
- **결정**: PRAGMA table_info로 컬럼 존재 여부 확인 후 조건부 인덱스 생성
- **결과**: v0.2 → v0.3 무중단 마이그레이션 가능, 기존 데이터 보존

## ADR-003: metric_store UNIQUE 키 설계
- **날짜**: 2026-04-03
- **맥락**: 동일 메트릭에 대해 여러 provider가 값을 제공할 수 있음
- **결정**: UNIQUE(scope_type, scope_id, metric_name, provider) — provider별 하나의 값만 저장
- **결과**: 다중 소스 비교 가능, is_primary 플래그로 UI 표시값 결정

## ADR-004: SyncResult dataclass로 sync 결과 표준화
- **날짜**: 2026-04-03
- **맥락**: 각 소스 sync 함수가 서로 다른 형식으로 결과를 반환하여 orchestrator에서 통합 처리 어려움
- **결정**: SyncResult dataclass에 status, counts, errors, retry_after를 통합. merge()로 여러 결과 합산. to_sync_job_dict()로 DB 기록 표준화
- **결과**: orchestrator가 소스에 관계없이 동일한 인터페이스로 결과 처리

## ADR-005: payload_hash 기반 변경 감지로 skip-unchanged 구현
- **날짜**: 2026-04-03
- **맥락**: 매번 전체 payload를 DB에 쓰면 불필요한 I/O와 재처리 발생
- **결정**: raw_store.upsert_raw_payload()가 JSON 정렬 후 SHA-256 해시 비교. 해시 동일하면 False 반환 → 하위 처리 skip
- **결과**: 반복 sync 시 변경 없는 데이터 skip, DB 쓰기 최소화

## ADR-006: Strava start_date_local 우선 사용
- **날짜**: 2026-04-03
- **맥락**: Strava API가 start_date(UTC)와 start_date_local 둘 다 반환. extractor가 start_date만 사용하여 다른 소스와 시간대 불일치, dedup 매칭 실패
- **결정**: start_date_local 우선, start_date fallback
- **결과**: cross-source dedup 시간 비교 정확도 향상

## ADR-007: ranges 형식 [low, high] 리스트 통일
- **날짜**: 2026-04-03
- **맥락**: 설계서(보강 #7)는 ranges를 [low, high] 리스트로 정의했으나, 포팅 메트릭이 단일 숫자로 구현됨
- **결정**: 전체 32개 calculator의 ranges를 [low, high] 리스트 형식으로 통일
- **결과**: UI에서 범위 시각화(게이지, 색상 바) 구현 시 일관된 데이터 구조 보장

## ADR-008: category 체계 — 소스 vs RunPulse 분리
- **날짜**: 2026-04-03
- **맥락**: metric_registry의 소스 메트릭은 training_load, efficiency 등 일반 카테고리, RunPulse calculator는 rp_ 접두사 사용
- **결정**: 의도적 분리 유지. 소스 메트릭(garmin/strava/intervals)은 도메인별 카테고리, RunPulse 메트릭은 rp_ 접두사
- **결과**: UI에서 소스별/RunPulse별 필터링 가능, 이름 충돌 방지

## ADR-010: Garmin 동기화 방식 — 로컬 토큰 발급 + CF Service Token + VPS 데이터 sync (A안)
- **날짜**: 2026-04-25
- **맥락**: VPS(AWS) IP가 Garmin `diauth.garmin.com`에 의해 차단됨. 토큰 갱신 불가 → 1시간 이상 sync 또는 자동 sync 불가. 상세 조사: `v0.3/sync/MIGRATION-01-01-IP-BLOCK-RESEARCH.md`
- **결정**: 로컬 기기(Windows/Termux)에서 토큰 발급 → CF Service Token 인증으로 VPS API 호출 → VPS에서 bg_sync 실행
- **CF 우회 방식**: `X-Garmin-Sync-Key`(커스텀 API 키) 방식 기각 — CF Zero Trust가 앞단에서 차단. CF Service Token(`CF-Access-Client-Id` + `CF-Access-Client-Secret` 헤더)으로 정식 우회.
- **포기한 것**: 전체기간 sync, 백그라운드 자동 sync
- **보류**: B안(SSH 역방향 터널) — BACKLOG 등록 / C안(공식 Garmin API) — LATER 등록
- **결과**: 개인 용도 incremental sync(~30일) 범위에서는 동작. 사용자가 매 sync마다 로컬 스크립트 실행 필요.
- **토큰 경로 구현**: `_tokenstore_path()`는 `~/.garminconnect` 대신 프로젝트 로컬 경로를 사용.
  - `user_id` 없음: `{PROJECT_ROOT}/.garminconnect`
  - `user_id` 있음: `data/users/{user_id}/.garminconnect`
  - `tokenstore` 명시: 그 경로 그대로 사용 (존재 여부 무관)

## ADR-011: AI 캐시 무효화 — 데이터 핑거프린트 기반 (2026-05-08)
- **날짜**: 2026-05-08
- **맥락**: `_is_fresh()`가 sync job 실행 여부로 캐시 유효성을 판단 → sync 직후 대시보드 접속마다 Gemini API 재호출 → 429 rate limit 발생. 시간 기반(오전/오후/저녁) 자동 갱신도 불필요한 API 호출 유발.
- **결정**: 캐시 무효화를 의미 있는 데이터 변화에만 한정. 저장 시점의 데이터 상태(`MAX(activity_summaries.id) | MAX(daily_wellness.date) | today`)를 `data_fingerprint`로 캐시에 함께 저장. 조회 시 현재 상태와 비교하여 불일치하면 stale 처리.
- **무효화 조건**: (1) 신규 활동 추가, (2) 신규 웰니스 레코드, (3) 날짜 변경, (4) TTL 8h 초과, (5) 사용자 명시적 refresh(`?refresh_ai=1`)
- **제거**: sync job 완료 후 캐시 전체 삭제하던 `invalidate_after_sync()` 함수 제거.
- **결과**: sync가 실행돼도 실제 새 데이터가 없으면 캐시 재사용 → Gemini API 호출 최소화.
- **검증**: `grep -n "invalidate_after_sync" src/` → 0건

## ADR-009: Calculator 데이터 접근 정책 — CalcContext API 전용
- **날짜**: 2026-04-04
- **맥락**: MetricCalculator 내부에서 `ctx.conn.execute()`로 raw SQL을 직접 실행하면, 스키마 변경 시 모든 calculator를 수정해야 하고, MockCalcContext로 단위 테스트가 불가능하며, A/B 테스트 시 입력 데이터를 통제할 수 없음. 메트릭 공식은 지속적으로 변경·확장될 예정이므로 calculator의 순수 함수화가 필수.
- **결정**: Calculator는 반드시 CalcContext API(13개 메서드)만 사용하여 데이터에 접근. `ctx.conn.execute()` 직접 호출 금지. 필요한 쿼리 패턴이 없으면 CalcContext에 새 API를 추가.
- **적용 범위**:
  - Level 1 (필수): 단일 scope metric/wellness → `get_metric()`, `get_wellness()` 등
  - Level 2 (필수): 히스토리 조회 → `get_daily_metric_series()`, `get_activities_in_range()`, `get_activity_metric_series()`, `get_wellness_series()`
- **신규 API (이 정책을 위해 추가됨)**:
  - `get_activity_metric_series(name, days, activity_type?, include_json?)` — activity-scope metric 시계열 + activity_type 필터
  - `get_wellness_series(days, fields?)` — daily_wellness 히스토리
  - `get_activity_metric_text(activity_id, name)` — activity-scope text_value 조회
- **결과**: 32개 calculator 전부 CalcContext API 전용으로 전환 완료. `src/metrics/*.py` 내 `ctx.conn.execute` 잔여 0건. Calculator가 순수 함수로 동작하여 Mock 테스트, A/B 테스트, 스키마 변경 시 영향 최소화.
- **검증**: `grep -rc "ctx.conn.execute" src/metrics/*.py` → 0

## ADR-012: daily_wellness merge 정책 — Garmin은 최신 non-null로 갱신 (2026-09-21)
- **날짜**: 2026-09-21
- **맥락**: `upsert_daily_wellness()`가 "기존 NULL인 필드만 채움"이라 하루 중 첫 동기화 값이 고정됨. Garmin은 하루에 여러 번 동기화되어 첫 값이 부분 하루치(걸음수 9, 활동칼로리 0, 스트레스 14, RHR 46)로 굳고, 이후 최종값(34,818보, 1,622kcal, 42, RHR 42)이 반영되지 않았음. 재처리(`reprocess`)도 같은 함수를 써서 교정 불가. 함께 발견: Garmin extractor가 실제 payload 구조(`dailySleepDTO`, `baseline.*`, `data[0].bodyBatteryValuesArray`)와 달라 수면/바디배터리/HRV baseline이 NULL이었음(2026-05-08 Intervals 동기화 종료 이후).
- **결정**: `upsert_daily_wellness(..., overwrite=False)` 옵션 추가. Garmin 경로(`garmin_wellness_sync`, `reprocess`의 garmin 소스)는 `overwrite=True`로 새 non-null 값이 기존 값을 갱신. 기본값(Intervals 등)은 기존대로 NULL만 채움. 새 값이 NULL이면 기존 값을 유지.
- **`resting_hr` 출처**: `wellness_user_summary.restingHeartRate`(일 최종값) 우선, 없으면 `wellness_sleep.restingHeartRate`. `hrvSummary.restingHeartRate`는 실제 payload에 없음. `hrv_last_night`는 `lastNightAvg`만 사용(`lastNight5MinHigh` fallback 제거).
- **저장 위치**: 컬럼 추가 없이 metric_store 사용. 신규 metric: `hrv_5min_high`, `min_respiration_sleep`, `sleep_avg_hr`, `sleep_body_battery_change`, `skin_temp_deviation`. 실제 payload에 없는 `sleep_deep_score`/`sleep_rem_score`/`sleep_recovery_score`는 제거.
- **결과**: source_payloads에서 API 호출 없이 재구축 가능(`reprocess_all(conn, source="garmin")`).
- **검증**: `tests/test_garmin_extractor.py`, `tests/test_garmin_wellness_sync.py::test_resync_updates_partial_day_values`, `tests/test_reprocess.py::test_garmin_reprocess_corrects_stale_partial_day_row`

## ADR-013: 활동 데이터 품질 가드 — 저장 진입점에서 미측정/글리치 값을 NULL 처리 (2026-09-21)
- **날짜**: 2026-09-21
- **맥락**: 실DB 범위 검증 13건 실패. 원인은 (1) Garmin이 센서 미측정을 0(심박)·-1(스트레스)로 반환, (2) GPS 글리치 최대속도(30~103 m/s), (3) 2023-10~2025-05 Garmin 러닝 케이던스가 양발 합산으로 약 2배(300~420 spm), (4) ACWR이 CTL 극소 구간에서 5를 초과, (5) 검증 기준이 소스 2종·러닝 전용·`%` 단위 가정으로 낡음.
- **결정**: `sanitize_activity_core()`(`src/sync/_helpers.py`)를 `save_activity_core()` 진입점에 적용해 모든 소스에 공통으로 avg/max HR 0 → NULL, `max_speed_ms` > 30 → NULL. 소스 고유 문제인 케이던스는 Garmin extractor의 `_running_cadence()`에서 250 spm 초과 시 절반으로 정규화(요약·랩). Garmin `avgStressLevel` < 0 → 저장 안 함. ACWR은 계산기 `ranges` 상한과 같은 5.0으로 캡(RTTI 200 캡과 동일 패턴).
- **포기한 것**: 원본 payload 자체 수정(원본은 그대로 보존, 정규화는 파생 컬럼에만 적용).
- **검증 기준 조정**: pace 상한 900 → 1800 s/km(걷기 수준 러닝 존재), group 내 source 수는 DB의 전체 source 수 이하, stride는 러닝/걷기 활동만, rtti 0~200, aerobic_decoupling_rp -50~100.
- **결과**: 기존 행 정정(HR 0 92행, stress 1행, cadence 66행, max_speed 3행, ACWR 3행) 후 `test_integration_realdb` 전부 통과.
- **검증**: `tests/test_activity_core_sanitize.py`, `tests/test_garmin_extractor.py::TestGarminDataQualityGuards`, `tests/test_integration_realdb.py`
- **정정 (2026-09-21, ADR-014)**: ACWR 5.39와 RTTI 200의 실제 원인은 '데이터 시작 / 휴식 후 복귀'가 아니라 TRIMP 미계산으로 CTL이 0에 수렴한 것이었다. 백필 후 최근 구간은 ACWR 0.87~1.56, RTTI 87~156으로 정상화됐고 남은 극단값은 백필 경계(2025-05, 2025-09)의 EMA warm-up 구간뿐이다. 캡 자체는 0 division 방어 가드로 유지한다.

## ADR-014: 메트릭 계산 순서 — 활동 → primary 확정 → prefetch → 일별 (2026-09-21)
- **날짜**: 2026-09-21
- **맥락**: CTL/ATL/TSB가 2026-09-05 이후 생성되지 않았고, 그 전에도 값이 0에 수렴해 무의미했다(2026-09-05 CTL 0.4 / ATL 0.0). 원인은 동기화 경로가 쓰는 `run_for_date_range` → `compute_for_dates`가 `run_daily_metrics`만 호출해 **활동별 TRIMP를 계산하지 않은 것**. PMC는 TRIMP 합계를 입력으로 쓰므로 마지막 TRIMP(2026-07-18) + 윈도우 49일 = 2026-09-05를 끝으로 빈 결과를 반환했다. `run_for_date`(대시보드 단일 날짜 경로)만 활동+일별을 함께 계산하고 있었다.
- **결정**: `_compute_activity_metrics_for_dates()`를 추가하고 `compute_for_dates`·`_recompute_dates`가 **활동 계산 → scope별 primary 확정 → prefetch → 일별** 순서로 실행한다. bg_sync와 sync.py는 모두 `run_for_date_range`를 거치므로 호출부 변경 없이 해결된다.
- **함정 (반드시 유지)**: `_prefetch_daily_trimp_sums()`는 `is_primary = 1`인 행만 읽고 루프 **이전에** 한 번만 실행된다. 활동 메트릭을 prefetch 이후나 루프 안에서 계산하면 맵이 낡아 PMC가 부하 0을 읽고 CTL이 아예 생성되지 않는다. `resolve_for_scope()`로 primary까지 확정한 뒤 prefetch해야 한다. 회귀 테스트가 이 순서를 검증한다.
- **함께 수정**: `recompute_recent`/`recompute_all`도 같은 순서 결함이 있어 `_recompute_dates()`로 통합. `recompute_all`에 UI(`views_settings_metrics.py`)가 이미 넘기던 `on_progress` 파라미터 추가(기존에는 TypeError). 활동 id를 들고 다니지 않는 `SyncResult` 때문에 연결 불가능했고 이제 중복이 된 `src/sync/integration.py` 삭제.
- **결과**: 2025-09-01~2026-09-21 백필 후 2026-09-21 기준 CTL 75.0 / ATL 92.4 / TSB -17.4 / ACWR 1.23. 일별 runpulse 메트릭 24종 중 23종이 당일까지 채워짐(`di`는 스트림 의존이라 별도 이슈).
- **검증**: `tests/test_round2.py::TestComputeForDatesRunsActivityMetrics`, `::TestRecomputeAll`

## ADR-015: Garmin 랩은 /splits 엔드포인트, 스트림은 증분 동기화에서만 기본 수집 (2026-09-21)
- **날짜**: 2026-09-21
- **맥락**: `activity_laps`가 전 기간 0건이었다(기존 훈련 로그의 세트 분석은 Tredict 출처). `get_activity()`(activity detail) 응답에는 `lapDTOs`가 없고 타입별 집계인 `splitSummaries` 4개만 있어 `extract_activity_laps(detail)`이 항상 빈 리스트를 반환했다. `activity_streams`도 2026-06-23 이후 0건인데, bg_sync가 쓰는 `sync_activities` 래퍼가 `include_streams`를 전달하지 않아 항상 False였다. 그 결과 스트림 의존 calculator인 `di`가 2025-08-31 이후 조용히 빈 결과를 반환했다.
- **결정(랩)**: `get_activity_splits()`(`/splits`)를 별도 호출해 `activity_splits` entity_type으로 저장하고 랩은 이 payload에서 추출한다. 실제 응답 확인 결과 `{"activityId", "lapDTOs"[], "eventDTOs"[]}` 구조이며, **랩 필드명이 activity summary와 다르다**: `averageRunCadence`(≠ `averageRunningCadenceInStepsPerMinute`), `averagePower`(≠ `avgPower`), `intensityType`(≠ `lapTrigger`). 확인하지 않고 기존 필드명을 재사용했다면 랩이 저장돼도 케이던스·파워가 전부 NULL이 됐을 것이다.
- **결정(skip 조건)**: 기존 `summary + detail` 존재 시 skip을 `summary + detail + splits`로 확장. detail만 있던 기존 활동도 다음 동기화에서 랩을 보충한다. `/splits`는 랩이 없어도 `activityId`를 담은 dict를 반환하므로 재조회 루프는 생기지 않는다.
- **결정(스트림)**: `sync_activities` 래퍼의 `include_streams` 기본값을 True로 두되 **증분 경로(bg_sync/auto-sync, `src/sync.py`)에만 적용**한다. 활동당 API 1회와 약 2,000행이 추가되므로(월 15건 기준 약 30,000행·2 MB) 증분에서는 수용 가능하지만, 1,400건 규모 초기 적재에서는 약 280만 행이 된다. `sync_cli`는 `garmin_activity_sync.sync`를 직접 호출하며 `--streams` 옵션으로 별도 제어하므로 대량 적재는 영향받지 않는다.
- **결과**: 활동당 Garmin API 호출이 1회(detail)에서 3회(detail + splits + streams)로 늘어난다. rate limiter와 429 백오프가 기존대로 적용된다. 과거 활동의 랩·스트림 보충은 해당 기간 date-range 동기화가 필요하다.
- **검증**: `tests/test_garmin_activity_sync.py::TestGarminLaps`

## ADR-016: AI/MCP 도구 응답 — columnar 압축, 주별 롤업, 읽기 전용 stdio MCP (2026-09-21)
- **날짜**: 2026-09-21
- **맥락**: MCP는 호출마다 응답이 컨텍스트에 쌓인다. 실측 시 활동 목록 1년치가 21.9KB(≈7,300 tok), 웰니스 30일이 3.9KB였고 대부분이 행마다 반복되는 키와 `6.333333333333333` 같은 자릿수였다. 또한 "최근 블록 어땠어" 한 질문에 활동 목록·피트니스·분류를 3~4회 호출해야 했다.
- **결정(형식)**: 목록형 응답은 `{"fields":[...],"rows":[[...]]}`로 통일(`src/ai/tool_format.py`). 전 행 NULL 컬럼은 헤더째 제거, 값은 필요한 자릿수로 반올림(`84.0`→`84`), JSON은 공백 없는 separators. 랩 도구도 같은 형식(`laps`→`rows`).
- **결정(롤업)**: 기간이 62일을 넘으면 일별 대신 주별로 자동 집계(`granularity=auto`). `day`를 명시해도 180일 초과는 주별로 전환하고 `note`로 알린다 — 응답 크기에 상한을 두는 것이 목적. 주 시작은 **일요일** 기본(마라톤 플랜 주차가 일요일 시작), `week_start:"mon"`으로 변경 가능. 주별 페이스는 총시간/총거리, 심박은 시간 가중 평균(평균의 평균은 짧은 조깅에 왜곡됨). 활동이 없던 주도 `runs=0` 행으로 채운다(훈련 단절이 표에서 사라지지 않도록).
- **결정(요약 도구)**: `get_training_summary`를 신설해 주별 볼륨 + 주말 CTL/ATL/TSB + 대회·퀄리티 세션(id 포함)을 1회로 제공. 분류기가 `easy`로 두는 크루즈·짧은 인터벌은 ACTIVE 랩이 있으면 `notable`에 포함하고 `sets` 컬럼으로 표시한다.
- **결정(MCP)**: (1) 유저 DB는 `RUNPULSE_USER_ID` 필수 — 기존에는 활동 0건인 `default` DB를 하드코딩해 조용히 빈 결과를 돌려줬다. (2) DB는 `mode=ro`로 연다. (3) stdio 프레임을 MCP 사양대로 줄바꿈 구분 JSON으로 수정(기존은 LSP식 Content-Length 헤더). (4) 호출 레시피를 `tool_guide.USAGE_GUIDE`로 두고 initialize `instructions`로 전달, 상세는 `.claude/skills/runpulse-data/SKILL.md`. 원격(HTTP) 노출은 범위 밖 → BACKLOG `MCP-REMOTE`.
- **부수 수정**: `workout_type_classified`는 `text_value`에 저장되는데 도구가 `numeric_value`를 읽어 `get_activity.workout_type`이 한 번도 나오지 않았고 `get_race_history`는 이름 키워드로만 매칭됐다.
- **결과**: 활동 목록 1년 ≈7,300→780 tok, 웰니스 30일 ≈1,300→380, 피트니스 30일 ≈830→330. 도구 선언은 ≈1,470→1,580 tok(도구 1개 추가, 기간 도구 4개에 `granularity` 추가 후 설명 축약). 응답 형태가 바뀌었으므로 소비자는 `fields` 헤더를 읽어야 한다 — 앱 내 AI 채팅(`chat_engine_providers`)은 LLM이 직접 읽으므로 코드 변경 없음.
- **검증**: `tests/test_ai_tool_format.py`, `test_ai_tools_compact.py`, `test_ai_tool_guide.py`(선언 5,000자·가이드 1,400자 상한, 스킬/가이드가 실제 도구명과 일치), `test_mcp_server.py`

## ADR-017: 활동 컨텍스트 Coach — 스레드 context + 활동 요약 프롬프트 주입 (2026-10-02)
- **맥락**: Library 활동 상세의 "코치에게 묻기"가 일반 `/coach` 링크였다. 설계(20-library-activities)는 활동 근거 카드와 유형별 추천 질문이 붙은 새 대화를 요구한다.
- **결정**: (1) `chat_threads.context_kind/ref`(기존 컬럼)에 `activity/{id}`를 저장하고 `get_thread`가 노출한다. (2) 근거 값·추천 질문은 `/coach/activity-context`가 서버에서 계산한다(프론트 계산 금지). (3) LLM 자유 입력 프롬프트에만 활동 한 줄 요약을 prepend하고 칩 프롬프트·규칙 폴백은 변경하지 않는다. (4) 새 route `/coach/new?activity=`, 스레드 ← 는 활동으로 복귀.
- **검증**: `tests/test_coach_activity_context.py`, `tests/test_api_coach.py`, `frontend/tests/activityEvidence.test.mjs`.


## ADR-018: 메트릭 표시 이름 SSOT — src/utils/metric_labels.py (2026-10-03)
- **맥락**: Library 메트릭 브라우저가 한글명을 프론트 하드코딩(`LABELS`)과 registry `description` 폴백으로 얻어 영문 제목·"(parent: …)" 노출·화면별 불일치가 있었다. "한글명이 없는 지표가 사라지는가?"를 검토한 결과 이름은 노출 필터가 아니며(필터는 scope=daily·기준일 값 존재·`(parent:` 구성요소 숨김뿐), 지표가 안 보이는 실제 원인은 기준일 `MAX(scope_id)` 선택과 wellness 저장 12개 지표 미노출이다(별도 BUG 후보, 사용자 지시 필요).
- **결정**: (1) `METRIC_LABELS: dict[slug, MetricLabel(name_ko, abbr)]`를 registry canonical name 키로 둔다. API(list/trend/explain)와 사전 문서는 여기서 파생한다. (2) 일별 84개는 명시 등록을 테스트로 강제하고, 그 외 scope는 `label_for` 폴백(description에서 `(parent:)` 제거 → canonical name)을 쓴다. 폴백은 노출 필터로 쓰지 않는다. (3) 계산기 `display_name`은 알고리즘 이름일 뿐 화면 표시에 쓰지 않는다. (4) CIRS는 "부상 위험", CRS는 "복합 준비도"(UTRS "훈련 준비도"와 충돌 회피).
- **기각**: `MetricDef` 필드 추가(registry 522줄 비대), 계산기 `display_name`(daily 84개 중 37개만 커버, 계산기 1:다 지표), DB 테이블.
- **검증**: `tests/test_metric_labels.py`, `tests/test_metrics_browser_service.py::test_label_registry_does_not_affect_which_metrics_are_listed`

## ADR-019: 메트릭 브라우저 8분류(의도 기준) — src/services/metric_browse_groups.py (2026-10-04)
- **맥락**: 백엔드 `_CATEGORY_LABELS` 16개(레지스트리 category)는 사용자의 "무엇을 보러 왔나"와 맞지 않고 구성요소 지표가 섞여 노출됐다. 설계 `DESIGN-S4S5-IMPL.md` §3.
- **결정**: (1) slug→(group, tier) 매핑을 `metric_browse_groups._SPEC`에 둔다(today/load/race/ability/sleep/vitals/hr_ref/env). 레지스트리 category와 별개 개념이며 `SEMANTIC_GROUPS`와도 다르다. (2) tier hidden(구성요소)은 목록에서 제외, 미등록 slug는 (other, detail). (3) 그룹 내 정렬은 salience: 최신 → 경고 등급(poor/caution) → |z|(d−28..d−1, n<7이면 null) → primary → registry 순. (4) 전체 보기는 섹션당 4카드(환경·심박 기준값 2), "모두 보기 ›"로 카테고리 필터 전환. 모바일 카드 높이 축소로 390px 스크롤 ≈2,560px. (5) 레거시 `?category=`는 `normalizeCategory`로 매핑. 열린 결정 기본값: 체중·걸음·칼로리는 vitals, BB는 "최고" 라벨, headline 추가.
- **검증**: `tests/test_metric_browse_groups.py`, `tests/test_metrics_browser_service.py`, `frontend/tests/metricGroups.test.mjs`, Playwright `pw/metric_groups.mjs`(실DB 사본).

## ADR-020: 웰니스 일 상세 /:date — 서버 등급·z 근거 규칙 (2026-10-04)
- **맥락**: 웰니스 화면이 날짜별 URL이 없고, 프론트가 임계값을 들고 "좋음/나쁨"을 판단할 위험이 있었다.
- **결정**: (1) `/library/wellness/:date`가 정본이고 `/library/wellness`·`?date=`는 redirect. 잘못된 형식은 400, 미래는 오늘로 보정. (2) 등급은 `metrics.bands.grade` SSOT, 프론트 임계값 상수 없음. (3) 기준선 창은 당일 제외(HRV·안정 심박 p25/p75=28일, 평균=7일, 수면 평균=30일), 표본 n<7이면 키 생략("기준선 수집 중 n/7"). (4) 헤드라인 근거는 28일 평균·표준편차 z 기준 |z|≥0.5 중 상위 2개(`wellness_day.Z_MIN`). (5) 날짜 이동은 history replace. (6) 30일 추세는 비동기 스트리밍.
- **검증**: `tests/test_wellness_day.py`, `tests/test_api_library.py`, `frontend/tests/wellnessDay.test.mjs`, Playwright `pw/s5_wellness.mjs`(실 DB 사본).

## ADR-021: 소스 비교 매트릭스 — 서버 행 정의·쌍 요약, 척도 비교(scale) 분리 (2026-10-05)
- **맥락**: `/library/providers`가 "같은 의미의 지표를 소스끼리 비교"한다는 기준 없이 값을 나열했고, 정의가 다른 지표(훈련 부하 AU·VO2max/VDOT)를 %로 비교해 오해를 만들 수 있었다.
- **결정**: (1) 행 정의 SSOT는 `src/utils/provider_matrix_rows.py`(8행; kind=pair_activity|pair_daily|profile|definition, compare=same|scale). 활동 상세 탭의 `SEMANTIC_GROUPS`와 분리한다. (2) 임계값(차이 15%, 표본 n<3 "표본 부족", 30일 stale, IQR×1.5 이상치)은 서버에만 둔다(`provider_matrix_collect.py`). (3) `same`은 중앙값 % 차이, `scale`은 비율 ×r로 보여 주고 경고하지 않는다. (4) 쌍 상세 `/library/providers/:group`(`group`=행 key)은 점도표+활동 목록, 이상치는 속 빈 점. (5) 메트릭 상세는 `compare_group`이 있으면 "소스 비교" 링크를 노출한다. (6) 기간은 `?days=`(4주 기본은 생략), chip은 history replace.
- **확정(U17a)**: §8-1 훈련 부하 scale ×r·경고 없음, §8-2 EF definition 행, §8-3 단일 소스 행 접힘 목록, §8-4 U9 `SEMANTIC_GROUPS`의 `("training_load_score","intervals")`→`("training_load","intervals")`.
- **검증**: `tests/test_provider_matrix_service.py`, `tests/test_api_library.py`, `frontend/tests/providerMatrix.test.mjs`, Playwright `pw/s6_providers.mjs`(실 DB 사본, 에러 없음).

## ADR-022: 활동 피드백(RPE·통증·메모)과 동기화 작업 원장 v2 (2026-10-05)
- **맥락**: 활동 주관 데이터 저장소가 없었고, 소스 403/401이 원장에 `completed`로 남아 사용자에게 오류가 보이지 않았다.
- **결정**: (1) running.db v25에 `activity_feedback(activity_id PK, rpe, pain_sites, note …)` 추가, 통증 부위 슬러그는 서비스 상수 `PAIN_SITES`. (2) 원장 SSOT는 `sync_jobs.db`, running.db `sync_jobs`는 동결. `error_code`·`http_status`·`source_path(manual|bg|auto|cli)` 열을 연결 시 멱등 추가하고 상태 `failed`를 신설. (3) 오류 코드 SSOT는 `src/sync/sync_errors.py`, 소스 전체 실패는 `SyncSourceError`로 올려 모든 경로가 `failed`로 기록. (4) 원장 쓰기는 `src/sync/ledger.py`와 bg_sync만 한다. (5) 과거 행은 소급 수정하지 않고 문자열 규칙을 폴백으로 둔다. (6) 상태명은 error-auth / error-access / error-upstream.
- **검증**: `tests/test_activity_feedback_service.py`, `tests/test_api_activity_feedback.py`, `tests/test_sync_errors.py`, `tests/test_strava_403_ledger.py`, `tests/test_sync_ledger_paths.py`, `tests/test_sync_jobs_schema.py`, `tests/test_sync_state_service.py`.

## ADR-023: 사용자 UI 설정 저장소 — DB(사용자) / config(운영자) 분리 (2026-10-05)
- **맥락**: v1/v2 UI 기본값 선택을 기기·사용자 단위로 저장하고, 운영자가 재배포 없이 전역 롤백할 수단이 필요하다.
- **결정**: running.db v25 `user_settings(key PK, value_json, updated_at)`에 화이트리스트 키(`ui_default`: v1|v2)만 저장한다. 해석 순서는 사용자 값 → `config.json`의 `ui_default_global` → `v1`. API는 `GET/PATCH /api/v1/me/preferences`. `/` 분기 연결은 G0 작업.
- **검증**: `tests/test_user_settings_service.py`.

## ADR-024: 심박 결측 러닝의 TRIMP 추정 (2026-10-07)
- 배경: 2023-10~2025-02는 러닝 대부분에 avg_hr가 없어 TRIMP가 비고 CTL이 과소 계산됨(DATA-CTL-WARMUP).
- 결정: `TRIMPEstCalculator`(name=`trimp_est`, produces=`trimp`, provider=`runpulse:rule_trimp_est`, 우선순위 30). 시기가 가까운 심박 보유 러닝 ≤60건(≥8건)으로 `avg_hr = a + b·speed` 회귀 → 추정 심박을 측정 TRIMP와 같은 Banister 식에 투입. 기울기 ≤0이면 평균 심박, 표본 부족이면 결과 없음. confidence 0.4/0.25.
- 이중 계산 방지: 측정 TRIMP(formula_v1, 우선순위 20)가 있으면 항상 그쪽이 primary. PMC·합산 소비자는 `trimp is_primary=1`만 보므로 변경 없음.
- 엔진은 이름 키(`name_to_calc`)로 정렬하므로 calculator `name`은 고유하게 두고 `produces`로 trimp를 지정.
- 한계: 심박 없이 페이스만으로 추정하므로 인터벌·언덕 활동은 과소 추정 가능(낮은 confidence로 표시). 실 DB 재계산은 별도 승인 후 수행.

## ADR-025: 수동 증분 동기화 트리거 `POST /api/v1/data/sync` (2026-10-07)
- 배경: v2 헤더 Pill/SyncPanel이 읽기 전용이라 v1 `/sync`로 이동해야 했음. v1 `/trigger-sync-bg`의 판정 로직은 라우트에 인라인.
- 결정: 판정·시작을 `src/services/sync_trigger_service.py`로 추출해 v1/v2가 공유. 판정 순서 not_connected → disabled → running → cooldown → rate_limited. 응답 202/409/422/429(+Retry-After)/400/503. `api_error(details=)` 추가(하위 호환).
- 동시성: `bg_sync._threads` 키를 `(user_id, service)`로, `start_job`의 생존 검사+등록을 락 안에서 원자화(sentinel).
- D1–D11 추천안과 사유는 `phase-7-ui-renewal/ux-review-2026-09/40-v2-unimplemented/sync-trigger-design.md` §11.
- 한계: `sync_state.json`은 v1 SSE가 원장 단독 기록으로 바뀔 때까지 병행 확인(D6). `bg_sync.py` 520줄 분리는 별도 과제(D8).

## ADR-026: Data 소스 연결/테스트/해제 API (2026-10-07)
- 결정: `POST /data/sources/:p/{connect,test,disconnect}`. 서비스 `data_connect_service`.
  - 키 방식(Intervals·Runalyze): 저장 → 연결 확인 → 실패 시 이전 값 복원(롤백). 응답에 키 값을 싣지 않는다.
  - Strava: client_id/secret이 저장돼 있어야 하며, 기존 OAuth(`/connect/strava/oauth-start`)로 `redirect_url`을 돌려준다.
  - Garmin: v2에서는 미지원(이메일/비밀번호 토큰스토어 흐름) → 기존 `/connect/garmin` 링크 안내.
  - 해제: 자격 증명만 지운다(`keep_data:true` 필수). 데이터 삭제 해제는 400.
- OAuth `return_to`: 허용목록(`/v2/data/sources/`, `/v2/welcome`)만 통과, `state` 파라미터로 전달해 콜백에서 재검증(오픈 리다이렉트 방지).
- 사유: 데이터 삭제 해제는 소스별 cascade 삭제 헬퍼가 없어 위험이 커서 보류(후속). Garmin은 인증 흐름 재작성이 별도 작업.

## ADR-027: 러너 기준값 저장 키와 단일 읽기 진입점 (2026-10-08)
- 결정: 기준값은 `config.profile.overrides`(직접 입력)와 `config.profile.source_choice`(self|device|manual)에 저장하고, 존·플랜 엔진은 `profile_service.effective_value()`만 읽는다. 옛 키(`user.max_hr`, `threshold_pace_sec_km`/`threshold_pace`, `weekly_distance_target`)는 직접 입력으로 취급하는 폴백.
- 사유: 같은 값이 키 이름 3종으로 흩어져 있어(`threshold_pace` vs `_sec_km`) 화면별 불일치가 났다. 선택값이 없을 때의 사용값은 직접 입력 → 자체 추정 → 기기 순(사용자가 명시한 값이 가장 우선, 기기 값은 사용자가 고르지 않는 한 보조).
- 한계: conn 없는 호출은 자체·기기 선택을 풀지 못한다(S8b에서 엔진에 conn 전달).

## ADR-028: 재계산 작업은 sync 원장에 `service='recompute'`로 기록 (2026-10-08)
- 결정: 재계산 작업을 새 테이블 없이 `sync_jobs`(작업 원장)에 `service='recompute'`로 저장하고, 전후 비교 결과용 `result_json` 컬럼 1개만 추가한다(ledger 23컬럼). 진행률은 `completed_days/total_days`, 상태는 `pending/running/completed/failed`를 API에서 `queued/running/done/failed`로 변환한다. 동시에 1건만(409 `RECOMPUTE_RUNNING`).
- 사유: 원장에 이미 상태·진행률·재시작 시 stale 정리·사용자별 DB가 있어 별도 테이블은 중복이다. 추천안(원장 재사용)을 택한 이유는 새 스키마·정리 로직을 만들지 않고도 같은 폴링 규약을 쓸 수 있어서다.
- 범위: `from` 범위는 엔진이 `days`만 지원하므로 오늘-from+1일로 환산. 값 변경 미리보기의 영향 일수는 hrmax/lthr/resting_hr 변경일 때만 계산(주간 목표·역치 페이스는 재계산 불필요).
- `planner_rules.get_paces_from_vdot(vdot, config, conn)`이 conn을 받아 threshold_pace의 자체/기기/직접 선택을 반영한다(`generate_weekly_plan` 경로). 롱런 페이스용 `planner_schedule._long_pace_fn`도 VDOT가 없을 때 `load_config()`(요청 사용자)와 conn으로 같은 값을 쓴다. 옛 `GET /recompute-metrics`(부작용 GET)는 새 `POST /data/recompute`로 대체되어 삭제됐다(ADR-045).  v2 UI는 쓰지 않는다.

## ADR-029: 내보내기는 빠른 CSV 스트림 + 아카이브 작업(원장 `service='export'`) (2026-10-08)
- 결정: 활동·웰니스·부하 CSV는 요청 즉시 파일로 응답하고(UTF-8 BOM), 전체 아카이브(zip)만 `sync_jobs`에 `service='export'`로 기록하는 작업으로 만든다. 파일은 `data/users/<uid>/exports/<job>.zip`, 7일 뒤 만료(다운로드 410). 동시 1건(409 `EXPORT_RUNNING`).
- 사유: CSV는 수초 안에 끝나 작업 원장이 불필요하고, 아카이브만 원본 payload 때문에 오래 걸릴 수 있다. 원장 재사용(ADR-028)으로 새 테이블 없이 이력·상태를 얻는다. BOM은 Excel 한글 깨짐 방지.
- 활동 CSV는 매칭 그룹당 1행(소스 우선순위 garmin>strava>intervals>runalyze)에 사람용(h:mm:ss)·기계용(초) 열과 소스별 원값 열을 함께 낸다.
- 가져오기(F-DATA-08)는 후속 슬라이스.

## ADR-030: AI 설정은 config(키·제공자)와 coach_consent(범위)를 한 PATCH로 동기화, 키는 응답에 싣지 않음 (2026-10-08)
- 결정: `GET/PATCH /data/settings/ai`, `POST /data/settings/ai/test`. 제공자·키는 `config["ai"]`에, 메모 제외·폴백은 `coach_consent`에 쓰되 PATCH 한 번에 둘을 맞춘다. 응답은 키 값을 절대 내지 않고 `key_state(set/missing/invalid)`와 마스크(끝 4자리)만 낸다. `invalid`는 저장된 테스트 결과가 아니라 건강 상태의 마지막 401에서 유도한다.
- 사유: 두 저장소가 따로 갱신되면 제공자 변경과 동의 상태가 어긋난다. 별도 테스트 결과 저장은 만료·불일치 관리가 필요해 건강 상태 재사용이 단순하다.
- 범위: 설계서의 `activities_days`·`gps` 스위치는 백엔드에 대응 항목이 없어 만들지 않았다. `scope_catalog()`의 고정 항목은 읽기 전용 고지로, 사용자가 바꿀 수 있는 것은 체크인 메모(`exclude_notes`)뿐이다.
- 외부 AI(프롬프트 복사·MCP 도구 목록) 섹션은 MCP-REMOTE 작업과 함께 후속.


## ADR-031: 가져오기 미리보기는 DB 사본에서 실제 임포터를 돌려 계산, 작업은 원장 `service='import'` (2026-10-08)
- 결정: `POST /data/import/preview`는 업로드를 임시 폴더에 저장하고 `backup()`한 DB 사본에서 실제 임포터를 실행해 신규·중복·보강·오류 수를 센다(본 DB 무변경). `POST /data/import`가 같은 업로드를 본 DB에 적용하며 `sync_jobs`에 `service='import'`로 기록한다(동시 1건, 409 `IMPORT_RUNNING`). 이력은 `GET /data/imports`.
- 사유: 미리보기 전용 계산기를 따로 두면 실제 가져오기와 결과가 어긋난다. 사본 실행은 단일 진실원을 유지한다. 중복은 source_id 스킵 수, 소스 간 병합은 `assign_group_id`(시작 ±60초·거리 ±3%) 그룹 수.
- 동반 수정: v12에서 `activity_summaries`의 `calories`·`export_filename` 컬럼이 빠졌는데 임포터(strava_csv/archive, garmin_csv, intervals_fit, import_history)가 여전히 INSERT해 실패하던 문제를 현재 스키마에 맞춰 정리.
- 후속 수정: 임포터의 `update_changed_fields`/백필 호출이 없는 `distance_km` 컬럼을 넘겨 기존 행 갱신이 무동작이던 것을 `distance_m`(×1000)으로 정리해, 재가져오기 시 바뀐 거리가 반영된다.

## ADR-032: Story는 월·주·블록을 한 서비스에서 조회, 강도 분포는 HR 존 메트릭 합산 (2026-10-08)
- 결정: `GET /library/story/<period>`가 `YYYY-MM`·`YYYY-Www`·`b-<planId>-<phase>`를 받아 `story_service.get_story`로 응답한다. 기간 해석은 `story_period`, 통계는 `story_stats`로 분리. 블록은 활성 플랜이 없으면 400 `INVALID_PERIOD`.
- 강도 분포(Z1-2/Z3/Z4-5)는 활동별 `build_hr_zones`(hr_zones_detail 또는 hr_zone_time_1..5)를 합산한다. 존 데이터가 있는 활동의 시간이 전체의 50% 미만이면 `status="insufficient"`로 비율을 숨긴다.
- CTL 값이 없는 기간은 CTL 칩과 문장을 생략한다(에러 아님).
- 사유: `activity_summaries`에는 존 컬럼이 없고 존 시간은 metric_store에 있어, 기존 읽기 경로를 재사용해야 소스별 차이가 한곳에서 처리된다. 일부 활동만 존이 있을 때 비율을 내면 왜곡된다.

## ADR-033: 캘린더 구독은 토큰 URL 공개 피드, 토큰은 해시 조회 + Fernet 재표시 (2026-10-08)
- 결정: `/feeds/cal/<token>.ics`는 CF Access를 우회하는 공개 경로이며 세션·쿠키를 쓰지 않는다. 토큰은 `rpcal_` + `token_urlsafe(32)`; 조회는 sha256 해시만 쓰고(전역 DB `data/calendar_feeds.db`), 카드에서 다시 보여줄 수 있도록 Fernet `enc:` 암호문을 함께 저장한다(키가 없으면 NULL → "재발급해야 다시 볼 수 있어요"). 관리 API는 `GET/POST(rotate)/DELETE /api/v1/data/calendar-feed`.
- 방어: 토큰당 60/시간, 실패 IP당 20/10분 제한(초과 429), 모든 실패는 동일한 404 + `X-Robots-Tag: noindex`, gunicorn 접근 로그의 토큰 마스킹(`RedactingLogger`).
- 담기는 정보: 날짜·종류·거리, 목표 페이스·심박 존, 인터벌 구성. 메모·AI 설명, 건강 수치, 완료 여부, 대회명·장소는 제외. 기간은 오늘 −28일 이후.
- 사유: 구글·애플 캘린더는 로그인 없이 URL만 가져가므로 URL 자체가 비밀이어야 한다. 해시 조회는 DB 유출 시 피드 접근을 막고, 재표시용 암호문은 키가 있을 때만 둔다.
- 설계서에는 ADR-032로 적혀 있으나 번호는 Story가 먼저 사용해 033으로 기록.
- 운영 작업: Cloudflare Access에 `/feeds/cal/*` Bypass 정책 추가, 컨테이너 재빌드(Dockerfile `--logger-class`).

## ADR-034: 원격 MCP는 Flask `/mcp` 읽기 전용 + 앱 Bearer 토큰, 웹·CLI 발급 (2026-10-08)
- 결정: Streamable HTTP(POST만) `/mcp`를 Flask 블루프린트로 제공한다. 설정 `mcp_remote.enabled`(기본 false)가 킬 스위치이며 꺼지면 404. `auth_cf`는 `/mcp` 정확 경로만 우회하고 쿠키·세션은 쓰지 않는다. 인증은 Bearer `rpmcp_`+43자, 조회는 sha256 해시(전역 `data/mcp_tokens.db`), 사용자 바인딩, 만료 90일, 즉시 폐기, 사용자당 활성 5개, 원문은 발급 시 1회만 노출.
- 안전: 프로토콜 코어(`mcp_remote.protocol`)를 stdio 서버와 공유하되 허용 도구(`policy.REMOTE_TOOLS`)만 노출하고, 읽기 전용 연결(`safe_conn`: query_only·authorizer·ATTACH 차단·시간 제한)과 일반화 오류를 쓴다. 배치·64KB 초과·Origin 불일치·미지원 버전은 거부.
- 방어·감사: tools/call 120/10분·1500/일, 인증 실패 IP당 20/10분(429), 모든 실패는 동일한 401. `mcp_audit`에 토큰·도구·인자(500자)·상태·지연·IP 해시를 90일 보관. 토큰 발급·폐기도 같은 표에 `token_issue`/`token_revoke`로 기록.
- 발급: CLI `scripts/mcp_token.py`와 웹 `GET/POST/DELETE /api/v1/settings/mcp-tokens`(세션 사용자 한정, no-store) + 설정 카드 "외부 AI 연결". 서버가 꺼져 있어도 토큰은 미리 만들 수 있고 카드가 "아직 꺼짐"을 표시한다.
- 사유: 서버 대 서버 클라이언트는 CF 로그인을 할 수 없고, CF 서비스 토큰만으로는 사용자 바인딩이 안 된다. 앱 토큰이 사용자 스코프를 보장한다.
- 운영 작업(코드 밖, 켜기 전 필수): (1) CF Access에 `<host>/mcp` 경로 앱 추가 — Genspark가 커스텀 헤더 여러 개를 지원하면 Service Auth, 아니면 Bypass(D1), (2) 서비스 토큰 발급(Service Auth 시), (3) WAF rate limit, (4) `/mcp` 캐시 우회, (5) `config.json`에 `"mcp_remote": {"enabled": true}` 후 컨테이너 재시작.

## ADR-035: 조정 수락은 `plan_adjustments` 테이블에 영속화하고 읽을 때 계획에 겹쳐 적용 (2026-10-08)
- 결정: 스키마 v31 `plan_adjustments`(proposed/accepted/reverted, rev, before/after/reasons JSON, rule_version)에 조정 이력을 저장한다. 원본 `planned_workouts`는 수정하지 않고, `get_planned_workouts`가 accepted 조정만 읽기 시점에 겹쳐 적용한다(`training/plan_overlay`). 유효 계획 순위(R1)는 `실행된 외부 계획 > 수락된 조정 > 외부 계획 > planner 원안`이며 조정 휴식일은 이행률 분모에서 제외한다(D9). 수락·되돌리기는 당일만, rev 불일치는 409 `CONFLICT`.
- 세부 결정: (1) 제안은 조회 시 멱등 upsert(`ensure_proposal`)로 만들어 Today·계획·Coach가 같은 id를 공유. (2) v1 조정 후 거리는 유형만 바꾸고 원본 유지(휴식은 NULL), R8 비율은 `rule_version` 상향으로 후속. (3) 원본 행이 바뀌거나 재생성되면 stale로 표시하고 적용하지 않음. (4) ICS 피드·Garmin/CalDAV 푸시에는 v1에서 반영하지 않음(후속).
- 사유: 읽기 시점 오버레이는 원본 불변으로 되돌리기가 단순하고, 조정 이력이 남아 거절·되돌림을 구분할 수 있다. 설계: `phase-7-ui-renewal/DESIGN-PLAN-ADJUSTMENTS.md`.
- 추가(2026-10-09, 행 액션 T8): 사용자 직접 조정은 `source='user'`로 즉시 accepted 생성(`POST /coach/plan/workouts/<id>/action`: reduce/rest/skip, 당일만). (B1) 수락된 코치(crs) 조정이 있으면 직접 조정이 대체(기존 건 reverted). (B2) 줄이기는 유효 계획(조정 반영 후) 기준으로 계산. reduce 규칙: 최대 50%, 결과 3.0km 미만 불가, 품질 유형(interval/tempo/threshold/marathon/race) 불가. `GET /coach/plan/adjustment`는 `user_adjustment`도 반환. D9 개정(사용자 결정 2026-10-09): 사용자 직접 건너뛴 날(source='user' rest)은 `state='skipped'`로 지난 날에 한해 세션·볼륨·핵심 분모에 원래 계획 기준으로 포함(미이행). 코치 제안 휴식(crs)만 분모 제외 유지. 설계: `DESIGN-PLAN-ROW-ACTION.md`, `DESIGN-PLAN-ROW-ACTION-COACHING.md`.

### ADR-035 부록: `move` op (2026-10-09)
- 저장: move 행(`op='move'`, `date`=원래 날짜, `after.date`=목적일) + 맞바꿈 행(목적일 세션을 오늘로, reasons의 `pair`로 연결)을 한 트랜잭션에 기록. overlay는 읽을 때 `date`를 바꾸고 재정렬.
- 되돌리기: 어느 쪽 행을 되돌려도 pair 전체와 이후 종속 조정이 함께 되돌려진다.
- 거절(409 `details.reason`): RACE_FIXED, PAIN_NO_MOVE, ALREADY_MOVED, NOT_TODAY, OUT_OF_RANGE(내일~+3일), CROSS_WEEK, TAPER_LOCK, TARGET_DONE, TARGET_HARD(쉬움·휴식·빈 날만 허용), HARD_SPACING. `to_date` 누락은 400.
- 이유 `injury`는 통증으로 취급해 이동 불가.

### ADR-035 부록: Q 세션 reduce·easy (2026-10-09)
- 인터벌은 reps −1/−2(남은 reps ≥2, 남은 reps×2 ≥ 원래 sets), 템포·역치·마라톤은 pct 20/30(작업 구간 하한 2km/5km), 롱런은 pct 15/20/30/40(16km 미만이면 easy 로 전환). 페이스는 바꾸지 않는다.
- Q 감량은 `after`에 `interval_prescription`·`structure_json`을 함께 기록(overlay `_FIELDS` 확장). `easy` op 은 거리 유지·페이스 제거, 저장 op 은 `replace`.
- 에러 코드: NO_STRUCTURE, BELOW_FLOOR(3.0km), NO_BASIS, PCT_NOT_FOR_QUALITY, RACE_FIXED. 구현: `src/services/plan_reduce.py`.

### ADR-035 부록: load_delta (2026-10-09)
- 세션 부하 = 유형 계수 K × km × u(최근 90일 이지 러닝 TRIMP/km 중앙값, 표본<10이면 전체 러닝, 없으면 8.8). 지난 날은 실제 TRIMP, 오늘 이후는 계획(overlay 적용)으로 채워 이번 주 합계 변화율과 주말 ACWR(α=1/7, 1/42) 전/후를 낸다.
- move 는 부하 불변이라 null. 이력이 없으면 null(에러 없음). 응답은 POST action 의 `load_delta`와 `GET .../action/preview`. UI 는 ACWR 이 0.8/1.3 경계를 넘을 때만 강조색. 구현: `src/services/plan_load.py`.
- 백테스트(운영 DB, `scripts/plan_load_backtest.py`, 2026-10-09): 계획 km≈실제 km(±25%)인 6주 중앙 절대오차 10.0%. 계획 이행 편차까지 포함한 전체 21주는 64%(모델이 아니라 계획 vs 실제 km 차이). 미리보기는 '계획대로 달렸을 때'의 추정치로 표기.

### ADR-035 부록: 통증 단계 (2026-10-09)
- 이유 키 `injury`→`pain`. 통증 선택 시 정도(mild/moderate/severe)와 부위 1~3곳 필수(UI), 서버는 정도·부위 값만 검증 (`plan_pain.resolve`).
- mild: reduce/easy/rest/skip 허용(Q·롱은 이지 기본). moderate·severe: op 무관 `rest`로 강제. 통증이면 move 금지(`PAIN_NO_MOVE`).
- moderate/severe 기록 후 D+1~D+2 세션은 `ensure_proposal`에서 `plan_pain.proposal`이 우선 제안(severe 휴식, moderate Q·롱 휴식·그 외 거리 ×0.6, `rule_version=pain_v1`).
- 14일 내 통증 2회 또는 같은 부위 반복 시 `PAIN_REPEAT` advisory(액션 응답 `advisories[]`). A1~A6은 후속.

### ADR-035 부록: 경고 A1~A6 (2026-10-09)
- `src/services/plan_advisory.py`: REST_STREAK·Q_DROPPED_2·LONG_DROPPED_2W·WEEK_LOAD_DROP·ACWR_LOW·REPLAN. 거부하지 않고 액션 응답 `advisories[]`로만 안내(토스트 첫 항목).
- 같은 코드는 ISO 주당 1회: 발급 시 새 조정 행 `reasons_json`에 `{"key":"advisory","code"}`를 남기고 그 주 행에서 중복 판정. 통증 사유 조정은 세지도 발급하지도 않음. REPLAN 이 켜지면 REST_STREAK 은 숨김.
- 집계 대상: accepted 조정 중 rest/skip, 품질→이지 전환.

### ADR-035 부록: A6 REPLAN 배너 (2026-10-09)
- `GET /coach/plan/advisories?date=` 읽기 전용(발급 기록 안 함). 최근 72시간 내 accepted 통증 조정이 있으면 빈 목록. REPLAN 항목에 `link`(목표 거리·대회일·목표 기록·최근 2주 실제 주간 km).
- 시트 상단 `ReplanBanner`(role=note 정보 띠), ISO 주 단위 숨김(localStorage `rp.replanHidden`), 통증 사유 선택 시 숨김, 배너가 보이면 토스트에서 REPLAN 생략, 초기 포커스는 첫 액션 버튼.
- "계획 다시 맞추기" 링크는 `REPLAN_LINK_ENABLED=false`. `POST /coach/plan` 의 부수효과(새 goal 행 생성, planner 행 삭제 후 재삽입) 확인(K1/K2) 후 켠다.

#### 외부 출력 반영 (ADR-035 부록)
- CalDAV/Garmin 푸시는 `get_planned_workouts(overlay=True)`로 이미 조정 반영. ICS 피드(`calendar_feed_service._overlaid_rows`)도 같은 오버레이를 적용: 휴식으로 바뀐 날은 이벤트 제외, 이동은 새 날짜, 조정된 이벤트의 DTSTAMP는 `decided_at`(캘린더 클라이언트 갱신). 범위 밖에서 들어오는 move를 위해 ±7일 넓게 읽고 범위로 다시 거른다. UID는 날짜+슬롯 기반이라 이동 시 옛 UID 소멸·새 UID 생성(구독 클라이언트가 자연 갱신).

#### K1/K2 확인 결과 (A6 재계획 링크, 2026-10-09)
- 링크 자체는 `/coach/plan/new` 폼 프리필일 뿐이나, 제출(`POST /coach/plan` → `create_plan_from_template`)에 부작용이 있어 링크는 계속 off.
- K1: `add_goal`이 기존 활성 목표를 종료하지 않아 활성 목표가 둘이 된다.
- K2: `save_weekly_plan`이 같은 날짜의 `source='planner'` 행을 삭제·재삽입하고 시작 주가 이번 주(월요일)라 이번 주 지난 날의 행까지 새 id로 바뀐다 → `matched_activity_id`·`session_outcomes.planned_id`·`plan_adjustments.workout_id` 연결이 끊긴다.
- 활성화 전제(설계 필요): 재계획은 오늘 이후 날짜만 교체, 기존 목표를 `cancelled/superseded`로 전환, 이동·조정 이력 보존. 별도 설계 후 진행.

#### 재계획 의미 (ADR-035 부록 R, 2026-10-09, 구현·배포 완료)
- 후속(2026-10-09, 스키마 v33): `plan_replans.start_source` 에 실제 출처(history/floor/user/avg16/default) 저장 → 꼬리 주가 A 상태(history)에서 cold 피크로 올라가던 불일치 해소. `GET coach/plan/replan/last`(Q1, 프런트 연결은 미착수). 배너 link 의 `recent_weekly_km` 제거.
- 검증: K1·K2 정확. 추가 확인: K1a 활성 목표 조회 정렬이 코드마다 다름(CalcContext는 id 기준 없음), K1b 새 goal이면 이행률·N주차·`plan_progression` 리셋, K2a 끊긴 `session_outcomes`가 활동을 계속 점유해 새 행이 재매칭되지 않음(지난 날이 미이행으로 바뀜), K2c proposed 조정 고아, K2d Garmin/CalDAV 중복, K3 `create_plan_from_template`이 `user_training_prefs`를 기본값으로 덮어씀(기존 버그), K4 단계별 commit으로 원자성 없음, K5 같은 goal로 미래만 다시 만들면 시작 부하가 계획 시작일 기준이라 원래 램프를 재현, K6 새 목표가 옛 목표의 미래 행을 남김.
- 제안: 재계획 = 같은 goal 안에서 기준점(`plan_replans`, v32)을 새로 찍고 **다음 월요일부터** 미래 주만 교체. 이동은 CROSS_WEEK 금지, 수락은 당일만이라 교체 범위에 accepted 조정·매칭이 구조적으로 없음. 방어적으로 matched/outcome/accepted 행은 보존, proposed 조정은 삭제. 미리보기(쓰기 없음)·한 트랜잭션 적용·마지막 1건 되돌리기. 전용 API `GET .../replan/preview`, `POST .../replan`, `POST .../replan/<id>/undo`. `POST /coach/plan`(새 목표)은 활성 1개 불변식(기존 active→`cancelled`, 부분 유니크 인덱스, 조회 통일), prefs 덮어쓰기 제거, 단일 트랜잭션.
- 구현 결과: T1~T7·T9 배포. 링크는 `link.race_date` 가 있을 때 `/coach/plan/replan` 으로 연결. Garmin/CalDAV 는 삭제 API 부재로 `external[]` 안내만(T8 한계). 되돌리기는 결과 화면에서만(Q1 후속).
- 결정 D1~D7(시작일, goal 정체성, 기존 목표 처리, 미리보기, 외부 푸시 정리, 되돌리기, K3 BUG 등록). 설계·T1~T10: `phase-7-ui-renewal/DESIGN-PLAN-A6-REPLAN-SAFE.md`. 링크는 결정·구현 전까지 off 유지.

#### 재계획 입력 재검토 — 이력 기반 시작점 (A6 §11, 2026-10-09, 구현 완료)
- 문제: 러닝 기록이 있어도 주간·롱런 입력을 받았으나 A 상태(km4≥12)에서는 [km4, 1.1×km4]로 잘려 효과가 없거나 오해를 줬다.
- 결정: 서버가 `start_source`(history/floor/user/avg16/default)·`basis`·`goal_target_time_sec`를 돌려주고, 화면은 "시작점" 카드로 근거를 보여 준다. 주간·롱런 입력은 C(공백)·D(신규)에서만 노출, 목표 기록은 카드에서 인라인 수정.
- DB `plan_replans.start_source` CHECK(user/history)는 유지: 저장은 `user` 아니면 `history`, 세분 출처는 응답에만.
- Q6 채택: 롱런 미입력이면 `start_long_km(long6, long12)`를 저장. Q7(꼬리 일정 출처 "user" 고정) 보류, Q8(수동 하향) 미제공.


#### 재계획 진입 규칙 Q4 (ADR-035 부록 R, 2026-10-09)
- `plan_replan_service.entry_state` 가 노출 규칙의 단일 출처 `{eligible, reason: NO_GOAL|RACE_NEAR|PENDING, last}`. 배너(`plan_advisory`)·`GET coach/plan/replan/last`(`{last, entry}`)·플랜 상세 헤더 링크가 모두 이를 쓰고 프런트는 규칙을 복제하지 않는다. RACE_NEAR = 다음 월요일부터 대회 주까지 2주 미만.
- 적용 후 되돌리지 않은 재계획이 있으면 새 재계획은 `REPLAN_PENDING`(409, `error.details.last`). 되돌림 불가 사유는 `_undo_blocker` 한 곳(마지막 아님·시작됨·새 행에 이력)으로 모아 undo·last_undoable·가드가 공유.
- 프런트: 플랜 상세 헤더에 되돌리기 줄 또는 "남은 일정 다시 맞추기 →", 재계획 화면은 REPLAN_PENDING 에서 되돌리기 후 미리보기 재계산.
- 후속(2026-11-11, S4-87): 재계획 기준일 = `max(다음 월요일, 계획 시작 월요일)`(`replan_anchor`). 시작 전 플랜에서 다음 월요일을 쓰면 계획 앞 주가 CTL 폴백 거리로 생성·저장되던 버그 수정. preview·apply `expect_anchor`·RACE_NEAR 가 같은 함수를 쓰고, 되돌리기 기한은 계획 시작 전날. 재계획 실행은 `BEGIN IMMEDIATE` 로 쓰기 잠금을 먼저 잡는다(지연 트랜잭션의 읽기→쓰기 승격이 다른 커밋과 부딪혀 'database is locked' 나던 문제). 메모: `phase-7-ui-renewal/design-2026-10/patterns/streaming-loader.md` §2·§3.

### ADR-036: CalDAV 연동 복구·정상화 (R1, 2026-10-09)
- 사용자 선택으로 제거(R2) 대신 복구. `caldav>=1.4,<2` 를 requirements 에 고정(이전엔 주석이라 임포트 에러).
- UID = 날짜+슬롯(`{date}-{slot}@runpulse-caldav`, ICS 피드와 같은 겹침 적용 행), DTEND = DTSTART+1일. 같은 UID 재전송은 덮어쓰기라 멱등. 전송 기록은 `caldav_pushes`(스키마 v34).
- 계획에서 사라진 일정은 `push_range` 가 원격 삭제(1회 재시도 → 로그 → 계속). 재계획 apply 직후 `sync_after_replan` 이 보낸 적 있는 범위만 자동 동기화(preview 에선 안 함, 실패해도 적용은 유지, 결과 `caldav` 키). 사용자가 직접 지울 일이 없어 `external`(Garmin 전용)에는 넣지 않음.
- 연결 테스트는 사유 3종(모듈 없음/인증·URL/캘린더 없음). Google 은 OAuth 전용이라 미지원을 설정 화면에 명시.

### ADR-037: 동기화 소스 포함 목록 (SYNC-SOURCE-TOGGLE, 2026-10-10)
- 포함 목록 = `config.sync_sources` 단일 출처(`enabled_sources`/`is_source_enabled`). 끄기 ≠ 연결 해제(자격증명·과거 데이터 보존), 끄기 = 활성 job `cancelled`.
- 레거시 수동 우회 키 `<소스>_disabled` 는 `load_config` 가 읽을 때 정식 키로 옮기고 목록에서 제외(멱등, 파일 미수정, 값은 로그에 남기지 않음).
- CLI `--source <이름>` 은 명시 실행이라 포함 여부와 무관. `--source all` 만 목록을 따른다.
- G6 은 `/data/sync` 행 버튼(T5)으로 완료. v1 뷰 제거는 별개 작업이라 AUDIT-V-CANONICAL 은 BACKLOG 에 그대로 둔다.

### ADR-038: 생애주기 화면(S0/S1/S2) 판단 D-L1~D-L8 확정 (2026-10-10)
- D-L1: 사이트를 공개한다. 노출 방식은 (b) 별도 공개 정적 사이트(랜딩·데모 빌드). 앱 인증 경계(CF Access·`_identify_user`)는 변경하지 않는다.
- D-L2: 데모 데이터 = `scripts/synth_smoke` 합성 스냅샷의 정적 내보내기, Coach 는 미리 생성한 대화 1개(라이브 LLM 호출 0).
- D-L3: 가입은 초대제 유지, S0 CTA 는 "초대 요청". D-L4: Garmin 연결은 v1 `/connect/garmin` 왕복 유지.
- D-L5: 첫 백필 90일. D-L6: 신규 가입자 `ui_default` 는 v2(기존 사용자 유지). D-L7: "소량" = 핵심 3게이지 중 하나라도 미해금.
- D-L8: L1·L7 → L2·L3 → L4 → L5·L6 순. 설계: `phase-7-ui-renewal/DESIGN-P7-REVIEW03-LIFECYCLE.md`.


### ADR-039: 계획 규칙 버전은 anchor 단위, v1→v2 전환은 사용자가 승인한 재계획으로만 (2026-10-10)
- D4 개정: 진행 중 계획의 엔진 전환은 자동이 아니라 사용자가 미리보기를 확인하고 적용한 재계획에서만 일어난다(`REPLAN_UPGRADE_ENABLED`, 기본 off).
- D-U16-2("목표당 고정") 대체: 규칙 버전은 `plan_replans.rules_version`(anchor 단위)이며, 그 주 이전 마지막 applied anchor 값이 우선하고 없으면 `goals.plan_rules_version`(`effective_rules_version`). 되돌리면(undone) 이전 버전으로 복귀.
- 재계획 API: `rules_version`(전환 요청)·`expect_rules_version`(미리보기 때 본 현재 버전, 불일치 시 409 `RULES_MISMATCH`). 미리보기는 `structure_diff`(종류·구조 행 수 전/후, 달라진 날)를 돌려준다.
- 검증: 합성 격자 재계획 백테스트(`plan_backtest.py --engine replan`, 1596건) 하드 게이트 위반 0.

### ADR-040: Garmin VO2max 정밀값 (GARMIN-VO2MAX-PRECISE, 2026-10-10)
- D1: 일별 메트릭 `vo2max`(provider garmin, daily, numeric=`vo2MaxPreciseValue` 소수 1자리, 없으면 정수값)로 저장. 소스는 `get_max_metrics_range`(≤365일/호출, 측정일만 존재), raw 는 `maxmet_day`.
- D2: SEMANTIC_GROUPS `vo2max` 에 daily 멤버 추가, 제공자 매트릭스 garmin 셀을 daily `vo2max` 로 교체.
- D3: 소비처는 `utils/vo2max_source`(정밀값 vs 활동 정수값 중 더 최근 날짜, 동일 날짜면 정밀값, 나이 제한 없음).
- D4: 죽은 user_summary `vo2MaxValue` 경로(`_upsert_vo2max`, wellness fitness 블록, Garmin `extract_fitness`)를 제거.
- D5: `training_status_day` 는 건드리지 않고 ATL/CTL 파서 결함은 BUG 로 등록.
- 과거 백필은 `scripts/backfill_garmin_vo2max.py`(기본 dry-run), 실 DB 쓰기는 백업 + 사용자 승인 후.

### ADR-041: Garmin 훈련 상태 부하 저장 (GARMIN-TRAINING-STATUS-PARSER, 2026-10-10)
- 가민 급성/만성 부하는 PMC(`atl`/`ctl`, provider intervals/자체계산)와 단위·산식이 달라 `garmin_acute_load`/`garmin_chronic_load` 로 분리 저장. 플래너·분석이 읽는 `atl`/`ctl` 은 오염시키지 않는다.
- payload 는 `mostRecentTrainingStatus.latestTrainingStatusData[기기ID]` 중첩 구조; `primaryTrainingDevice` 레코드 우선, 없으면 첫 레코드.

### ADR-042: 알고리즘 변경 이력 ◆ 마커 (2026-10-10)
- D1: 단일 소스는 코드 레지스트리 `src/metrics/algo_changelog.py`(순수 데이터). DB 스키마 변경 없음(SCHEMA_VERSION 35 유지). 날짜는 코드 반영일(커밋 날짜).
- D2: 전 기간 재계산이 행을 지우고 다시 쓰므로 데이터 불연속이 없다. ◆ 는 정보 표시(사유 한 줄 + "과거 값도 다시 계산")이며 시계열 단절 표시가 아니다.
- D3: 상위 지표(requires 역추적) 변경도 해당 차트에 전파(예: TRIMP→ctl). 같은 날짜 변경은 1건으로 병합. 신규 Calculator(prev=None)는 마커 없음.
- D4: `tests/test_algo_changelog.py` 가 Calculator version≠"1.0" 의 항목 누락을 막는다. version 을 올리면 레지스트리 항목을 함께 추가한다.

### ADR-043: 지표 설명 프리페치·Coach 지표 프리필 (2026-10-10)
- D1: 차트 스크럽(hover·드래그·핀) 시 일자별 explain 을 프리페치하고 30초 메모리 캐시로 패널 요청과 공유한다(실패는 캐시하지 않음).
- D2: Coach 프리필 계약은 `/coach/new?metric=<slug>&date=<YYYY-MM-DD>`(slug `[a-z0-9_]+`, 형식 불일치는 무시). 스레드 컨텍스트는 `{kind:'metric', ref:'slug@date'}`, 질문 3개는 클라이언트에서 생성.
- D3: 백엔드 프롬프트는 아직 `activity` 종류만 요약하므로 `metric` 컨텍스트는 저장·뒤로가기 링크용이다(프롬프트 주입은 LLM 연동 항목).

### ADR-044: sync_state.json 퇴역 — 동기화 상태 원장 일원화 (2026-10-10)
- D1: 실행 중·마지막 성공·자동 실행 시각·소스 카드 상태는 `sync_jobs.db` 원장(`sync_ledger_query`)만 진실로 읽는다. `utils/sync_state.py` 삭제.
- D2: 429 `retry_after`는 `sync_gates` 테이블이 보관한다. 이관은 활성 게이트만, 나머지는 버리고 json은 `.retired-YYYYMMDD`로 이름 변경(`--restore`로 원복).
- D3: 실행 슬롯은 `claim_run`(BEGIN IMMEDIATE)으로 원자 선점, stale 기준은 하트비트 10분 무갱신(기존 1시간에서 변경).
- D4: 수동 동기화 두 라우트는 `manual_sync_service`로 추출해 원장 단독 기록.
- D5: `running.db`의 구 `sync_jobs` 잔재는 범위 밖, 별도 항목으로 DROP.

### ADR-035 부록: 조정기 v3 신호 기반 트리거 (2026-10-17)
- `plan_adjustments.source` 는 주 트리거(`pain/illness/checkin/race/crs/acwr/readiness`) 또는 `user/coach`. 자동 조정은 두 값 외 전부이며 live 유일성은 v37 표현식 인덱스(자동은 하나로 묶음)가 보장한다.
- 신호 목록은 `signals_json`(role trigger/support/counter/hold/context)에 저장. rev 는 트리거 집합 변경 때만 +1, accepted 행은 동결.
- `adjuster_version` 설정(기본 v2)으로 전환. 빈도·수락률 기준 자동 v2 복귀는 `adjuster_frequency`(임계값 사용자 확정 대기). 상세 S4-23.

## ADR-045: v1 부작용 GET `/recompute-metrics` 퇴역 (2026-10-10)
- ADR-028이 예고한 대체를 완료한다. GET 라우트를 삭제하고, v1 동기화 탭 재계산 카드는 `POST /api/v1/data/recompute`(scope=all|from, reason=v1_sync_tab)로 전환했다.
- 진행 상태는 원장(`service='recompute'`)이 보관한다. 설정 탭 `POST /metrics/recompute`와 `/metrics/recompute-status`는 v1 잔존분으로 G6(v1 제거) 때 함께 정리한다.

## ADR-046: G5 게이트(v1 복귀율 로그) 생략 (2026-10-11)
- 사용자 결정: v1은 제거할 예정이므로 G5 "2주 운용·복귀율 <10%" 게이트를 건너뛴다. 구현했던 v1 복귀 로그(`ui_events`, 사유 시트, 운영자 리포트)는 철회(a266af6 revert).
- 이미 만들어진 `ui_events` 테이블은 스키마 v36 마이그레이션(`db_schema_v36`)이 DROP 한다.
- G5 기본 전환·G6 v1 제거의 구체 작업은 별도 설계 후 사용자 지시로 진행.

### ADR-047: 퇴역 잔재 제거 — 구 sync_jobs 테이블·sync_state.json 이관 코드 (2026-10-11)
- 사용자 결정: ADR-044 D5의 `running.db` 구 `sync_jobs` 테이블은 지금 DROP(스키마 v36, `ui_events` 포함). 원장은 `sync_jobs.db`.
- ADR-044 D2 변경: `sync_state.json` 이관·`--restore`는 하지 않는다. `sync_state_retire.py`와 시작 시 호출을 삭제하고 `sync_state.json*` 파일도 지운다(옛 `retry_after`는 버림).
- ADR-044 D4(수동 동기화 라우트 `manual_sync_service` 추출, app.py −250줄)는 범위 확장이지만 사용자가 승인했다.

## ADR-048: 쓰기 요청은 Origin 관문 + 경계 스키마 (2026-10-14)
- 배경: v2 점검 SRV 설계(`design-2026-10/patterns/server-input-origin-validation.md`, 결정 SRV-1~13·ADR-1). 구현 S3 1~5단계(커밋 `9aa6399`·`ce6a1cb`·`e4f41ab`·`caefcfc`·`a7930ee`·`5abd17e`).
- D1: 쓰기 요청(POST/PUT/PATCH/DELETE)은 `Origin`(없으면 `Referer`)이 `public_base_url()` 또는 개발 허용 목록과 같은 출처일 때만 통과한다. 둘 다 없으면 거부(SRV-1). 면제는 명시 상수 `EXEMPT_PATHS`(`/mcp`·`/api/garmin/local-sync`·`/feeds/cal/`·`/api/v1/csp-report`)뿐이며 경계 안전 매칭이다.
- D2: `ORIGIN_GUARD_MODE` 기본은 observe(로그만), `enforce` 로 전환한다. 알 수 없는 값은 observe 로 폴백한다(오설정이 서비스를 막지 않게). observe 2주·위반 0건 확인 후 enforce 전환은 운영 절차다(SRV-8·SEC-10).
- D3: `/mcp` 의 Origin 판정은 `request.host` 비교에서 같은 `same_origin` 로직(`public_base_url` 기준)으로 바뀐다. `Origin` 헤더가 없는 요청은 기존대로 허용한다(ADR-034 유지).
- D4: 세션 쿠키는 `SameSite=Lax`·`HttpOnly`, `Secure` 는 `APP_ENV=production` 일 때만(SRV-3·SRV-10).
- D5: 경계 검증은 `src/api/validation.py`(선언형 `Field`·`parse_body`·`parse_args`)와 상수 SSOT `src/services/input_limits.py` 로 한다. 비JSON 본문은 415, 범위·열거 위반은 400 `INVALID_PARAM`(SRV-5). `register_envelope_handlers(bp)` 가 뷰 안의 HTTP 오류·미처리 예외를 봉투 `{error:{code,message}}` 로 바꾼다(라우팅 단계의 404/405 는 봉투가 아님 — 알려진 한계).
- D6: 사용자 식별자 규칙은 `validate_uid`(`[A-Za-z0-9._%+@-]{1,254}`, 선행 `.` 거부, `fullmatch`)로 단일화하고 `data/users/<uid>` 를 만드는 모든 경로(`get_db_path`·`get_config_path`·`db_setup`)에 적용한다. 위반은 `InvalidUserId`(`ValueError` 하위, 원문 미포함) → 요청 경로에서 403 `FORBIDDEN_USER`(V1-20), 앱 시작 시 디렉터리 순회는 위반 항목을 건너뛰고 마스킹 로그를 남긴다. 운영 디렉터리 점검은 `scripts/check_user_dirs.py`(운영에서 실행).
- D7: v1 `/switch-user` 는 삭제하고 v2 `GET /api/v1/dev/users`·`POST /api/v1/dev/switch-user` 로 이관한다. production(`APP_ENV`, 요청 시점 판정)에서는 경로 존재 자체를 숨겨 404 로 응답한다(SRV-6·V1-8·V1-9).
- 구현 세부(S3-2~S3-6)와 사용자 확인 대기 상태는 `design-2026-10/decisions-table.md`, 위험·인계는 `design-2026-10/S3_results.md` 참조.

## ADR-049: 응답 정책 계층 — 보안 헤더·표면별 CSP (2026-10-14)
- 배경: v2 점검 SEC 설계(`design-2026-10/patterns/security-headers.md`, 결정 SEC-1~12·ADR-1). 구현 S3 6~9단계(커밋 `9159789`·`201f4fd`·`50ba9ad`·`9091d20`·`d47fca2`).
- D1: 모든 응답에 공통 헤더 4종(`X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: DENY`, `Permissions-Policy` 카메라·마이크·위치 차단)을 붙인다. HSTS 는 Cloudflare 프록시에 위임하고 COOP 는 OAuth 팝업 영향 검증 전까지 보류한다(SEC-3·4·5·9). 라우트가 직접 정한 CSP 는 덮어쓰지 않는다.
- D2: CSP 는 `classify_surface`(v2/api/feed/default, 경계 일치)별로 만든다. api·feed 는 `default-src 'none'; frame-ancestors 'none'` 을 항상 enforce 하고, v2·일반 표면은 `CSP_V2_MODE`(기본 report-only, 알 수 없는 값은 report-only)를 따른다. v1 전용 분기는 두지 않는다(V1-15). v2 만 `index.html` 인라인 스크립트의 sha256 해시를 포함한다(일반 표면은 엄격, SEC-12). 해시 토큰은 형식 검증을 통과한 것만 헤더에 넣는다.
- D3: 로그 전용 `POST /api/v1/csp-report` 는 항상 204, 수용 형식·16KB·10건 제한 밖은 204 + 로그. 확장 프로그램 스킴 보고(`ext=1`)는 '위반 0건' 집계에서 제외하고 `ext=0` 줄만 WARNING 으로 센다. Origin 관문과 415 검사에서 면제한다(SEC-6·SRV-12).
- D4: `/v2` 정적 서빙은 `src/web/spa_static.py` 로 분리한다. 없는 자산(`_app/` 아래 또는 알려진 자산 확장자)은 404 `no-store`, 앱 경로는 `index.html` 200 `no-cache`(딥링크 보존), `immutable` 장기 캐시는 `_app/immutable/` 에만 준다. 이전에는 없는 자산도 HTML 200 이었다(의도된 동작 변경).
- D5: favicon·manifest·apple-touch-icon 실제 파일을 `frontend/static/` 에 두고(라우트 추가 없음), "새 버전" 알림은 `vite:preloadError`·탭 복귀 시 `updated.check()` 로 띄운다. 자동 새로고침은 하지 않고 사용자가 누를 때만 새로고침한다(입력 유실 방지, SEC-8). `pollInterval` 은 0 유지(SEC-11). 아이콘 이미지는 v1 maskable 아이콘에서 파생한 **임시 자산**이다.
- D6: CSP report-only → enforce 전환은 운영 절차다: 2주 관찰, `ext=0` 위반 0건, 의도적 위반으로 보고 도착(CF Access 경유)을 실환경에서 확인한 뒤에만 `CSP_V2_MODE=enforce`. S3 코드 범위에는 전환이 포함되지 않는다.
- 구현 세부(S3-7~S3-10)와 위험·인계는 `design-2026-10/decisions-table.md`·`S3_results.md` 참조.

## ADR-051: 비러닝 활동 표시·집계 분리 (2026-10-15)
- 배경: v2 점검 NRA 설계(`phase-7-ui-renewal/design-2026-10/patterns/non-running-activities.md`, 결정 NRA-1~8). 구현 S4 N1~N5(커밋 `3025215`·`65b58d1`·`5132797`·`5a52ba5`·`68d1c0a`).
- D1: 기간 합계·횟수·최장은 러닝만(`run_totals`), 비러닝은 한 줄로 따로("그 외 수영 1회 · 근력 2회", 0이면 생략) — `other_totals`·`other_line`. "회"는 러닝 횟수(NRA-1·2).
- D2: 스포츠 군 SSOT는 `src/utils/activity_types.py`(`sport_family`·`family_clause`·`SPORT_LABELS`). 레이스·트레드밀=러닝, HIIT·미매핑 원문=기타(NRA-7).
- D3: 활동 표시 계약 `activity_display.build_display` — 러닝·걷기 /km, 수영 /100m, 자전거 km/h, 근력·기타는 거리·페이스 숨김, 페이스는 거리÷이동시간 재계산(이동시간 없으면 경과시간, basis=`elapsed`), 보조 칸 `alt_fields`=시간·평균심박·칼로리·세트(NRA-3~5). 상세 응답에 최상위 `display` 키.
- D4: 판정 접두는 `wc.label or display.label`, 페이스 변동·날씨 칩은 러닝만(NRA-6). Today 내러티브는 `today_narrative.py` 로 분리(300줄 규칙), 캐시 키 접미 `:r2`.
- 미결: NRA-8(매처·`ai_context_legacy` RUN_TYPES 사본)은 범위 밖. HSR-12(`activity_counts` 가 `family_clause` 소비)는 HSR 묶음 소관. 세부는 `design-2026-10/decisions-table.md` S4-5.

### ADR-053: 신규가입·다중 인증·비인증 방문자 허용 — ADR-038 D-L1/D-L3 및 05 §11.2 대체 (2026-11-04)
- 대체: ADR-038 D-L1(b)(앱 인증 경계 불변)·D-L3(초대제 유지), 05-tech-architecture §11.2(앱 자체 OAuth). 설계서 `phase-7-ui-renewal/design-2026-11-auth/README.md`.
- D1: CF Access 는 IdP 브로커(GitHub 유지 + Google·One-time PIN 추가). 앱이 `Cf-Access-Jwt-Assertion` 서명(RS256·aud·iss·exp)을 직접 검증하고 이메일 헤더는 신뢰하지 않는다(F1).
- D2: 계정 레지스트리 `data/auth.db`(accounts·identities·invites 해시·auth_events). 기존 uid 는 디렉토리명 유지, 신규 uid 는 정규화 이메일(권고 G-5).
- D3: 비인증 방문자는 공개 경로(`/v2/*` 등)만. 비공개 경로는 요청마다 JWT 필요(F2). 세션 없을 때 "default" 폴백 제거 → `NoUserContext` 401(F3), 익명 요청은 사용자 DB 를 열지 않는다(F4).
- D4: 신규가입은 pending(사용자 디렉토리·`session["user_id"]` 없음) → 초대코드 + 일 20명 상한으로 활성화(2단계). 비밀번호 로그인 없음(G-7).
- D5: `AUTH_MODE=legacy|registry`, 기본 legacy(롤백 경로). 운영 registry 전환은 CF·Google 설정 후 사용자 확인 시.
- 진행(2026-11-05): 코드 1~3단계(서버 신원 코어·가입 게이트·프런트 가드, S4-64~66) 구현·운영 배포 완료, 운영은 `AUTH_MODE=legacy` 유지. 남은 것: 사용자 외부 설정(설계서 §F 체크리스트)과 전환 확인, 가입 개방 전 다중 사용자 자동 동기화(G-9, BACKLOG `AUTH-MULTIUSER-SYNC`). TXT-1(동의 문구)은 미결, `consent_version` 컬럼만 예약.

## ADR-050: 신선도·BOOST 보류·`value_changed` 계약 (2026-10-12, 번호 사후 기재)
- 배경: 코드·테스트·설계서에서 이미 참조되던 번호인데 본문 항목이 누락돼 사후 기재(S4-77). 결정 본문은 `phase-7-ui-renewal/design-2026-10/patterns/data-freshness.md`(FRS-1~27, ADR-1 (a))가 원천.
- 요지: 지표 신선도는 입력 데이터 날짜·완결성으로 판정(서비스 계층, 서버 SSOT), BOOST 보류 reasons 는 서버가 코드+params+기본 문구로 내려줌, `value_changed` 로 재계산 변경 표시.

## ADR-052: Strava 시간대 판정·백필·자동 재교정 (2026-10, 번호 사후 기재)
- 배경: `src/import_export/{strava_tz,tz_backfill,strava_tz_apply}.py`·`src/utils/tz_peers.py` 가 참조하던 번호의 본문이 누락돼 사후 기재(S4-77). 결정 본문은 `design-2026-10/patterns/timezone-display.md`·`decisions-table.md` TZ-1~TZ-19 가 원천.
- 요지: 교차 소스 UTC 오프셋 차용(tz_peers), 연결 복구 후 `fallback_fixed` 행 자동 재교정(TZ-9), dedup 그룹 변화 행은 보류(TZ-13), 기존 확정 행은 일괄 교정하지 않음(TZ-3/TZ-19).

## ADR-053 번호 정리 메모 (2026-11-09)
- ADR-043 이 두 번 쓰였음: 지표 설명 프리페치(2026-10-10)는 043 유지, 가입·다중 인증(2026-11-04)은 **ADR-053** 으로 재번호. 관련 참조(BACKLOG·05 §11.2·decisions-table S4-64/67·design-2026-11-auth·multiuser-sync)를 갱신.

## ADR-054: 멀티유저 동기화 스케줄러·LLM 예산 (2026-11-09)
- 배경: 가입 개방(ADR-053 G-9) 전 사용자 N명 자동 동기화·LLM 호출 비용 통제. 설계서 `design-2026-11-features/multiuser-sync.md`(구현 기록 §11).
- D1: 단일 스레드 `MultiUserScheduler`(`src/sync/scheduler*.py`) — 동시 2명, Garmin 전역 슬롯 1, 지터 ≤10분, 지수 백오프 ≤24h, 소스당 인증 실패 3회 시 중지, 휴면 7일+ 24h 주기·30일+ 건너뜀.
- D2: 운영 메타는 `data/ops.db`(`src/ops/`, 실행 이력 14일·LLM 사용량 90일). 활동 신호는 사용자당 10분 1회.
- D3: `SYNC_SCHEDULER=legacy|multi`, 기본 legacy(롤백 경로). multi 는 `SYNC_PINNED_UIDS` 로 운영자 우선 후 전환 — 운영 전환은 사용자 확인 시.
- D4: LLM 예산(`src/ai/llm_budget.py`) — 사용자 일 200회·30만 토큰, 전역 일 4,000회·800만 토큰, 동시 3, 분당 10회 초과는 busy. 한도 거절은 다른 제공자로 폴백하지 않음.
- 진행: T1~T9 구현·운영 배포 완료(S4-76, 운영 legacy). 미완: DoD 2~5(합성 20명·브라우저 한도 시나리오·운영 24h 관찰·multi 전환).

## ADR-055: 코치 폴백 opt-in·메모 기본 제외, 롱런 선호 요일 (2026-11-11)
- 배경: UX 리뷰 C-17 — 동의 한 번으로 `fallback_enabled=true` 가 기본이라 두 번째 제공자로도 질문·러닝 데이터가 전송됐고, 동의창은 첫 제공자만 밝혔다. P-14 — `user_training_prefs.long_run_weekday_mask` 컬럼은 있었으나 생성 규칙이 쓰지 않았다. 사용자가 보류 항목을 추천안으로 진행하라고 지시(2026-11-11, S4-85).
- D1(C-17): 새 동의의 기본값은 재시도 끔·메모 제외(`coach_consent.DEFAULT_FALLBACK_ENABLED=False`, `DEFAULT_EXCLUDE_NOTES=True`). 동의창은 기본 제공자와 재시도 대상(`GET /coach/engine` `fallback_providers`)을 이름으로 같이 밝힌다. 체인 구성·호출 순서·예산(`build_chain`, ADR-054 D4)은 바꾸지 않는다 — 저장된 `fallback_enabled` 만 따른다.
- D2(C-17): 이미 저장된 동의 행은 마이그레이션하지 않는다(DB 기본값 `fallback_enabled=1` 도 그대로). 기존 사용자를 다시 묻거나 끄는 것은 사용자 결정으로 남긴다. → 2026-11-12 사용자 지시로 운영 동의 행 1건을 새 기본값(재시도 끔·메모 제외)으로 이관(S4-96).
- D3(P-14): 롱런 선호 요일은 선택 입력(기본 자동 = 기존 주말 우선 배치). 지정하면 그 주 가용일일 때만 먼저 롱런으로 잡고 Q-day 후보에서 뺀다. 가용일이 아니면(운동 요일 밖·차단 날짜) 자동 배치로 되돌린다. 마스크가 0 이면 생성 결과는 이전과 같다.

## ADR-056: v1 화면 라우트 퇴역 — GET 302→v2, POST 410 (2026-11-12)
- 배경: AUDIT-SERVICE-LAYER 2단계(S4-91, 사용자 위임 "추천안 그대로"). 0단계 대응표(`design-2026-11-features/service-layer-audit-phase0.md`)의 v1-only 모듈 중 v2 가 대체한 화면·동작을 퇴역. v2 프런트(`frontend/src`) 참조 0건 재확인, 외부 북마크·운영 접근 로그는 미확인이라 URL 은 남긴다.
- D1: 퇴역 GET URL 은 `src/web/v1_retired.py` 가 v2 대응 화면으로 302(쿼리 버림) — `/connect/{strava,intervals,runalyze}`→`/v2/data/sources/<p>`, `/import`·`/import-preview`→`/v2/data/import`, `/sync-status`·`/bg-sync/status`→`/v2/data/sync`, `/activities/export.csv`→`/v2/data/export`. 404 로 끝나지 않게 한다.
- D2: 퇴역 POST URL(`/trigger-sync*`·`/bg-sync/{start,pause,stop,resume}`·`/import/upload*`·`/connect/{strava/save-app,strava/disconnect,intervals*,runalyze*}`)은 410 `{error:{code:"GONE",message,moved_to}}` — 폼 재전송·스크립트가 조용히 성공한 것처럼 보이지 않게. Origin 관문은 그대로 먼저 적용(Origin 없으면 403).
- D3 유지: Strava OAuth `oauth-start`·`callback`(redirect URI 불변, `views_strava_oauth.py` 로 분리 — 결과는 return_to 또는 `/v2/data/sources/strava?connected=1|connect_error=1`), `/api/garmin/local-sync`(외부 `scripts/garmin_local_sync.py`, `routes_garmin_local_sync.py` 로 분리, URL·응답 불변), `/training/export.ics`·`/mcp`·`/feeds/cal`. **`/connect/garmin*`(views_settings_garmin)도 유지** — `/connect/garmin/cf-settings` 가 서버 CF Service Token(`cf.service_client_*`, local-sync sync_key·v2 local-kit .env 가 사용)을 넣는 유일한 화면이고 v2 대체가 없으며, V2-GARMIN-CONNECT 후속 ①(운영 실계정 연결 확인)이 미완이다. 퇴역은 CF 설정의 v2/관리 경로 결정 뒤.
- D4: 남은 v1 HTML(Garmin 화면)의 셸은 `base.html`+`stylesheet` 만 — 하단 v1 nav·동기화 JS·echarts·`helpers` HTML 조립/포맷터·`helpers_svg`·`templates/macros` 삭제(`helpers.py` → `v1_shell_style.py`, `_CSS` 만).
- D5 삭제: `routes_v1_pages`·`v1_pages_helpers`·`views_export`·`manual_sync_service`(수동 동기화 subprocess 경로 — `src/sync.py` CLI 자체는 유지)·`helpers_svg` 및 그것만 검사하던 테스트. 함수 단위로 남은 테스트 전용 심볼(`bg_sync.pause_job`·`resume_job`·`get_status`, `ledger.fail_run`)은 4단계 정리 후보.

## ADR-057: 사용자 의미 마일스톤 정의 — 사건·날짜·삭제 규칙 (2026-11-19)
- 배경: MILESTONE-HIDE-RECOMPUTE 후속. 누적 거리·PB 만 있던 마일스톤을 사용자 사건으로 확장(사용자 결정 1~10, 2026-11-19). 표시 필터는 블랙리스트 유지(`milestone_query.visible_clauses` — algo/metric_recompute·검토 중 provider 만 제외).
- D1 종류: 기존 `distance_threshold`·`pb`(탐지 불변) + 사건 `race_finish`·`goal_set`·`goal_changed`·`plan_replan`·`race_registered`·`illness_start`·`injury_start`·`recovery` + 기록 `longest_run`·`streak_weeks`.
- D2 날짜 = 사건이 일어난 날: 대회 완주=대회(활동)일, 대회 등록=등록일(대회일 아님, 가져오기·목표 생성 자동 등록 포함), 목표 설정·수정·재계획=한 날(현지, `reference_today`), 질병/부상=시작일·종료일(회복), 최장거리=그 러닝 날, 연속 주=단계에 도달한 주의 토요일(토요일 전에는 보류). 백필은 created_at(UTC)을 활동 기반 오프셋으로 현지 날짜로 바꾼다.
- D3 출처 연결: nullable `milestones.source_ref TEXT`('race_result:<activity_id>'·'goal:<id>'·'race:<id>'·'episode:<id>'·'replan:<id>', v49). metric_name 재사용은 메트릭 의미와 섞여 기각. 중복은 기존 UNIQUE(type,date,title), 같은 (type, source_ref)는 갱신(재확인·수정 반영). goal_changed 는 하루 1건으로 병합(같은 날 설정한 목표면 goal_set 을 갱신).
- D4 삭제: 출처 삭제·취소·기각·되돌림이면 같은 source_ref 행 삭제 — 대회 결과 삭제, 목표 사용자 취소(대회 취소와 함께 포함), 대회 취소, 에피소드 기각·삭제, 재계획 되돌리기. **새 목표로 교체돼 자동 취소된 이전 목표의 설정 기록은 유지**(플랜 복원으로 되살아날 수 있는 교체). 대회 복원 시 등록 기록을 원래 등록일로 되살린다. 동기화 때 `prune_orphans` 가 출처 잃은 행을 정리(안전망).
- D5 훅: `milestone_hooks`(출처별)·`milestone_events`(record/remove) — 호출자 트랜잭션, commit 없음, 예외는 로그 후 삼킴(본 API 실패 금지).
- D6 DNF: '{거리} 도전 (DNF)'(기록 시간 생략). 거리 라벨 5K·10K·하프마라톤·풀마라톤, 그 외 '{x}km'.
- D7 최장거리: 러닝 군만, 이전 모든 러닝 최장 + 0.5km 이상, 15km 이상, 이전 러닝 10회 이상, 2:30/km 보다 빠른 기록 제외. 제목 '최장거리 {x}km'.
- D8 연속 주: 일요일 시작 주(Story·MCP 주별 집계와 같은 규칙), 주 2회 이상 러닝, 4·8·12·26·52주(이후 52주마다), 제목 '{N}주 연속 훈련'. 최장거리·연속 주는 매 동기화 전 기간 재탐지(INSERT OR IGNORE, 멱등).
- D9 질병·부상: 확정된 것만, 제목은 일반 문구('질병 시작'·'부상 발생'·'질병에서 회복'·'부상에서 회복', 자유 입력 부위 미포함). 마일스톤은 AI 프롬프트에 들어가지 않는다. 내보내기는 기존 metrics 그룹 그대로(확대 없음).
- D10 부상 에피소드: context_episodes.kind 에 'injury'(v50 재생성). 정도·부위 입력은 질병과 같은 경로, 부위 목록은 부상 전용. 조정 신호·AI 로 보내는 경로가 없어 AI 동의 질문은 질병만 — 부상을 AI·조정에 쓰게 되면 `illness_consent` 와 같은 동의·익명화를 먼저 붙인다. → ADR-058 에서 조정 트리거로 쓰고 AI 에는 항상 일반화.
- D11 화면: `/library/milestones`(종류 칩·월별·커서, `GET /api/v1/library/milestones`). Story 는 종류별 2건·최대 8건, 월 내러티브는 종류별 2건·5건 — 단순 상한 확대는 같은 종류가 다시 채우므로 종류 상한으로 누적 거리·PB 가 밀리지 않게.
- D12 백필: `scripts/backfill_milestones.py (--db|--all-users) [--apply]`(기본 dry-run, apply 시 DB별 백업). goal_changed 는 이력이 없어 백필 안 함, 취소 목표는 뒤에 새 목표가 있는 경우(교체)만 포함(사용자 취소와 구분 불가 — 근사).
- D11 취소된 목표(사용자 확정 2026-11-20): 사용자 취소뿐 아니라 새 목표로 교체돼 자동 취소된 목표도 goal_set/goal_changed 마일스톤을 삭제한다(`create_goal_with_race` → `on_goal_removed`, `prune_orphans` 는 cancelled 목표를 살아있지 않은 출처로 본다). 백필은 취소 목표를 근사로 만들지 않는다.

## ADR-058: 부상 에피소드를 조정 단독 트리거로 — AI 에는 항상 일반화 (2026-11-19)
- 배경: ADR-057 D10 후속. 체크인 '다쳤어요'(context_episodes kind='injury')가 오늘 훈련 조정에 반영되지 않았다. 질병(illness)·통증(pain) 경로는 그대로 둔다.
- D1 신호: `adjustment_signals_context.collect_injury` — 확정 부상 진행 중(종료일 당일 포함) = phase active, 종료 후 1~3일(`INJURY_RETURN_DAYS`) = phase return, 둘 다 값 = severity(없으면 1). 그 뒤는 값 False. 부위는 신호에 싣지 않는다. 기존 `pain`(행 액션 통증 기록 직후 2일)에 합치지 않고 별도 신호 — 출처(에피소드)·기간·삭제 연쇄가 달라서.
- D2 트리거: `injury` 를 STANDALONE 에 추가. 강도 = 진행 중 + '많이 아파요'(severity>=2) → rest, 가벼운 부상·복귀 구간 → reduce(품질 → 이지, 이지는 그대로). 종류(kind_of)·`plan_adjustments.source` 는 **pain** 으로 묶는다 — source CHECK(v37) 스키마를 바꾸지 않고, 우선순위·통증 조정 제외 규칙(plan_advisory)을 그대로 따르게.
- D3 표시·AI: 칩 라벨 '부상 기록'(adjustment_labels·프론트 CHIP). 사유 문구(adjustment_reason, AI 채팅에도 실림)는 질병과 같은 일반 문구 '컨디션 이상'. AI 근거(`coach_evidence._trigger_items`)는 `redact_health_for_ai` 가 injury 를 **동의와 무관하게 항상** '컨디션 신호'(condition, 값·detail 제거)로 바꾼다 — 질병 동의를 받은 사용자에게도 부상 상세는 안 보낸다. 능동 인사이트는 기존 pain_flag 문구('몸 상태 이상 신호')를 쓰고 근거 스냅샷에서 injury 를 뺀다(get_insights 도구). 추가 동의 질문 없음.
- D4 삭제: 부상 에피소드 삭제 시 plan_adjustments 의 injury 신호를 condition 으로 익명화하고, 트리거가 부상뿐인 proposed 는 철회. AI 에 원문을 보낸 적이 없어 ai_cache·대화는 건드리지 않는다.
- 확정(사용자 확인 2026-11-20): 복귀 구간 3일·가벼운 부상 reduce(휴식 아님)·source=pain 묶음. 주간 적응(`weekly_adapt.injury_flag`)에는 아직 연결하지 않음.

## ADR-059: 규칙 문구 AI 다듬기 공통 계층 — 규칙이 기본값, 캐시 전용 조회 (2026-11-19)
- 배경: 사용자 결정 — AI 연결이 있으면 규칙 기반 사용자 문구를 AI 가 다듬는다(1~3단계 전부 승인). 기존 표면(metric_note·narrative·adherence·insight polish)이 각자 캐시·검증·관문을 따로 구현해 표면마다 같은 코드를 다시 쓰게 됐다. 점검 결과는 `phase-7-ui-renewal/REVIEW-AI-WORDING.md`.
- D1 계층: `src/services/ai_wording.py` — `Surface`(name·guide·max_chars·forbidden·needs_consent·model=haiku·version) 선언 → `present(conn, surface, scope_key, rule_text, facts)` 가 {text, source:'ai'|'rule'}. 요청 스레드는 캐시만 읽고 큐·LLM 을 부르지 않는다. 생성은 `warm`/`warm_in_background`(동기화 뒤).
- D2 저장: 기존 `ai_outputs` 재사용, kind=`w:<name>`, src_hash=(version, guide, max_chars, 원문, facts). job kind 는 haiku `insight_polish` 재사용 — 새 AI_JOB_KINDS·DEADLINE·마이그레이션 없음. 원문과 같은 응답은 `unchanged` 로 저장(재요청 없음, 화면은 규칙 문구).
- D3 관문: needs_consent 표면은 coach_consent.provider='claude_queue' 일 때만(다른 제공자 동의는 이 경로에 쓰지 않음, ADR-055), 전역 사용량 warm_stop_ratio 미만, 큐 가용, 표면·DB 별 비차단 락. 정적 문구만 보내는 표면은 needs_consent=False.
- D4 검증: 숫자 ⊆ 근거(text+facts, id 제외, 반올림 0·1자리 허용 `numbers_ok` — 기존 4종 검증도 이 함수로 통일), 길이·마크다운·표면 금지어·건강 용어 금지. 실패는 저장하지 않는다.
- D5 건강: AI 로 보내기 전 원문·facts 문자열의 건강 용어(질병·통증·부상·부위·진단) 문장은 '몸 상태 이상 신호가 있어요.' 로 일반화(ADR-057/058 와 같은 원칙). facts 에 메모·자유 입력 금지.
- D6 표시: 프런트 `AiMark`(`$lib/aiWording.isAiWorded`) 는 source==='ai' 일 때만 'AI 해설'. '규칙 기반 요약' 라벨은 폐지(규칙 문구가 기본값).
- D7 표면 정책: metric_note 는 2단계 개인화 지표 해석으로 대체 후 drop(사용자 확인), narrative·adherence 유지, insight polish 는 비건강 근거 신호를 facts 로 주도록 개선. 새 표면은 이 계층으로만 추가한다.
- 미결(사용자 확인): 요청 스레드의 narrative 동기 LLM 호출 제거, insight polish·adherence 동의 관문 추가, 동의 기준(claude_queue 한정 vs 아무 동의).
- D8 1단계 표면(2026-11-19 추가): `today_reason`(Today 히어로 조정·보류 사유, scope=날짜, `today_reason_wording`), `activity_impact`('이 러닝의 의미', scope=활동 id, `activity_impact_wording` — 문장 조립을 프런트 `impactLines` 에서 서버 `impact_lines` 로 옮겨 응답 `impact.lines`·`impact.wording`), `story_paragraph`(/library/story 월·주 문단, scope=기간 id, `story_wording`, 블록·미래·기록 없음 제외). 판정(조정 여부·종류)은 규칙 그대로이고 AI 에는 비건강 신호·계획 맥락만 facts 로 준다(활동 이름·메모·목표 외 자유 입력 제외). 칩은 규칙 그대로.
- D9 요청 경로 예약: `ai_wording_live.present_or_warm` — 캐시만 읽고, 낡았으면 (DB, 표면, 항목, src_hash) 당 30분 쿨다운으로 한 번만 백그라운드 생성을 예약(대기 없음). 검증 실패로 저장되지 않은 항목이 화면을 열 때마다 재호출되는 것을 막는다(프로세스 메모리, 워커별). 동기화 직후 `warm_after_sync` 가 세 표면(Today 오늘·Story 이번 달/주·최근 러닝 3건)을 한 스레드에서 워밍한다. 동의 기준은 `ai_wording._consent_ok` 한 함수에만 있다(미결 결정 시 그 함수만 바꾼다).
- D10 (2단계, 2026-11-19) 지표 해석: `metric_interpretation`(표면 `metric_interp`, scope_key `{slug}:{day}`) — 분해 v2 일별 지원 10종. 규칙 문장(so_what → 행동 힌트 → personal)이 기본값, 응답 `meaning.interpretation{text,source}`. facts 는 계산된 비건강 수치만: 본인 7·90일 평균·전일 변화·28일 전 값, 같은 날 ctl·atl·tsb·acwr·utrs·cirs(+등급), 가장 가까운 예정 대회 거리·D-day(120일 이내, 이름 제외), 오늘 계획 종류·거리. 웰니스 원값(수면·HRV·스트레스·바디 배터리)·체크인·메모는 넣지 않는다. warm 은 `wording_warm_hooks.after_sync`(동기화 뒤, 오늘 날짜).
- D11 metric_note 폐지: 정적 힌트 다듬기(`metric_notes.py`·`metric_note.txt`)와 `action_hint(conn=)` 캐시 경로 제거 — 목록 카드 힌트는 규칙 문구. 기존 ai_outputs(kind='metric_note') 행은 읽지 않으며 남아도 무해.
- D12 인사이트 다듬기 근거: `insight_evidence.evidence_facts` — 근거 신호 중 acwr·crs(게이트 단계·라벨)·피로 체크인·sync 지연일 + 종류별 같은 날 계산 지표(load_spike: ctl·atl·tsb·cirs, recovery_low: tsb·utrs·acwr). pain·checkin_pain·illness·injury 는 제외, pain_flag 는 근거 없음. 다듬기 자체가 동의(`ai_wording._consent_ok`, 단일 기준)일 때만(D14). 저장은 insight_events.text_ai, text_src = 원문(+facts 해시) — 근거·동의가 바뀌면 규칙 문장으로. 근거 포함 행은 큐 전용(키 기반 체인은 facts 를 못 받아 건너뜀). 프롬프트·검증은 공통 계층(`wording_base`, `aw.validate` — 건강 용어 거부 추가), `insight_polish_batch.txt` 삭제.
- D13 표시: insight 응답에 `source`('ai'|'rule') 추가, InsightBanner·BreakdownView 는 `AiMark`(source==='ai' 만). 데모 스냅샷은 합성 DB(ai_outputs 0건)라 규칙 문구 그대로.
- D14 동의 관문(사용자 결정 2026-11-19): 인사이트 다듬기·주간 이행 리뷰도 `ai_wording._consent_ok`(단일 기준)를 본다 — 동의가 없으면 AI 호출 없음, 저장된 AI 문장·리뷰도 화면에 내지 않고 규칙 문장만. 같은 결정: metric_note 폐지 승인, `/today/narrative` 의 키 기반 Gemini/Groq 호출은 현행 유지. 동의 기준을 '아무 AI 동의'로 넓히는 변경(현재 claude_queue 한정)은 사용자 결정이 났으나 이 브랜치에서는 적용하지 못했다(자동 권한 검사 거부) — 1단계 브랜치와 병합할 때 `_consent_ok` 한 곳에서 적용.
- D15 (3차, 2026-11-20) 동의 기준 확정·재생성 해시: 동의는 어떤 제공자든 허용(`_consent_ok`, 커밋 9c78aec9 — D3·D14 의 claude_queue 한정은 대체). src_hash 는 (version, guide, max_chars, basis) — basis 는 항목이 선언한 근거만: 기본 `ai_wording_basis.default_basis` = 반올림 facts(거리 0.1km·페이스/시간 문자열 5초·비율(acwr 등) 0.05·퍼센트 5%p·그 밖 실수 10 이상 정수/미만 0.1) + 규칙 문구(facts 로 설명되는 숫자는 가림, 설명 안 되는 숫자는 그대로) + deps. 미세 변화로 재생성하지 않는다. `Item.basis` 는 해시 전용(AI 로 보내지 않음). 해시 정의 변경으로 기존 캐시는 1회 재생성된다(미배포).
- D16 교차 의존·스냅샷(사용자 결정 2026-11-20): `wording_deps.activity_signature` = 활동 자신의 거리·평균 페이스·HR·랩·플랜 매칭(rematch)·피드백(RPE·메모·편집 시각, 해시만)·그 활동의 마일스톤. '이 러닝의 의미'는 스냅샷형 — basis = 자기 서명 + 직전 비교 대상 활동(`find_similar` 의 `latest_id`) 서명 + 비교 기준 + 대회 D-day. 이후 CTL/TSB 변동·새 활동 추가(비교 집합은 이전 활동뿐)는 무시, 더 오래된 비교 대상 편집도 무시. 현재형: Story 월·주 = facts(마일스톤 제목 포함) + 기간 활동 서명(`period_signature`), 지표 해석 = facts + 그날 활동 서명. 따라서 활동 편집·rematch → 그 활동 문구·해당 주/월 이야기·그날 지표 해석, 마일스톤 생성·삭제 → 해당 월 이야기·그 활동 문구가 별도 훅 없이 해시로 무효화된다(모든 쓰기 경로에 적용).
- D17 생성 한도: 동기화 직후 `warm_after_sync` 가 최근 14일 활동(최대 30건, 최신 항목은 건너뜀)을 선생성, 그보다 오래된 활동은 처음 열 때 백그라운드 1회 예약(`present_or_warm`, 30분 쿨다운, 요청 스레드 비차단). 일일 상한은 기존 `llm_budget`(사용자·전역) 과 `warm_stop_ratio` 그대로. 지표 해석은 기존대로 동기화 뒤 오늘 날짜만 생성(과거 날짜는 캐시가 있을 때만 AI).
- D18 웰니스·예측 근거: 지표 해석의 회복 계열(tsb·atl·utrs·cirs)과 recovery_low 인사이트 facts 에 웰니스 원값(`wellness_facts` — 수면 시간·점수, 스트레스, 안정시 심박, HRV, Body Battery 최고치와 본인 7·90일 평균, 당일 제외; 사용자 결정 B). 질병·부상 단어 금지·일반화는 유지(D5). race_pred_* 해석 facts 에 `prediction_facts`(모델 범위·신뢰도 라벨·제한 요인 3개·주 신호와 가중치 5%p·같은 거리 활성 목표 기록·격차, 목표 이름 제외), 다른 규칙 문장이 없을 때 규칙 기본 문장 '모델 범위는 …, 신뢰도 …이에요. 제한 요인: ….'. 예측 값·결정 로직 불변, 프런트 변경 없음(BreakdownView 가 AiMark 로 표시).
- D19 3단계 표면 검토 결과(만들지 않음): 마일스톤 문구(제목이 '누적 500km 돌파'·'10K PB 47:12' 같은 사실 라벨이고 이야기·월 내러티브가 이미 AI 근거로 엮음), 플랜 조정·주간 적응(조정 사유 문장은 Today `today_reason` 표면과 같은 문장이라 중복, weekly_adapt 는 사용자 문구 없음, advisory A1~A6 은 '사실+영향+선택지 하나' 로 설계 고정된 문구라 AI 는 바꿔 말하기뿐), heat_forecast(문구가 계획 행 rationale 꼬리표 '[폭염 보정 +x%: 페이스만 완화]' 뿐 — 빠진 사실(예보 기온)은 규칙 문구에 넣는 게 맞음). 레이스 허브(Today)는 수치 라벨뿐이라 별도 표면 없이 분해 화면 해석(D18)으로 대신한다.
- D20 (사용자 결정 2026-11-20, D19 보완) ① '직전 비교 대상' 해석(D16) 확정, 회복 인사이트 웰니스 유지, 지난 날짜 지표 해석은 생성하지 않음(오늘만). ② 계획 조정 카드(AdjustmentCard)는 오늘 조정(proposed·accepted)일 때 Today '오늘 이유' AI 문장을 재사용한다 — `today_reason_wording.ai_view_for_adjustment`(같은 항목·해시로 캐시만 읽음, 생성 예약 없음, adjust 사유만, 예외는 None) → `GET /coach/plan/adjustment` 의 `adjustment.reason_wording`. 카드는 AI 문장 + AiMark 를 요약 줄(key 'summary') 대신 보이고 나머지 사유 줄은 그대로(`adjustmentView.adjustmentReasonView`). 새 생성·새 표면 없음. ③ 폭염 꼬리표는 규칙 문구에 아침 예보 기온을 넣는다 — `heat_forecast.forecast_morning_temps`(캐시 값 = 기온, 보정 % 는 파생), `constraints.heat_tag` → '[폭염 보정 +x%: 아침 예보 N℃ · 페이스만 완화]'. AI 없음.

## ADR-060: 훈련 방식(plan_method) 축 — 규칙 엔진 유지, 추천은 AI 가 장기 데이터로 판단 (2026-11-20)

- 방식은 `plan_rules_version`(규칙 세대)과 직교하는 훈련 철학 축. `goals.plan_method`(기본 `balanced` = 현행 규칙, 회귀 기준)·`plan_replans.plan_method`(v51).
- 계획 생성은 규칙 기반 유지. 방식 변경은 재계획 경로로만, 과거 주 유지·anchor 이후만 적용, undo 지원.
- 추천은 고정 임계값 없이 AI 가 장기 데이터로 순위·이유 판단. 규칙은 하드 가드(요일 수·거리 적용)와 폴백만 담당, AI 출력은 후보 id 게이트.
- 하프 건달프는 원문 없음으로 제외. 외부 방식은 원전 확인(§9) 전 구현 금지.
- 3단계(AI 추천): `src/services/method_recommend.py`. 입력=최근 26주 주별 km·횟수(5km 반올림)·VDOT·대회·목표·러닝 요일 수(건강 정보 없음). job kind 는 `deep_analysis` 대신 기존 `plan_draft`(opus) 재사용(AI_JOB_KINDS CHECK 제약). 캐시 `ai_outputs(kind=method_recommend, scope_key=goal:<id>)`+입력 해시, 동의·예산·큐 게이트, 요청 스레드는 캐시만 읽고 생성은 백그라운드(쿨다운 30분). 폴백=주 3일 이하 first_run3, 아니면 balanced.
- 4단계(건달프 2종): `adjust(plan, ctx)` 훅이 엔진 주간 총량·러닝 요일을 유지한 채 요일 역할만 재배정(`methods/slots.py`). `gundalf_sub3`=화 400m·수 AR·토 하프 지속주/35km 교대(ISO 주 홀짝, 주간 50% 상한)·금 휴식, 테이퍼 무변경. `gundalf_10k_base`=화 5K·토 10K 기준 달리기, 최근 8주 결과로 목표 재계산(5K 성공 -5s/실패 +3s×남은km, 10K 성공 -3s(설계값)/실패 +2s×남은km, 10K ≥ 5K+5s). planner 가 ctx 에 conn 전달.
- 5단계 전 구현(외부 방식 7종): threshold_vo2·threshold_tempo·hr_z2·marathon_specific·hansons·higdon_novice·first_run3. 같은 `adjust` 훅·`slots.build_week`(고정 거리 퀄리티 + share_out 분배, 롱런 상한·주간 50% 가드). 원전 미확인 수치는 §9 에 [?] 표기, `sources` 에 "일반 규칙으로 보완". first_run3 은 테이퍼에도 적용(러닝 3회 유지).
- 설계: `v0.3/data/phase-7-ui-renewal/DESIGN-PLAN-METHODS.md`.

## ADR-061: 대표 VDOT = 일별 `race_pred_vdot` (2026-11-20, BACKLOG VDOT-NAMES)
- 사용자 위임(원칙·설계 기준 판단). 대표 VDOT 는 일별 `race_pred_vdot`(is_primary=1, 15℃ 등가 예측 결합값) — 플랜 페이스(`get_vdot_adj`)·프로필 자가추정·재계산 비교표가 같은 값을 본다.
- `runpulse_vdot` 은 활동별 Daniels 표 값(세션 단위, 대표값 아님). `vdot` 그룹에서 폐기된 `vdot_adj` 제거.
- `recompute_service.TRACKED` slug `vdot` 은 유지(UI 호환), metric_name 만 `race_pred_vdot` 로 교정. `profile_service._self_estimates` 도 동일.

## ADR-062: 러닝 판정 SSOT 통합 — HIIT 비러닝 (2026-11-20, BACKLOG RUN-TYPES-SSOT)
- 사용자 결정: HIIT 는 러닝이 아니다(NRA-7 확정). 러닝 타입 사본 10여 곳(analysis·training·metrics·services·weather·ai)과 `LIKE '%running%'` 을 `activity_types.RUN_TYPES`/`RUN_SQL`(= `family_raw_types("running")`) 하나로 통합.
- 영향: 계획 매칭·주간 점수·추세·ACWR·존 분석에서 HIIT 활동 제외. engine·fearp·vdot·archive·race 후보 등 좁은 목록이던 곳은 `track_running`·`virtual_run` 등 러닝 변형을 포함하게 됨(Calculator 입력 확장 → 운영 반영 후 `recompute` 필요).
- 미변경: `src/sync/*` 의 소스 raw 타입 집합(Strava/Intervals/Garmin 원본 표기, 정규화 이전 단계).

## ADR-063: 오토파일럿 정지 모델 — needs_decision/failed 분리, stop_reason enum (2026-11-24, BACKLOG AP-A1)

- 문제: `blocked` 하나가 사용자 결정 대기와 실패를 모두 뜻해, 결정 대기 항목만 남으면 루프가 멈추고 정지 원인을 자유 텍스트(STOP_MARKERS)로 추정했다.
- 결정: 단계 `needs_decision`(사용자 결정, 루프 계속)·`failed`(검증·수정 한도 초과)로 분리. 레거시 `blocked` 는 `queue.parse` 에서 `needs_decision` 으로 정규화.
- 정지 사유 enum(`stopreason.py`): pacing·round_done·step_cap 은 타이머가 자동 재개, failed·stop_flag 는 `--reset` 필요.
- 편차: user_decision 은 정지 사유가 아니다(사용자 승인 사항). 결정 대기 건수는 `cycle_state.pending_decisions` 로 노출해 관제 콘솔 결정함이 읽는다.

## ADR-064: 감사 신규성 — 알려진 이슈 장부·발견 감사·수정 후 재검증 (2026-11-24, BACKLOG AP-A3)

- 문제: 감사가 이전 라운드와 같은 항목을 반복하고, 정적 관점만으로는 비전 기반 신규 이슈를 찾지 못했다.
- 결정: (1) `known_issues.json` 장부로 open 이슈 재보고 차단, 스윕 재검증으로 사라진 종류는 resolved(재발 시 reopened). (2) `discover` 감사는 도구(Read/Grep/Glob)를 켠 모델 호출을 라운드당 N회로 제한. N 은 사용자 확정값 8, `tunables.json` 으로 관제에서 변경 가능.
- 편차: 재검증은 모델 호출 없이 최신 스윕 그룹 존재 여부로만 판정(저비용).

## ADR-065: 자동 승인 단계적 완화·구조화 결정함 (2026-11-24, BACKLOG AP-A2)

- 문제: 자동 승인 조건이 너무 엄격해 많은 항목이 수동 개발로 넘어갔고, 결정 대기 건은 마크다운으로만 남아 콘솔이 읽을 수 없었다.
- 결정: (1) unsure·파싱 실패는 1회 재시도 후 판정, 범위에 docs/·scripts/audit/ 허용. RISK 키워드·설계자 user 등급·교차 검토 disagree 는 완화하지 않는다. (2) 자동 승인 항목에 `auto_approved` 메타 — 막지 않고 사후 검토 표시. (3) 결정 대기 건은 `pending_decisions.json`(id·옵션·추천·되돌리기)로 구조화, 마크다운 보고서는 병행 유지.
- 편차: 실제 에스컬레이션 사유 분포 데이터가 없어(로컬 pending 비어 있음) 코드 분석 기반 완화이며, 운영 데이터 쌓이면 재조정.

## ADR-066: 스윕 재시도·페이싱 대체 한도 완화 (2026-11-24, BACKLOG AP-A4)

- 문제: 스윕의 일시 실패가 곧 sweep_failed 로 사이클을 끊고, 사유도 stderr 마지막 한 줄뿐이라 원인 파악이 어려웠다. 5시간 관측이 없을 때의 대체 한도(6회·$8)가 빡빡해 루프가 자주 멈췄다.
- 결정: 스윕 1회 재시도(재실패 시 stderr 끝 3줄 포함), 대체 한도 10회·$12 로 상향 + `settings.tunable` 로 관제에서 덮어쓰기.
- 편차: 새 한도는 실측이 아닌 추정값 — 실제 사용량 데이터로 재조정.

## ADR-067: 오토파일럿 관제 콘솔 — 호스트 서비스 + Cloudflare Access (2026-11-25, BACKLOG AP-C)

- 문제: 진행상황·정지/재개·타이머·결정 대기를 파일로만 확인해야 했다.
- 결정: stdlib http.server 단일 프로세스(Flask 와 분리, 127.0.0.1:8765)를 systemd user 서비스로 상시 구동하고, 외부 접근은 cloudflared 터널 + Cloudflare Access(인증은 앱 밖). 컨테이너가 아닌 호스트 서비스인 이유는 systemd 타이머·STATE_DIR·프로세스 종료를 직접 다뤄야 하기 때문. 쓰기는 JSON content-type + Origin 일치 + 락 + 감사 로그. 일시정지=현재 단계 완료 후 다음 단계부터 정지, 즉시 중지=STOP + 등록 PID 종료.
- 편차: 실제 터널·Access 앱 생성은 사용자 수행(가이드만 제공). 인증 없는 앱이므로 Access 미설정 상태로 외부 공개 금지.

## ADR-068: 오토파일럿 버전 사이클 — 결정적 오케스트레이터 + 무상태 역할 (2026-11-25, BACKLOG AP-V)

- 문제: 감사 루프가 결함 수정만 반복해 비전·버전 단위의 방향이 없고, 에이전트가 읽을 문서 구조도 정의되지 않았다.
- 결정: (1) `loop.py` 를 확장한 단일 결정적 오케스트레이터가 단계 전이를 맡고, 역할(steward·planner·designer·developer·verifier·auditor·deployer)은 무상태 모델 호출. 사이클: plan → design → dev/test/deploy → 감사 반복 → 안정화 게이트 → 비전 개정 제안 → 다음 버전 plan. (2) 문서 트리 `v0.3/data/releases/<버전>/`(PLAN·initiatives/<INI>/DESIGN), 비전은 `VISION.md`; `docs_ctx` 가 역할별로 프롬프트에 주입. (3) 안정화 게이트 = 큐 비음 + 연속 2라운드 신규 결함 0 + 테스트 통과 + 최대 라운드 상한. (4) 버전 계획·이니셔티브 목록·VISION 개정은 항상 사용자 승인(AWAIT_DECISION). steward 는 diff 제안만. (5) 관제 콘솔 역할 패널: 역할별 일시정지(ROLE_PAUSE, 재개 시 단계 유지)·건너뛰기·재실행.
- 결정(사용자, 2026-11-25): 치명 결함은 버전 작업보다 먼저. 감사·검토가 finding 에 `critical`(데이터 손실·보안·핵심 기능 불능·잘못된 건강/훈련 수치)을 표시 → propose 가 큐 메타 `critical:true` 로 기록 → `queue.next_runnable` 이 파일 순서보다 먼저 집고, plan·idesign 단계는 열린 치명 항목(queued·in_progress·review·failed)이 있으면 develop 으로 되돌리며(`loop.step`), 안정화 게이트도 통과시키지 않는다(`orchestrator.critical_open`). 사용자 결정 대기(needs_decision) 치명 항목은 작업할 수 없으므로 되돌림에서만 제외(게이트는 열린 항목으로 계속 막음). 라운드 상한(MAX_ROUNDS) 안전판은 치명 항목보다 우선.

## ADR-069: 감사 루프 failed 의미 재정의 — 모델의 결정 요청은 실패가 아니라 질문 (2026-11-25, BACKLOG AP-FAIL)

- 문제: develop 에서 `failed` 가 된 5건 전부가 실제로는 모델이 DECISIONS.md 에 새 결정을 요청한 것이었다. failed 는 어떤 경로로도 재시도되지 않고 사유도 없어 묻혔고, 단순 queued 복귀는 같은 질문으로 재실패, done 은 개발을 건너뛴다.
- 결정: (1) 결정 요청은 `needs_decision` + 카드(`fail_kind=asked`, `fails` 미증가), 질문 상한 `ASK_LIMIT=2` 초과 시 failed(`asked_loop`). (2) failed 에 `fail_kind`(verify·env·exec·sync·asked_loop)·`fail_reason` 기록, 종류별 선택지 카드(sync 는 재시도 없음). (3) 카드 선택은 action 으로 처리 — 선택지 본문·의견이 scope 에 반영되고 `answered` 가 프롬프트에 주입돼 같은 질문을 재작성하지 않는다. 이미 구현됨·폐기는 `done` + `resolution`(새 stage 없음). (4) 기본 verify 는 `.venv/bin/python -m pytest tests/ -q`(ENV-1). (5) 콘솔은 blocked(failed)와 attention(needs_decision·review)을 분리해 "막힌 항목 N건" 을 표시한다.
- 설계: `v0.3/data/phase-7-ui-renewal/DESIGN-AUDIT-FAILED-HANDLING.md`. 기존 failed 5건은 이행 스크립트로 1회 재분류(사용자 지시 시 실행).

## ADR-070: 누락 의존성은 결정 카드로 묻고, 승인 시 설치 후 재큐잉 (2026-11-27, AUD-b07b25)

- 문제: 설계자가 설치되지 않은 러너(`npx vitest`)를 verify 로 지정 → 개발자 테스트가 `npm run check` 를 깨뜨려 3회 맹목 재시도 후 failed. 진짜 오류가 svelte 경고 ~51줄에 묻혔다.
- 결정(사용자): (1) verify 가 `Cannot find module`/`No module named` 로 실패하고 환경 복구로 안 풀리면 설치 여부 결정 카드(A 설치·재큐 / B verify 재시도 / C 폐기)를 등록한다. (2) 승인 시 `dep_install` 이 허용 목록 방식으로 설치하고 attempts=0 으로 재큐잉한다. 설치 실패는 failed(env). (3) `verify_doctor.lint` 와 triage 설계 규칙이 미설치 러너(vitest·jest·mocha)를 큐 진입 전에 거른다. (4) 실패 사유는 오류 줄을 먼저 두고 warn/hint 줄은 제외한다.

## ADR-071: verify 실패는 진단별 결정 카드로, develop/test 단계는 실시간 구분 (2026-11-27, AUD-0eeb77·AUD-3bc2ad)

- 문제: 자동 재시도가 끝난 verify 실패가 선택지 없는 '실패' 카드로 결정함에 올라왔다. 또 verify 가 develop 단계 안에서 돌아 develop·test·done 로그가 한 시각으로 찍혔고 현황판도 두 단계를 구분하지 못했다.
- 결정(사용자 승인): (1) 재시도 소진 시 진단(real|absence_hit|missing_target|usage)별 선택지가 있는 `verify_decision` 카드를 등록하고 항목은 needs_decision 이 된다. `real` 도 자동 재시도 후에는 콘솔 액션(지시 추가 재시도·실패 출력 첨부·verify 수정·폐기)을 준다. (2) `retry_note`/`add_target` 액션을 consume 에 추가. (3) verify 시작·종료를 실제 시각으로 `progress.mark`·`test_start` 이벤트로 남기고, 실행 중에는 `verify_state.json` 으로 콘솔 파이프라인이 test 단계를 진행중으로 표시한다. (4) `decisions.append(fresh=True)` 로 같은 id 의 적용 완료 기록을 대체한다.

## ADR-072: verify 부재 검사가 가리키는 scope 밖 파일은 재시도 시 scope 에 자동 추가 (2026-11-28, AUD-0eeb77)

- 문제: `test $(grep … | wc -l) -eq 0` 같은 개수형 부재 검사는 hit 위치를 출력하지 않아 absence_hit 로 진단되지 않았고, hit 파일이 scope 밖이면 모델이 고칠 수 없어 3회 실패 후 결정 카드로 올라왔다.
- 결정(사용자 승인): (1) 개수형 부재 검사도 absence_hit. (2) `hit_target` 이 내부 grep 을 재실행해 scope 밖 hit 파일을 찾고, 재시도 전에 scope 에 자동 추가한다. (3) 추가할 대상이 없으면 조기에 결정 카드. (4) develop 완료와 verify 통과를 한 줄 로그로 합치고 test 단계 시작 로그는 남기지 않는다(flow.py 는 verify_state 로 4단계 표시 유지).

## ADR-073: 웰니스 코어 값의 출처는 값을 쓰는 시점에 항목별로 기록한다 (2026-11-29, AUD-96df8d)
- 배경: `daily_wellness` 는 Garmin·Intervals 값을 한 행에 병합하고 출처를 남기지 않아 화면이 '출처 미상'이었다. AUD-10007c 의 "스키마 변경 없음" 결정을 사용자 확정으로 바꾼다.
- 결정: v52 `daily_wellness_source(date, column_name, provider)`. 컬럼 추가 대신 별도 테이블(항목이 늘어도 스키마 불변). 기록은 `src/utils/wellness_source.py` 한 곳, 실제로 쓴 값만. provider 모르는 쓰기는 옛 출처 삭제. 병합 우선순위는 불변.
- 과거 데이터: `scripts/backfill_wellness_source.py` — 원본 응답에 그 항목 값을 가진 서비스가 하나뿐인 날만. 값 비교 추정 금지. 기본 dry-run.
- 함께 수정: Garmin 체중이 없는 `source` 컬럼 조건 때문에 저장되지 않던 버그 → upsert(overwrite).
- 가드: `tests/test_wellness_source_guard.py` — 새 직접 쓰기 SQL 은 실패.

## ADR-074: 앱과 콘솔은 폴더·지침·작업 내역·메모리를 나눈다 (2026-11-29, SEPARATION-STEP0)

- 배경: 한 프로젝트에서 앱 개발과 콘솔 개발의 지침·작업 내역·메모리가 섞였다.
- 결정(사용자): `RunPulse` = 앱 개발+운영, `RunPulse-console`(구 `RunPulse-p0`) = 콘솔·감사·오토파일럿 개발+실행. 콘솔 작업 내역은 `docs/ops/`, 폴더 역할은 `CLAUDE.local.md`(git 제외). 무인 claude 실행은 개인 설정·외부 연결·자동 메모리를 싣지 않는다(`scripts/autopilot/isolation.py`). 워크트리 패키지는 콘솔 폴더에서 링크한다.
- 다음: 작업자 격리(컨테이너) → 자동 배포 → 운영 도구 저장소 분리. 오토파일럿·콘솔은 분리 뒤 재설계 예정.

## ADR-080: 콘솔 저장소를 분리하고 앱 지침을 역할로 나눈다 (2026-11-30, SEPARATION-R3)

- 배경: 앱 브랜치에 콘솔 코드·테스트·작업 내역이 함께 있어 앱 작업과 콘솔 작업이 섞였다.
- 결정(사용자): 콘솔은 별도 저장소 `~/projects/RunPulse-console`(새 이력)에 둔다. 앱에서는 콘솔 코드·테스트·`docs/ops`·`check_docs` #21·#22 를 일반 커밋으로 제거한다(이력은 고치지 않음).
- 두 저장소의 계약은 앱의 `scripts/synth_smoke`(합성 데이터·서버, `screen_samples.py` 의 화면 샘플 값)와 의존성 목록 파일이다.
- 지침: 모두에게 적용하는 것은 `CLAUDE.md`·`.claude/rules/`, 대화형 세션 것은 `.claude/session-rules.md`(git 밖 `CLAUDE.local.md` 가 불러옴).
- 옛 오토파일럿 큐·`DECISIONS.md` 는 갱신 종료. `BACKLOG.md`·`LATER.md`·`DONE.md` 는 콘솔 작업 목록이 생기면 옮기고 폐지한다.
- ADR-074 의 폴더·브랜치 구성은 이 결정으로 바뀐다. ADR-075~079(작업자 실행기)는 콘솔 저장소 `docs/decisions.md` 에 있다.

## ADR-081: 작업 목록 파일을 폐지하고 콘솔을 원본으로 한다 (2026-11-30, SEPARATION-R4)

- 배경: 앱의 열린 항목 42건을 콘솔로 옮겼다(ADR-080 의 후속). 목록이 두 곳에 있으면 갈라진다.
- 결정(사용자): `BACKLOG.md`·`LATER.md`·`DONE.md` 를 삭제한다(이력은 git). `check_docs` #1 을 없앤다.
- 대화형 세션은 사용자가 지시한 작업만 하고, 직접 지시한 일은 등록하지 않아도 된다. 처리한 콘솔 항목의 완료는 사용자가 콘솔에서 표시한다(콘솔 OPS-008). 규칙의 원본은 `.claude/session-rules.md`.
- 설계 번들의 `LATER.md` 참조는 콘솔 항목 ID 로 바꾼다. 결정표·검토·진행 기록과 옛 큐의 언급은 당시 기록으로 둔다.

## ADR-082: 테스트는 실데이터에 닿지 않는다 (2026-12-01, SEPARATION-R5B)

- 배경: 운영 폴더에서 `check_docs`·pytest 를 돌리면 실데이터가 바뀔 수 있었다(합성 데이터로 재현). `bg_sync` 가 import 때 동기화 원장을 닫았고(`default` 는 진행 중인 작업 포함), 테스트가 사용자 DB 이행·자동 동기화 시작·계정 DB 쓰기·사용자 폴더 생성을 했다.
- 결정(사용자):
  - 원장 정리는 앱 시작(`create_app`) 때 `cleanup_on_startup()` 으로 한 번, 자동 동기화 전에 한다. import 만으로 파일·DB 를 바꾸지 않는다.
  - conftest 가 수집 전에 데이터·설정 루트를 세션 임시 폴더로 바꾸고, 저장소의 `data/`·`config.json`·`.env`·`.mcp.json` 접근은 실패시킨다(`tests/data_guard.py`).
  - 실데이터를 읽던 테스트(`test_integration_realdb.py`, `test_phase1_schema.py` 의 실 DB 클래스)와 실 DB 픽스처는 지운다.
- 한계: 가드는 pytest 프로세스 안만 본다(하위 프로세스는 막지 않는다). 실데이터의 값 범위와 이행 뒤 데이터 보존은 더는 테스트가 확인하지 않는다.

## ADR-083: AI 코치 엔진과 MCP 서버는 컨테이너에서 실행한다 (2026-12-01, SEPARATION-R5)

- 배경: 코치 엔진(`src.ai_worker`)은 호스트 서비스였고 MCP 서버를 호스트에서 띄웠다. docker 그룹이라 앱 코드가 서버 전체에 닿을 수 있었고, 인증 없는 콘솔 API 도 부를 수 있었다. 앱 코드 자동 배포를 켜기 전에 옮겨야 한다.
- 결정(사용자):
  - compose 서비스 `ai-engine`·`ai-proxy` 를 `docker-compose.yml` 에 두어 앱과 함께 띄운다. 구성·설치는 `deploy/ai-worker/README.md`.
  - 외부 접속은 전용 내부망(isolated)과 전용 프록시로 `api.anthropic.com:443` 만. 프록시는 콘솔 실행기의 것을 복사해 따로 관리한다.
  - Claude 토큰은 앱 전용으로 발급해 파일로 읽기 연결하고, CLI 환경에만 넣는다(`CQ_TOKEN_FILE`).
  - 연결하는 데이터는 대상 사용자 폴더 하나다. AppArmor 허용 목록(`runpulse-ai-engine`)이 앱 폴더에서 `src` 와 `running.db`(-wal·-shm·-journal)만 열게 한다. 덮기(마스크)는 새로 생기는 파일을 못 가려 쓰지 않는다.
  - 대화형 세션의 MCP 도 같은 이미지·규칙의 망 없는 일회용 컨테이너로 실행하고, 설정은 저장소 밖(홈의 local 범위)에 둔다. `.mcp.json` 의 자동 승인은 없앤다.
  - gunicorn 관리 소켓은 끈다(`--no-control-socket`).
- 함께 고친 것: `--resume` 한 세션을 CLI 가 찾지 못하면 새 세션으로 이어 간다. 전에는 `error_during_execution` 결과를 폴백으로 보지 않아, 세션 파일이 정리·이전된 코치 스레드가 계속 실패했다.
- 한계: 앱(웹) 컨테이너는 인터넷이 열려 있고 같은 데이터를 가진다. 앱 컨테이너가 앱 폴더(compose 파일 등)를 쓸 수 있는 범위의 제한은 후속 작업이다. 코치 엔진의 코드는 토큰과 대상 사용자의 `running.db` 에 접근한다.
- V2-AI-CLAUDE-QUEUE 의 "호스트 systemd 워커" 구성은 이 결정으로 바뀐다. `deploy/runpulse-ai-worker.service` 는 되돌리기용으로 남긴다.


## ADR-084: 코치 답은 밀리지 않고, 조회는 쓰기를 기다리지 않는다 (2026-12-01, SEPARATION-COACH-1)

- 배경: 답 도중 진행 기록이 `database is locked` 로 실패하면 턴만 버리고 상주 프로세스가 남았고, job 이 60초 뒤 다시 실행돼 이후 모든 답이 한 칸 밀렸다(재현). 동기화 뒤 재계산은 `running.db` 쓰기 잠금을 길게 쥔다. 화면 조회 요청도 DB 에 쓰고 있어 잠금 중에는 요청마다 5초, Today 계열은 35초를 기다렸다(합성 데이터 측정).
- 결정(사용자):
  - 코치 질문은 Claude 에 한 번만 보낸다. 정체 회수는 코치 job 을 다시 넣지 않고 `failed(stale)` 로 끝낸다.
  - 답을 끝까지 받지 못한 상주 프로세스(오류·중단·마감·예외)는 끝낸다. 결과를 못 받은 세션은 재개하지 않는다. 다음 질문 전에 앞 턴의 출력이 남아 있으면 새 세션으로 잇는다.
  - 진행 기록·취소 확인은 잠금을 기다리지 않고, 실패해도 턴을 끊지 않는다. 결과 저장은 잠금이 풀릴 때까지(15분) 다시 한다.
  - 요청마다 하던 스키마 보정은 버전이 낮을 때만 한다(`ensure_schema_current`). 테이블·뷰 보정은 기동 때 한다.
  - 대표값(`is_primary`)은 바뀐 것만 쓴다. 전체 확인이 쓰기 잠금을 만들지 않는다.
  - Today 지연 갱신은 쓰기 잠금을 바로 못 잡으면 건너뛰고 저장된 값을 보여 준다.
- 한계: 앱의 질문 접수·답 저장은 아직 `running.db` 에 써서 긴 잠금 중에는 실패할 수 있다(코치 전용 DB 분리에서 해결). 체크인·계획 저장 같은 다른 쓰기도 잠금 중에는 기다리거나 실패한다. 재계산 자체의 잠금 구간은 그대로다.

## ADR-085: 코치 대화·AI 작업 기록은 coach.db 에 두고, 화면 상태는 서버 상태와 같다 (2026-12-01, SEPARATION-COACH-2)

- 배경: 동기화 뒤 재계산이 `running.db` 쓰기 잠금을 길게 쥐면 질문 접수·답 저장이 실패했다(ADR-084 의 한계). 화면은 대기 중에도 "답변 작성 중"이었고, "계속 기다리기"는 화면만 닫혔으며(서버 시한 10초·120초), "규칙 답변 받기"는 AI 작업을 멈추지 않았고, 앱(웹)이 다시 뜨면 진행 중이던 답이 버려졌다.
- 결정(사용자) — 저장:
  - 코치가 쓰는 7개 표(`chat_threads`·`chat_messages`·`coach_consent`·`ai_jobs`·`ai_sessions`·`ai_worker_state`·`ai_outputs`)를 사용자 폴더의 `coach.db` 로 옮긴다(판 53). 앱(웹)은 붙여 쓰고(ATTACH), 큐·코치 엔진은 직접 연다. 이전이 끝나기 전에는 어느 쪽도 열지 않는다.
  - 이전은 `running.db` 쓰기 잠금 안에서 복사·대조한 뒤 옛 표를 `<표>_pre_coach` 로 남긴다(삭제는 따로 승인). 사용 중인 `coach.db` 는 덮어쓰지 않고, 코치 엔진이 켜져 있으면 옮기지 않는다. 되돌리기는 `scripts/coach_db_rollback.py`.
  - 코치 엔진의 접근 규칙은 `running.db` 읽기(`rk`), `coach.db` 쓰기.
- 결정(사용자) — 화면·서버 상태:
  - 대기 중(앞 질문·배경 작업·코치 엔진 응답 없음) / 데이터 확인 중·답 작성 중 / 오래 걸려요(처리 중 20초 무소식) / 중단하는 중 / 중단됨 / 실패 + 이유 / 완료. 화면은 저장된 job 상태를 그대로 보인다.
  - 상한은 질문을 보낸 때부터 10분(대기 포함). 대기·느림만으로 포기하거나 다른 AI 로 넘기지 않는다.
  - 자동 전환은 확실한 실패(코치 엔진 꺼짐·사용 한도·오류)일 때, "실패 시 다른 AI 로 재시도"를 켠 경우의 다른 AI 까지만. 아니면 "실패 + 이유"와 [다시 시도]·[규칙 답변 받기] — 규칙 답변을 자동으로 붙이지 않는다. AI 를 부를 수 없는 설정(규칙 선택·미설정·미동의)은 지금처럼 규칙 답변.
  - 보낼 때 코치 엔진이 이미 응답 없으면(20초) 바로 실패. 보낸 뒤 대기 중에 응답이 없으면 상한까지 기다리고, 처리 중 60초 무응답이면 실패.
  - 중단·규칙 답변은 AI 작업이 멈춘 것을 확인한 뒤 끝난다.
  - [규칙 답변 받기]로 받은 답은 "규칙 답변 (직접 선택)"(사유 `user_skip`)으로 표시한다. "규칙 답변 (AI 끔)"은 설정에서 끈 답이며, 이미 저장된 답의 표시는 바꾸지 않는다. 실패한 답의 버튼은 두 개뿐이고 "원인 보기" 링크는 두지 않는다.
  - 앱(웹)이 다시 뜨면 저장된 job 에 다시 붙는다(다시 보내지 않는다). job 이 없던 답은 "중간에 끊김" 실패.
  - 지표 재계산과 겹친 답에는 "재계산 중에 만든 답"을 표시한다.
  - 처리 순서는 코치 질문 → 사용자가 누른 작업(상세 분석·계획 초안·연결 확인) → 배경 작업. 처리 자리 2개 중 1개는 코치 질문용이고, 같은 대화의 다음 질문은 앞 질문 뒤에 처리한다. 상세 분석 답은 코치 답과 같은 화면 상태를 쓴다(실행 시한 240초).
- 한계: 체크인·계획 저장처럼 코치 밖의 `running.db` 쓰기는 잠금 중에 여전히 기다리거나 실패한다. 서버에서 명령으로 돌린 재계산은 표시에 잡히지 않는다. 앱(웹)이 다시 뜨면 다른 AI(HTTP) 호출 중이던 답은 실패가 된다.
- ADR-083 의 접근 규칙(`running.db` 쓰기)과 ADR-084 의 120초 코치 시한은 이 결정으로 바뀐다.


## ADR-086: 배포 적용기가 읽는 로컬 전용 상태 주소 `/ops/status` (2026-12-02, SEPARATION-R6-1)

- 배경: 콘솔의 배포 적용기(R6-6)는 적용 조건("동기화·재계산·AI 작업 없음")과 시작 확인("새 커밋·DB 판")을 앱에 물어야 한다. 호스트가 `data/` 의 sqlite 를 직접 열면 안 되고, 앱은 CF Access 인증 뒤에 있으며 호스트가 부를 수 있는 기존 길(CF 서비스 토큰)은 `config.json` 의 비밀이 필요하다.
- 결정(사용자 "모두 권고대로", 2026-12-02):
  - **주소 `GET /ops/status`**(`/api/v1/` 밖 — 오류 봉투·Origin 관문과 얽히지 않는다). **로컬 전용 관문**: `Cf-*`·`X-Forwarded-*`·`X-Real-Ip`·`Forwarded`·`True-Client-IP` 헤더가 하나라도 있거나 요청 주소가 루프백·RFC1918·IPv6 루프백/ULA 가 아니면 알 수 없는 경로처럼 **404**. 파이썬 `is_private` 는 문서용·링크 로컬 대역까지 포함해 쓰지 않고 대역을 명시한다. 새 비밀·compose 변경 없음. Cloudflare 가 프록시한 요청에는 `Cf-Ray` 가 항상 붙고 클라이언트가 지울 수 없다는 점이 전제다(배포 뒤 공개 주소로 404 인지 사용자가 확인).
  - 인증 미들웨어는 이 경로를 건너뛴다: `public_paths._PUBLIC_EXACT`(registry), `auth_cf`(legacy), `app._ensure_user_db_migrated`. 건너뛰는 대신 위 관문이 막고, 다른 경로의 인증은 그대로다. Cloudflare 를 거친 로그인 사용자도 이 주소는 404.
  - **응답은 집계만, 사용자 식별 값 없음**: `commit`(프로세스가 코드를 읽을 때의 폴더 HEAD)·`head`(지금 폴더 HEAD)·`branch`, `schema_version`(코드)과 `db_versions`(사용자 `running.db` 의 `user_version` 최소·최대·사용자 수·못 연 파일 수), `busy`(사용자 `sync_jobs.db` 의 동기화·재계산 pending/running, `coach.db` 의 AI 작업 queued/running 합), `threads`(프로세스의 `bgsync-*`·`recompute-*` 스레드), `started_at`·`uptime_sec`.
  - DB 는 `mode=ro` 로 0.5초만 기다려 읽고 못 열면 `unreadable` 로 센다(호스트가 판단). 파일이 없거나 표가 없으면 0. 아무것도 쓰지 않는다. 앱 컨테이너에는 git 이 없어 `.git`(worktree 의 `.git` 파일 포함)과 `packed-refs` 를 직접 읽고 못 읽으면 빈 값이다.
- 한계: `commit` 과 `head` 가 다르면 폴더는 새 커밋인데 프로세스가 아직 옛 코드(재로드 전)라는 뜻이다. 지금 이 주소를 부르는 것은 없다(R6-6 적용기가 쓴다). 이 주소를 쓰는 요청은 `docker` 포트 매핑(`80:18080`)을 거쳐 사설 주소로 보인다.
- 보완(2026-12-03, R6-1 후속): `coach.db` 경로는 파일 이름을 박지 않고 `db_coach.path_for(running.db)` 로 얻는다(이름 규칙은 `db_coach` 한 곳). 전체 pytest 의 `test_every_module_with_coach_sql_attaches`(ADR-085 소스 점검)가 문자열로 박은 `coach.db` 를 잡았다. 응답 형식·동작은 그대로이고 점검 허용 목록은 늘리지 않는다.
