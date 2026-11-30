# DONE — 완료된 버그

- **[SEPARATION-APP]** 콘솔 코드·테스트·작업 내역을 앱에서 제거하고 지침을 분리(2026-11-30). 화면 샘플 값 표는 `scripts/synth_smoke/screen_samples.py`. ADR-080.
- **[V2-IMPL]** v2 점검 구현 S0~S6 완료·사용자 확인(2026-11-29) — 아이콘·새 버전 알림(S3-10), 구현 세부(S4-5~S4-9) 확정(S4-7 의 cirs/tsb 신선도 규칙은 미결 → BACKLOG). 기록 `v0.3/data/phase-7-ui-renewal/design-2026-10/decisions-table.md`.
- **[AUD-96df8d]** 웰니스 코어 값 출처(2026-11-29) — 스키마 v52 `daily_wellness_source`, 값을 쓸 때만 항목별 provider 기록·웰니스 상세/게이지 입력 배지, 백필 스크립트(기본 dry-run), Garmin 체중 미저장 버그 수정. ADR-073.
- **[AUD-MANUAL-18]** 오토파일럿 미완 감사 항목 직접 구현(2026-11-29) — 히어로 상태 3종·CTL 기준일·플랜 기준값·Tanda 근거·훈련 이야기 근거 링크·출처 배지(웰니스·게이지·심박 근거)·수면 카드 링크. AUD-6aa0c3 터치 대상 24px 하한(`.tap-min`)·검사 `tap_targets.mjs`. 상세: phase-7 DECISIONS.md
- **[V2-AI-CLAUDE-QUEUE]** 호스트 워커 `claude -p` 영속 세션 큐(E1~E5) 완료(2026-11-21, E4-f 운영 확인 사용자 완료) — 코치·이행·내러티브·플랜 초안(opus)·오늘 상세 분석·지표 안내 사전 생성, AI 분석을 코치 스레드로 통합, `ai.fallback_order`. 설계 `v0.3/data/phase-7-ui-renewal/DESIGN-V2-AI-CLAUDE-QUEUE.md`.
- **[AUDIT-SERVICE-LAYER]** 서비스 계층 감사·v1 퇴역 완료(2026-11-21 확인) — 0~3단계(S4-89~91)·4단계(S4-92 테스트 전용 함수, S4-98 `ai_parser`·`ai_schema`·`replanner`·`sync_cli`·`unified_view`, S4-99 `analyze.py`·analysis 퇴역, S4-97 `/connect/garmin*` 퇴역) 모두 반영. 운영 접근 로그에 퇴역 v1 URL 호출 0건. 유지: `plan.py` CLI.
- **[V2-AUDIT-INDIV]** v2 점검 개별 버그 161건 처리 완료(2026-11-21, 추천안 일괄) — 배치 T·A·M·D·P·C·E·S 전부 처리. 의도적 미변경: S-18 start_time 형식 혼재(데이터 재작성 없이 읽기 시 환산 S-17 유지), E-20 초대 mailto(기본안 유지). 미검증: T-01 주간 스트립 시각 확인(플랜 있는 DB 필요) — 플랜 있는 화면 점검 때 함께 확인. 기록 `ux-review-2026-10/08-supplement.md`.
- **[ADJUSTMENT-SOURCE-CRS-LABEL]** 조정 근거 복수 신호 확장 — v37(source 11종·signals_json)·`adjustment_signals`·`adjuster_v3`·빈도 롤백(ADJ-1~24, 커밋 20acc7e2·55529eb0·bcf50015)으로 이미 구현돼 있어 BACKLOG 항목만 정리(2026-11-20 확인).
- **[RUN-TYPES-SSOT]** 러닝 판정 사본 10여 곳·`LIKE '%running%'` 을 `activity_types.RUN_TYPES/RUN_SQL` 로 통합, HIIT 비러닝(사용자 결정, ADR-062). 운영 반영 후 지표 재계산 필요.
- **[VDOT-NAMES]** 재계산 비교표·프로필 자가추정이 없는 `vdot` 를 조회하던 결함 — 대표 VDOT = 일별 `race_pred_vdot` 로 결정(사용자 위임, ADR-061). `TRACKED`·`profile_service` 이름 교정, `vdot` 그룹에서 폐기된 `vdot_adj` 제거, 사전·설명 갱신(2026-11-20).
- **[TEST-PLAN-CREATION-DATE]** `test_created_plan_follows_periodization_and_ends_on_race` 주 수 불일치 — 실행 날짜 의존(하드코딩 날짜) 테스트였고 S4-93(2026-11-12)에서 원인 수정, 전체 스위트 통과로 해소.
- **[BUG-DASHBOARD-INCLUDE-WEEKLY]** `views_dashboard.py` `run_for_date(include_weekly=False)` 잘못된 파라미터 제거 → `run_for_date(conn, today)`.
- **[BUG-WORKOUT-TYPE-COLUMN]** 앱 AI 코치 컨텍스트가 `workout_type_classified`를 `numeric_value`에서 읽어 항상 비던 버그 — `text_value`로 수정(`chat_context_builders.py` 2곳, `chat_context_rich.py` 3곳) + 회귀 테스트. 오토파일럿 P7-FIX-CHAT-WORKOUT-TYPE (2026-09-26).
- **[AI-CHAT-TOOL-PROMPT]** `_TOOL_SYSTEM_TEXT`에 누락된 `get_training_summary`·`get_activity_laps`·`compare_workout_sets` 추가 + 모든 도구 이름 포함 검증 테스트. 오토파일럿 P7-FIX-CHAT-TOOL-PROMPT (2026-09-26).
