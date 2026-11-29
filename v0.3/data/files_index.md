# RunPulse 파일 인덱스

> 자동 생성 (`python3 scripts/gen_files_index.py`) — 수동 편집 금지
> 디렉토리 설명 변경: 해당 `__init__.py` docstring 수정 후 재생성
> 파일 설명 변경: 해당 `.py` 모듈 docstring 수정 후 재생성

## `src/services/`

> 서비스 레이어 — Phase 5(읽기 전용 3개) + Phase 7 D5 확장(today/coach 추가, 3개는 스텁).
> 
> DB에서 데이터를 읽어 가공된 dict를 반환한다. 원칙은 읽기 전용이지만, Today의
> save_checkin()과 Coach의 스레드/메시지 저장은 명시적 예외다(07-migration-roadmap.md
> Phase 7a). 첫 번째 인자는 항상 sqlite3.Connection. 반환값은 dict (snake_case 키).
> 단위 변환 하지 않음 — SI 그대로 반환.
> 
> 파일: context_episodes·illness_consent·context_episode_delete·context_autodetect·context_today·adjustment_signals_context(S5-13 컨텍스트 신호: 질병·이동·고지대, ADR-035 v3) / activity_service·dashboard_service·wellness_service(Phase 5, 구현 완료) /
> today_service·coach_service(Phase 7a, 구현 완료) / metrics_service·plan_service·
> data_service(Phase 7b~7d 스텁). story_service(+story_period·story_stats): 월·주·블록 Story
> (REVIEW-03, 00-diagnostic-and-direction.md §5.1). milestone_service(조회·동기화 탐지)·milestone_events(기록·삭제 원시)·
> milestone_hooks(출처별 훅: 대회 결과·목표·대회 등록·재계획·질병/부상) — 사용자 사건 마일스톤(ADR-057).
> ai_wording: 규칙 문구 AI 다듬기 공통 계층(표면 선언·캐시 조회·백그라운드 생성·건강 익명화, ADR-059).
> 
> 설계 문서: v0.3/data/phase-5-impl/01-service-layer.md,
> v0.3/data/phase-7-ui-renewal/06-data-layer-extensions.md (D5)
> 의존: src/utils/db_helpers.py, src/utils/metric_registry.py, src/ai/chat_engine.py(Coach)
> 주의: metric_store 조회 시 is_primary=1 필터 필수. CalcContext는 사용하지 않는다
> (ADR-009는 Calculator 전용, 서비스 레이어와 다른 레이어).

### `_narrative.py` (232줄) — 내러티브 생성 헬퍼 — today_service.get_today_narrative() 전용.

- functions: month_date_range, peak_ctl_in_range, query_metric, sleep_trend, build_evidence, build_narrative_prompt, empty_month_text, attach_drill, get_narrative_cache, set_narrative_cache, rule_narrative

### `activity_counts.py` (20줄) — 활동 건수 단일 정의 (HSR-12 (a), NRA SSOT) — canonical 전체·러닝 계열·소스별 수신.

- functions: activity_counts

### `activity_detail_service.py` (260줄) — Phase 5 서비스 레이어 - 활동 상세 조회.

- functions: get_activity_detail

### `activity_display.py` (37줄) — 활동 표시 계약 — 스포츠 군별로 보일 거리·페이스·시간·대체 셀 결정 (ADR-051 NRA-3/4/5).

- functions: build_display

### `activity_feedback_service.py` (106줄) — 활동별 주관 입력(RPE·통증·메모) 저장 서비스 — activity_feedback(ADR-022).

- class **FeedbackError**: 없음
- functions: validate, get_feedback, put_feedback, delete_feedback, feedback_for_activities

### `activity_gpx.py` (67줄) — 단일 활동 GPX 1.1 생성 — activity_streams 의 위치 점이 가장 많은 그룹 구성원을 사용(ADR-022). DB 쓰기 없음.

- class **NoGpsError**: 없음
- functions: build_gpx

### `activity_impact_service.py` (137줄) — 활동 상세 임팩트 — CTL Δ·유사 활동 비교·레이스 맥락.

- functions: get_activity_impact

### `activity_impact_wording.py` (157줄) — 활동 상세 '이 러닝의 의미' 문장 — 규칙 줄(서버 생성)과 AI 요약 표면 (ADR-059 1단계).

- functions: impact_lines, facts, snapshot_basis, item, attach, collect

### `activity_list_filters.py` (128줄) — 활동 목록 필터·정렬 SQL 조립 (UX 리뷰 20 §7-2 ④, B-3 공용).

- functions: parse_args, like_pattern, sport_types, build_where, order_clause

### `activity_list_rows.py` (80줄) — 활동 목록 행 부가 필드 — workout_class·display_title·load·is_race (UX 리뷰 20 §7-2 ④).

- functions: is_generic_name, display_title, enrich_rows

### `activity_list_summary.py` (124줄) — 활동 목록 facets·주간 요약 (UX 리뷰 20 §7-2 ⑤, B-3).

- functions: get_facets, get_summary

### `activity_service.py` (180줄) — Phase 5 서비스 레이어 - 활동 데이터 조회.

- functions: get_activity_list, activity_exists, get_activity_streams, get_activity_streams_meta, get_activity_trend

### `activity_similar.py` (97줄) — 활동 상세 '비슷한 활동' 비교 — 같은 코스 → 같은 유형 → 비슷한 거리 순으로 기준을 고른다.

- functions: find_similar

### `activity_source_links.py` (29줄) — 활동의 원본 서비스 페이지 링크 — 그룹 구성원마다 (source, source_id)로 URL 구성. 외부 호출 없음(ADR-022).

- functions: source_links

### `activity_splits.py` (155줄) — 활동 상세 S1 — km 스플릿·요약 시계열(series) 서버 계산.

- functions: cumulative_distance, stopped_flags, compute_splits, series_step_m, build_series

### `activity_summary_extras.py` (148줄) — 활동 상세 S1 부가 필드 — workout_class·environment·hr_zones·source_diffs·verdict.

- functions: pace_cv, build_workout_class, build_environment, build_hr_zones, build_source_diffs, build_verdict

### `adaptation_service.py` (77줄) — 플랜 적응 상태 서비스 — 03e-coach.md 5-F "적응 상태"(ACWR·HRV·주간 피로도). 읽기 전용.

- functions: get_adaptation_status

### `adherence_review.py` (154줄) — 지난주 훈련 이행 리뷰 (V2-AI-CLAUDE-QUEUE E3, adherence_v1) — 규칙 수치를 근거로 LLM 이 해설한다.

- functions: last_week_start, scope_key, build_input, evidence_keys, src_hash, validate, get_cached, generate, review_for_view, generate_in_background

### `adjuster_frequency.py` (67줄) — 조정 제안 빈도·수락률 감시와 v2 자동 롤백 판정 (ADR-035 개정, ADJ §3.13).

- functions: weekly_counts, acceptance_drop, should_rollback, check_and_rollback

### `adjuster_v3.py` (64줄) — 조정 제안 v3 (ADR-035 개정, ADJ §3.7) — 신호 수집 → 트리거 판정 → adjust_todays_plan 형식 제안 dict.

- functions: propose

### `adjustment_labels.py` (21줄) — 조정 v3 트리거 신호의 사용자 표시 라벨 (프론트 adjustmentView.CHIP 과 같은 문구).

- functions: trigger_label

### `adjustment_signals.py` (96줄) — 조정 신호 수집·분류 (ADR-035 개정, ADJ §3.6) — 읽기 전용, 외부 호출 없음. 수집기별 실패는 freshness='missing' 으로 격리한다.

- functions: collect, evaluate

### `adjustment_signals_context.py` (126줄) — 컨텍스트 신호 illness·injury·travel·altitude 수집 (NEW-3·9·19·33·34, ADR-058) — context_episodes(confirmed) 읽기 전용.

- functions: travel_window_days, return_window_days, collect_illness, collect_injury, collect_travel, collect_altitude, collect_context

### `adjustment_signals_race.py` (59줄) — 대회 신호 race_plan 수집 (ADJ §3.4) — race_calendar 의 -14..+21일 대회를 단계(phase)로 정규화한다. 읽기 전용.

- functions: windows_for, phase_of, collect_race

### `adjustment_triggers_v3.py` (88줄) — adjuster_v3 트리거 판정 (ADR-035 개정, ADJ) — 신호 목록 → 단독 OR / 2개 이상 AND 판정. 순수 함수(DB 접근 없음).

- functions: kind_of, triggered, intensity, primary, classify

### `ai_settings_service.py` (182줄) — AI 설정 페이지 서비스 — provider·키 상태·전송 범위·7일 사용량·연결 테스트 (F-DATA-12, ADR-030).

- functions: mask_key, key_state, usage_7d, build_view, key_format_error, validate_patch, apply_patch, test_connection

### `ai_wording.py` (292줄) — 규칙 문구 AI 다듬기 공통 계층 (ADR-059) — 표면(surface)을 선언하면 캐시 조회·백그라운드 생성·검증·건강 익명화를 공통으로 쓴다.

- class **Surface**: kind
- class **Item**: 없음
- functions: register, get_surface, redact_health_text, numbers_ok, validate, src_hash, is_fresh, get_cached, present, gate, build_prompt, parse_items, warm, warm_in_background

### `ai_wording_basis.py` (85줄) — AI 다듬기 재생성 기준(src_hash 근거) — 항목이 선언한 사실만, 반올림해서 해시한다 (ADR-059 D15~D17).

- functions: quantize_value, quantize, default_basis

### `ai_wording_live.py` (89줄) — AI 다듬기 요청 경로 연결 (ADR-059) — 캐시를 읽어 응답하고, 낡았으면 기다리지 않고 백그라운드 생성을 예약한다.

- functions: reset_cooldown, present_or_warm, warm_after_sync

### `archive_service.py` (122줄) — 러닝 아카이브 — 누적 통계·월별 거리·365일 히트맵·개인 최고 기록(읽기 전용).

- functions: get_archive

### `calendar_feed_index.py` (104줄) — 캘린더 구독 토큰 전역 인덱스 (data/calendar_feeds.db) — 발급·재발급·해제·조회.

- functions: index_path, hash_token, issue, get_status, revoke, lookup, touch

### `calendar_feed_service.py` (145줄) — 훈련 계획 ICS 빌더 — RFC 5545 준수, 구조화 열만 노출(자유 텍스트·생체값 제외).

- functions: escape_text, fold_line, default_range, build_ics

### `coach_activity_context.py` (96줄) — Coach 활동 컨텍스트 — `/coach/new?activity={id}` 근거 카드·추천 질문·프롬프트 요약.

- functions: suggested_questions, get_activity_context, activity_prompt_summary

### `coach_async.py` (231줄) — Coach 비동기 답변 실행기 — 워커 스레드·메시지별 이벤트 로그·취소 플래그·SSE 직렬화 (design §6.2, §7.1).

- class **_Run**: emit, finish
- functions: source_text, replay_events, start, cancel, sse, stream

### `coach_consent.py` (48줄) — Coach LLM 전송 동의 저장소 — coach_consent 단일 행(30-coach-chat design §4.3).

- functions: get_consent, save_consent

### `coach_engine_health.py` (171줄) — Coach 엔진 상태 — 메시지별 엔진 라벨, 최근 20개 집계(H0 배너), GET /coach/engine 페이로드.

- functions: model_label, reason_label, failure_history, engine_label, parse_engine, attempt_views, message_engine_view, health_summary, get_engine

### `coach_evidence.py` (284줄) — Coach 답변 근거 v2 (30-coach-chat design §4.4·§7.3) — "이 답변이 실제로 쓴 입력"만 칩으로 남긴다.

- functions: is_drifted, with_current, build_answer_evidence, view_evidence

### `coach_service.py` (281줄) — Phase 7 서비스 레이어 - Coach 스레드 CRUD + AI 호출 래핑.

- functions: get_thread, create_thread, add_message, generate_reply, get_message, regenerate

### `coach_threads.py` (68줄) — Coach 스레드 목록·제목 — coach_service 에서 분리(C-05 페이지 단위·C-11 제목 정리·C-16 정렬 보조 키).

- functions: plain_title_text, derive_title, list_threads, list_threads_page

### `context_autodetect.py` (114줄) — 여행·고지대 자동 감지 (NEW-2·8) — 최근 활동에서 후보(origin='auto', status='candidate')만 만든다.

- functions: detect_travel, detect_altitude, rhr_hrv_question, run

### `context_episode_delete.py` (115줄) — 컨텍스트 에피소드 삭제 연쇄 (NEW-18·28) — 한 트랜잭션, commit 은 호출자.

- functions: delete_episode

### `context_episodes.py` (111줄) — 컨텍스트 에피소드(질병·부상·여행·고도) 저장/조회 (NEW-1~3·9·13·19·22) — '오늘' = reference_today.

- functions: open_episode, confirm, dismiss, close, expire_candidates, list_active, list_all, illness_reconfirm

### `context_today.py` (16줄) — 오늘 화면용 컨텍스트 요약 (NEW-19·22) — 읽기 전용. 진행 중 에피소드·질병 재확인 배너·건강 질문 플래그.

- functions: build

### `dashboard_service.py` (214줄) — Phase 5 서비스 레이어 - 대시보드 데이터 조회.

- functions: get_dashboard_data, get_pmc_chart_data, get_daily_metric_chart

### `data_connect_service.py` (112줄) — 소스 연결·테스트·해제 쓰기 — 키 방식(Intervals·Runalyze)·Strava OAuth 시작·Garmin 위임. 설계: 40 design §2.4·§3.1·§7.3.

- functions: safe_return_to, strava_app_ready, failure_message, test_connection, connect, disconnect

### `data_health_service.py` (33줄) — 데이터 건강 — 부하(TRIMP) 커버리지 등, 지표를 믿어도 되는지 알려주는 읽기 전용 진단.

- functions: get_load_coverage

### `data_service.py` (119줄) — Data 영역(`/v2/data/*`) 읽기 서비스 — 소스 카드·소스 상세·개요 요약·동기화 기록.

- functions: run_dict, runs, sources, source_detail, summary

### `data_settings_service.py` (115줄) — Data 설정 쓰기 — 소스 동기화 on/off, 자동 동기화 설정 (design 40 §7.3).

- functions: set_source_enabled, auto_settings, validate_auto_patch, patch_auto

### `deep_analysis.py` (165줄) — 사용자 요청 심화 분석 (V2-AI-CLAUDE-QUEUE E5-d, deep_v1) — 오늘(또는 지정) 훈련을 opus 가 도구로 조회하며 해설한다.

- functions: scope_key, pick_activity_id, build_prompt, src_hash, split_output, get_cached, generate, start_background, cancel, run_state

### `deep_thread.py` (95줄) — 심화 분석 → 코치 스레드 — 'AI 분석'을 코치 대화의 첫 답변으로 만든다 (opus 분석 결과 + 후속 칩).

- functions: start

### `export_archive.py` (207줄) — 내보내기 아카이브 zip 작성 — 그룹별 테이블 CSV/JSON·원본 jsonl·manifest·README (data-export §2.2).

- class **ExportError**: 없음
- functions: check_free_space, build_archive

### `export_groups.py` (101줄) — 내보내기 그룹 정의 — 허용 목록(allow-list). 목록에 없는 테이블은 절대 내보내지 않는다(data-export §2.1).

- class **TableDef**: 없음
- class **GroupDef**: 없음
- functions: get_group, all_group_tables, table_exists, safe_columns, has_secret_value

### `export_purge.py` (43줄) — 만료된 내보내기 zip 주기 정리 스레드 — 모든 사용자 폴더를 훑는다 (data-export §2.2).

- functions: purge_all, start

### `export_service.py` (267줄) — 데이터 내보내기 — 빠른 CSV 3종(활동·웰니스·부하)과 전체 아카이브 zip 작업. 작업 원장은 sync_jobs(service='export').

- functions: hms, pace_str, parse_params, activities_csv, wellness_csv, load_csv, csv_text, quick_filename, quick_export, exports_dir, start_archive, record_download, purge_expired, job_view, history

### `garmin_cleanup.py` (78줄) — 재계획으로 지워진 RunPulse 세션의 Garmin 캘린더 일정을 사용자 확인 후 삭제한다 (DESIGN-PLAN-A6-REPLAN-UI §13.1 D).

- class **CleanupError**: 없음
- functions: targets, cleanup

### `garmin_connect_service.py` (252줄) — Garmin 연결 쓰기 — 비밀번호 로그인·MFA 완료·토큰 붙여넣기·해제, 예외→오류코드 매핑. 설계: garmin-connect.md §3.

- class **Fail**: 없음
- functions: mask_email, token_dir, in_cooldown, cooldown_remaining, start_login, complete_mfa, cancel, parse_token, submit_token, remove_tokens

### `garmin_mfa_store.py` (140줄) — Garmin MFA 대기 상태 보관 — 프로세스 메모리, 사용자당 1개, TTL 300초·오답 5회 폐기. 설계: garmin-connect.md §3.2.

- class **PendingMfa**: 없음
- functions: sweep, put, get, claim, release, record_failure, remaining_s, discard, reset, set_multi_worker, is_available

### `goal_service.py` (50줄) — 목표+대회 생성 (RC §2.3) — 대회를 A 로 만들거나 올린 뒤 add_goal(race_id=…). commit 은 호출자.

- functions: create_goal_with_race

### `heat_forecast.py` (88줄) — 예보 기온 → 날짜별 폭염 보정(%) (E10) — 최근 러닝 시작 좌표의 7일 예보(아침 6~8시 평균)로 페이스 완화 폭을 구한다.

- functions: cache_key, clear_cache, home_coords, morning_temps, heat_pcts, forecast_heat_pct, forecast_morning_temps

### `illness_consent.py` (47줄) — 질병 정보 AI 코치 전송 동의 (NEW-12·14~17) — illness_consent_events 추가 전용 기록, 현재 상태 = 최신 행.

- functions: record, current_action, has_consent, needs_first_prompt, redact_health_for_ai

### `import_detect.py` (87줄) — 가져오기 업로드 판별 — CSV 머리글·ZIP 경로·소스 일치 검사 (V2-AUDIT D-11~D-14).

- functions: is_media, unsafe_member, extension_hint, detect_kind

### `import_service.py` (213줄) — 데이터 가져오기 — 업로드 저장, 사본 DB 미리보기(dry-run), 실행 작업. 작업 원장은 sync_jobs(service='import').

- functions: imports_dir, detect_kind, discard_upload, save_upload, upload_paths, apply_import, run_on, preview, start, job_view, history

### `input_limits.py` (70줄) — 쓰기 API 입력의 범위·열거값 상수 — 요청 경계 검증의 SSOT (SRV D4, ADR-048).

- functions: race_date_window, check_checkin, check_plan_request, target_pace_error

### `input_provenance.py` (60줄) — 계산 지표 입력의 출처(provider) — 게이지 배지와 분해(explain) 시트가 같이 쓴다(AUD-7497cf·10007c).

- functions: metric_provider, input_sources

### `insight_evidence.py` (72줄) — 능동 인사이트 다듬기 근거(facts) — 사건의 비건강 신호 + 같은 날 계산 지표(ADR-059 2단계).

- functions: evidence_facts, facts_enabled, polish_key

### `insight_polish.py` (139줄) — 능동 인사이트 문장 다듬기 (V2-REPAIR D4, ADR-059 2단계) — 규칙 템플릿 문장을 LLM 으로 1~2문장 다듬는다.

- functions: validate, polish_text, parse_batch, pending, polish_open_events, polish_in_background

### `insight_rules.py` (62줄) — 능동 인사이트 규칙 평가 (V2-REPAIR D) — 신호 목록 → 사건 후보. 순수 함수(DB·외부 호출 없음).

- functions: evaluate_signal_rules, evaluate_data_gap

### `insight_service.py` (114줄) — 능동 인사이트 사건 저장·갱신·조회 (V2-REPAIR D) — 규칙은 insight_rules, 여기는 upsert·해소·억제만.

- functions: refresh, list_events, mark_seen, dismiss

### `method_recommend.py` (240줄) — 훈련 방식 AI 추천 (PLAN-METHODS 3단계, ADR-060) — 장기 데이터를 AI 가 판단하고 규칙은 후보 가드·검증·폴백만 맡는다.

- functions: build_input, fallback, src_hash, validate, get_cached, get_cached_scope, generate, generate_for, view, warm_in_background

### `method_recommend_draft.py` (55줄) — 생성 화면용 훈련 방식 후보·추천(PLAN-METHODS 6단계 전 보강) — 활성 목표 없이 입력(거리·러닝 요일·목표·기간)만으로 낸다.

- functions: build_draft_input, view, warm

### `metric_browse_groups.py` (101줄) — 메트릭 브라우저 표시 분류·정렬 — 8의도 그룹 slug 매핑 + 당일 주목도(salience) 정렬.

- functions: classify, baseline_z, salience_key

### `metric_display.py` (99줄) — 메트릭 표시 메타 — API가 내려주는 format·decimal_places·higher_is_better (21 design §7.2).

- functions: display_name, band_key, action_hint, min_span, display_meta

### `metric_freshness.py` (240줄) — 메트릭 신선도 평가 (ADR-050) — 값이 오늘의 입력으로 계산됐는지 fresh/partial/stale/missing 으로 판정.

- functions: assess_many, assess, boost_hold, boost_hold_text, crs_boost_hold, hedge_evidence

### `metric_freshness_spec.py` (40줄) — 메트릭별 신선도 입력 명세 (ADR-050) — 어떤 wellness 컬럼·선행 메트릭에 의존하는지 선언.

- (public API 없음)

### `metric_interpretation.py` (170줄) — 지표 해석 AI 다듬기 표면(ADR-059 2단계) — 분해 v2 화면의 규칙 해석 문장을 개인 추세·다른 지표·대회/계획 맥락으로 엮는다.

- functions: rule_text, build_facts, build_item, interpretation, collect

### `metric_unlock_service.py` (33줄) — 지표 해금 진행도 — 핵심 게이지(CTL·TSB·CIRS·UTRS)가 열리기까지 모은 일수 (REVIEW03 §2.5, D-L7).

- functions: get_unlock_progress

### `metrics_basis_events.py` (68줄) — 예측 추세의 기준 대회 교체 이벤트(◇) — race_pred_vdot json 의 anchor.activity_id 가 전날과 달라진 첫 날.

- functions: load_json, basis_change_events

### `metrics_browser_service.py` (192줄) — 메트릭 브라우저·추세 서비스 — 3-E/3-F (daily-scope 전용).

- functions: confidence_label, get_metrics_browser

### `metrics_changelog_events.py` (123줄) — 알고리즘 변경 이력(algo_changelog) → 추세 차트 ◆ 이벤트·재계산 캡션. 상위 지표 변경 전파와 불연속 감지 이벤트 병합 포함.

- functions: changelog_events, version_events, recompute_caption

### `metrics_explain.py` (261줄) — Phase 7 UX 리뷰 2-5 — 메트릭 분해 v2(`explain=1`, §C3.2).

- functions: personal_text, get_metric_explain

### `metrics_explain_activity.py` (68줄) — 분해 v2 활동 scope(`@a{id}`, DESIGN-PENDING-12 §3) — 활동 단위 지표 explainer.

- functions: explain_trimp_activity

### `metrics_explain_composite.py` (140줄) — 분해 v2 — 합성형(UTRS·CIRS) + 곱셈형(RRI) explainer.

- functions: explain_utrs, explain_cirs, explain_rri

### `metrics_explain_conclusion.py` (34줄) — 분해 v2 결론 한 줄(`conclusion{top_loss,text}`, 21 §7.2(c)) — UTRS·CIRS·RRI만.

- functions: build_conclusion

### `metrics_explain_prediction.py` (52줄) — 레이스 예측(race_pred_*_sec) 분해 v2 — 신호별 환산 기록·가중치·범위·신뢰 제한 요인을 evidence로 제공.

- functions: explain_prediction

### `metrics_explain_shared.py` (44줄) — 분해 v2(`metrics_explain.py`/`metrics_explain_composite.py`) 공유 헬퍼.

- functions: daily_trimp_sum, top_activity_sources

### `metrics_explain_whatif.py` (66줄) — 분해 v2 what-if(B-5) — "오늘 쉬면 내일 아침 값" 추정. 순수 함수 + 얇은 조립.

- functions: tomorrow_tsb_if_rest, utrs_with_tsb, build_what_if

### `metrics_service.py` (115줄) — Phase 7b 서비스 레이어 - 메트릭 계산 분해 트리.

- functions: get_metric_breakdown, get_daily_series, get_daily_metric_as_of

### `metrics_trend_service.py` (152줄) — 메트릭 추세 서비스 — 3-F (daily-scope 단일 메트릭의 기간별 시계열 + 신선도/행동 힌트).

- functions: get_metric_trend

### `metrics_version_events.py` (60줄) — 추세 차트의 계산 버전 마커(◆) — 대표 시계열에서 (provider, algorithm_version)이 바뀐 첫 날 + 전 기간 재계산 캡션.

- functions: version_change_events, recompute_note

### `milestone_backfill.py` (66줄) — 사용자 사건·러닝 기록 마일스톤 1회 백필 (ADR-057) — 기존 출처 행에서 다시 만든다. 멱등(재실행 안전).

- functions: backfill, run_backfill

### `milestone_events.py` (141줄) — 사용자 사건 마일스톤 기록·삭제 원시 함수 (ADR-057) — 호출자 트랜잭션 안에서 실행, commit 하지 않는다.

- functions: ref, today_local, local_date_of, user_offset, record_event, find_event, remove_event, prune_orphans

### `milestone_hooks.py` (216줄) — 출처별 마일스톤 훅 (ADR-057) — 대회 결과·목표·대회 등록·재계획·질병/부상 에피소드.

- functions: dist_label, fmt_time, on_race_result, on_race_result_removed, goal_detail, on_goal_set, on_goal_changed, on_goal_removed, on_race_registered, on_race_cancelled, on_replan, on_replan_undone, on_episode, on_episode_removed

### `milestone_query.py` (83줄) — 마일스톤 조회 — 표시 필터(블랙리스트)·전체 이력 페이지네이션·종류별 상한 (ADR-057).

- functions: visible_clauses, parse_types, parse_cursor, list_milestones, diversify

### `milestone_running.py` (92줄) — 러닝 기록 마일스톤 탐지 — 최장거리(longest_run)·연속 훈련 주(streak_weeks) (ADR-057).

- functions: detect_longest_runs, week_start, streak_tiers, detect_streaks

### `milestone_service.py` (274줄) — Phase 7b 마일스톤 탐지 + 저장 서비스 (03a-today.md 1-D).

- functions: detect_and_store_milestones, get_recent_milestones

### `narrative_queue.py` (30줄) — Today 내러티브의 claude_queue 경로 — 워밍 스레드 전용(요청 스레드에서는 큐를 기다리지 않는다).

- functions: queue_ready, validate_narrative, narrative_via_queue

### `narrative_warm.py` (96줄) — 이번 달 Today 내러티브 사전 생성(워밍) — 동기화 직후 AI 문장을 캐시에 미리 채운다 (DESIGN-U17 §3).

- functions: warm_month_narrative, warm_in_background

### `plan_adj_flag.py` (20줄) — planned_workouts.adj_accepted 동기화 (PLN-34 b) — 불변식: adj_accepted=1 ⇔ 그 행에 decision='accepted' 조정이 존재.

- functions: sync_adj_flag

### `plan_adjustment_proposal.py` (93줄) — 당일 자동 조정 제안 upsert (plan_adjustments, ADR-035) — 통증 제안 우선, 없으면 컨디션 기반 제안.

- functions: build, ensure_proposal

### `plan_adjustment_rows.py` (33줄) — plan_adjustments 행 읽기 공통부 — 컬럼 목록·dict 변환·live 조회·자동 source 집합 (ADR-035).

- functions: to_dict, get_row, live_auto

### `plan_adjustment_service.py` (230줄) — 계획 조정 제안·수락·되돌리기 (plan_adjustments, ADR-035). 원본 planned_workouts 는 수정하지 않는다.

- class **AdjustmentConflict**: 없음
- functions: state_of, get_day_adjustment, get_user_adjustment, accept, revert, preview_after, create_user_adjustment, list_adjustments

### `plan_advisory.py` (158줄) — skip/rest 반복 경고 A1~A6 — 거부하지 않고 안내만 한다 (ADR-035, DESIGN-PLAN-ROW-ACTION-COACHING §3).

- functions: compute, issue

### `plan_baseline.py` (57줄) — 플랜 기준 상태(CTL·VDOT)와 현재값 차이 — 플랜 헤더의 근거 수치(AUD-dd4c72).

- functions: plan_baseline

### `plan_draft.py` (230줄) — AI 플랜 초안 (V2-AI-CLAUDE-QUEUE E5-c, plan_draft_v1) — 규칙 계획을 baseline 으로 opus 가 이지/롱런 거리·설명을 다듬는다.

- functions: method_info, build_input, src_hash, validate, latest, generate, start_background, is_running, apply_draft

### `plan_load.py` (137줄) — 계획 조정의 부하 영향 추정 — 이번 주 부하 변화율과 주말 ACWR 전/후 (ADR-035, DESIGN-PLAN-ROW-ACTION-COACHING §5).

- functions: session_load, daily_actual, easy_u, load_delta, weekly_planned_km, longest_planned_long_km

### `plan_move.py` (146줄) — 일정 이동(move) 조정 — 오늘 세션을 같은 주 가까운 날로 옮기거나 쉬운 날과 맞바꾼다 (ADR-035 후속, DESIGN-PLAN-ROW-ACTION-COACHING §1).

- functions: overlay_date, date_ok, validate, create_move, partner_id, revert_dependents

### `plan_overview_service.py` (60줄) — 플랜 주간 개요(R3, PLN-1/5/7) — 목표의 전체 주를 한 표로: 단계·계획 거리·실제 거리·러닝/휴식일·롱런·품질·준수율.

- functions: get_plan_overview

### `plan_pain.py` (85줄) — 통증 입력 처리 — 단계별 op 강제, 다음 2일 제안, 반복 통증 알림 (ADR-035, DESIGN-PLAN-ROW-ACTION-COACHING §4).

- functions: resolve, reasons, proposal, repeat

### `plan_reduce.py` (86줄) — 행 액션 reduce/easy 의 after 계산 (순수) — 강도 세션은 세트 수·구간 거리로, 쉬운 세션은 거리 비율로 줄인다 (ADR-035, DESIGN-PLAN-ROW-ACTION-COACHING §2).

- functions: reduce_after, easy_after

### `plan_replan_diff.py` (21줄) — 재계획 미리보기용 구조 비교 — 같은 기간의 전/후 행을 종류·구조 기준으로 요약한다 (PLAN-ENGINE E2).

- functions: snapshot, structure_diff

### `plan_replan_service.py` (307줄) — 안전한 재계획 서비스 — preview / apply / undo (ADR-035 부록 R).

- class **ReplanError**: 없음
- functions: upgrade_enabled, methods_state, next_monday, replan_anchor, preview, apply, last_undoable, entry_state, undo

### `plan_restore.py` (68줄) — 과거 플랜 복원(PLN-43) — 취소된 목표의 plan_snapshot_json 행을 되살리고 그 목표를 활성으로 되돌린다.

- class **RestoreError**: 없음
- functions: list_restorable, restore_plan

### `plan_service.py` (261줄) — Phase 7b 서비스 레이어 - 훈련 플랜 조회 (진행 중 플랜 + 오늘 조정).

- functions: ctl_scale, get_active_plan, todays_adjustment_with_hold, get_todays_adjustment, get_session_detail, get_session_note, save_session_note

### `plan_template_service.py` (288줄) — Phase 7b — 플랜 템플릿 조회 + 새 플랜 생성 서비스.

- class **PlanConflict**: 없음
- class **InvalidMethod**: 없음
- functions: check_active_expectation, finish_goal_summary, get_static_plan_templates, create_plan_from_template

### `prediction_compare_service.py` (89줄) — 레이스 예측 3경로 비교(P7-PRED-71) — (a) Garmin 예측, (b) RunPulse·기기 심박 기준, (c) RunPulse·자체 추정(기본, r3)

- functions: compare, profile

### `prediction_facts.py` (79줄) — 레이스 예측 설명 근거 — 지표 해석(metric_interp) 표면의 race_pred_* facts 보강 (ADR-059 D18, 3단계 ①).

- functions: confidence_label, rule_text, prediction_facts

### `prediction_snapshot_service.py` (115줄) — 예측 스냅샷·전향 평가(P7-PRED-63) — 모델별(r3 기본·기기·r4 섀도·Garmin) 예측을 그날 값 그대로 보존하고,

- functions: record_snapshots, evaluate_race, summary

### `profile_service.py` (186줄) — 러너 기준값(HRmax·LTHR·역치 페이스·안정심박·주간 목표) — 자체 추정/기기/직접 입력 병합과 사용값 결정.

- functions: profile_rows, effective_value, validate_changes, check_changes, apply_changes

### `progression_service.py` (66줄) — 품질 세션 사다리 단계 저장·갱신 서비스(U16l) — progression.py 순수 함수와 plan_progression 테이블을 잇는다.

- functions: get_step, advance, recompute, on_outcome

### `provider_comparison_service.py` (296줄) — Provider 비교 서비스 — 활동 그룹 내 소스별 메트릭 비교 (3-G-2).

- functions: get_provider_comparison

### `provider_diff.py` (50줄) — 소스 비교 차이 판정 — 항목별 임계·정규화(UX 리뷰 20 design §7-2 ③, F-DATA-03).

- functions: normalize, diff, legacy_discrepancy

### `provider_matrix_collect.py` (210줄) — Provider 매트릭스 수집·통계 헬퍼 (S6, ADR-021).

- functions: plabel, quantile, median, iqr_bounds, running_groups, collect_activity_values, collect_daily_values, cell_summary, pair_points, summarize_pairs, signed_pct, severity_key, provider_pair_order

### `provider_matrix_service.py` (108줄) — 소스 비교 매트릭스 서비스 (S6, ADR-021) — 같은 러닝을 소스별로 어떻게 계산하는지 한눈에.

- functions: window, diffs_for, representative, mark_lagging, get_matrix

### `provider_pairs_service.py` (43줄) — 소스 비교 쌍 목록 서비스 (S6, ADR-021) — 한 행의 같은 러닝(또는 같은 날) 값 쌍과 이상치.

- functions: get_pairs

### `provider_status_service.py` (91줄) — Provider별 데이터 현황 조회 서비스 (읽기 전용).

- functions: get_provider_status, get_provider_coverage

### `race_calendar_query.py` (96줄) — race_calendar 조회·공통 규칙 — 행 변환, 확인 필요 판정, A 충돌·중복 검사, 구역 목록 (RC §2.2·2.4·2.8).

- class **RaceError**: 없음
- functions: row_dict, get, require, is_needs_review, lazy_done, active_goal_race_id, is_goal_race, find_other_a, a_conflict, check_duplicate, list_zones

### `race_calendar_service.py` (112줄) — 대회 캘린더 쓰기 서비스 (RC §2.3·2.4) — 등록·수정·취소. 복원·되돌리기는 race_calendar_state, 조회는 race_calendar_query.

- functions: add, update, cancel

### `race_calendar_state.py` (108줄) — 대회 상태 전이 — 복원(restore, §2.12)·되돌리기(reopen, §2.13).

- functions: restore, reopen

### `race_goal_sync.py` (98줄) — 목표↔대회 동기화 (RC §2.2·2.3) — goals 의 race_date·distance_km·target_time_sec 은 race_calendar 의 읽기 호환 캐시.

- functions: push_cache, demote_a, promote_to_a, link_goal, attach_race, check_invariants

### `race_hub_service.py` (189줄) — Today 목표 레이스 허브 — 활성 목표 + D-day + 예측 기록·목표 격차·예측 추이.

- functions: bucket_for_distance, get_race_hub, form_band, race_briefing

### `race_plan_link.py` (100줄) — 대회 ↔ 플랜 연결 (RC-b, §2.6·§2.12) — B/C 대회 영향을 plan_adjustments 배치(source='race')로 적용·되돌린다.

- functions: preview, apply, undo, reapply

### `race_projection_service.py` (100줄) — 레이스 아침 폼 예측 — 현재 CTL/ATL에서 테이퍼 유무 두 시나리오로 TSB를 전방 투영한다.

- functions: project_race_form

### `race_result_service.py` (88줄) — 대회 확인(race_results, P7-PRED-53) — 사용자가 대회 여부·전력 여부·공식 기록을 확정한다.

- functions: confirm, remove, get, candidates

### `recompute_service.py` (154줄) — 지표 재계산 작업 — 시작·진행률·전후 비교(CTL·TSB·VDOT·마라톤 예측·UTRS). 작업 원장은 sync_jobs(service='recompute').

- functions: parse_scope, snapshot, before_after, start, job_view, preview_profile

### `run_totals.py` (62줄) — 기간 러닝 합계·비러닝 요약 단일 출처 (ADR-051 NRA-1/NRA-2).

- functions: run_totals, other_totals, other_line

### `shoe_assignment.py` (183줄) — 활동 → 신발 배정 해석(읽기 시점, 저장 없음 — Q5). 설계 shoes.md §4.

- class **Assignment**: 없음
- functions: kind_of, gear_lookup_sources, load_shoes, resolve, resolve_one, aggregate

### `shoe_query.py` (205줄) — 신발 조회 — 목록·상세·배정 활동·미배정·Today 알림·활동 칩(읽기 전용). 설계 shoes.md §5·§6.

- functions: days_to_race, shoe_view, gear_label, suggestions, normalize_name, list_shoes, require, get_shoe, method_source, conflict_sources, shoe_activities, unassigned_activities, activity_shoe_view, today_alert

### `shoe_service.py` (206줄) — 신발 쓰기 — CRUD·기본 신발 교체·merge·gear 연결·가져오기·활동 배정. 설계 shoes.md §6.

- class **ShoeError**: 없음
- functions: freeze_rule_history, create, update, delete, merge, link_gear, unlink_gear, import_gear, set_activity_shoe, clear_activity_shoe, assign_bulk

### `shoe_status.py` (85줄) — 신발 교체 임계값·상태·문구 — 순수 함수(DB 없음). 설계 shoes.md §5.

- functions: effective_retire_km, status_of, status_message, race_prep_note, shoe_state, sort_key, headline

### `story_compare.py` (28줄) — Story 직전 기간 비교 기준 — 진행 중인 기간은 이전 기간을 같은 일수로 자른다(M-14).

- functions: compare_basis

### `story_period.py` (129줄) — Story 기간 파싱 — 월/주/블록 문자열 → 날짜 범위 (story_service 하위 모듈).

- functions: iso_weeks_in_year, week_neighbors

### `story_service.py` (251줄) — Phase 7 Story 서비스 — 월/주/블록 단위 훈련 내러티브 조회.

- functions: get_story, build_story

### `story_stats.py` (234줄) — Story 기간 통계 조회 — 거리·CTL·강도 분포·위험 피크·핵심 세션 (story_service 하위 모듈).

- (public API 없음)

### `story_wording.py` (89줄) — /library/story 월·주 문단의 AI 다듬기 표면 (ADR-059 1단계) — 규칙 문단 + 기간 근거를 엮은 한 문단.

- functions: facts, item, current_periods, collect

### `stream_downsample.py` (43줄) — 스트림 다운샘플(A-36 후속) — 소스별 균등 간격 추리기, 첫·끝 점 보존. 요청 시에만 적용(기본은 전체 해상도).

- functions: parse_max_points, downsample_streams

### `sync_range_service.py` (96줄) — 기간(range) 동기화 — 요청 추정(estimate)과 시작(trigger). 증분과 달리 cooldown 가드는 쓰지 않고 기간 정책만 본다.

- functions: parse_range, estimate, trigger_range

### `sync_state_service.py` (187줄) — 동기화 상태 계약(SyncState) — 40-v2-unimplemented design §7.3 `GET /api/v1/data/sync-state`.

- functions: is_connected, classify_error, get_sync_state

### `sync_trigger_service.py` (159줄) — 수동 증분 동기화 트리거 — 소스별 판정(plan)과 bg_sync 시작(trigger). v1/v2 공용.

- class **SkipReason**: to_dict
- class **TriggerResult**: 없음
- functions: connection_skip, days_since_last_sync, plan_incremental, trigger_incremental

### `today_hero.py` (263줄) — Today 히어로·주간 스트립 데이터 — briefing.state 판정, 세션·조정·결손 caveat, week_compliance.

- functions: race_days_left, first_session, build_week, build_briefing_state, briefing_core, build_race_summary, build_today_extras

### `today_narrative.py` (162줄) — Today L2 성장 내러티브 — AI 우선, 규칙 기반 fallback (today_service 에서 분리, 300줄 캡).

- functions: get_today_narrative

### `today_readiness.py` (96줄) — Today 게이지 데이터 — UTRS/CIRS/TSB의 값·전일 대비·서버 등급(status/status_label)·provider.

- functions: build_readiness, build_readiness_gaps

### `today_reason_wording.py` (117줄) — Today 히어로 조정·보류 사유의 AI 다듬기 표면 (ADR-059 1단계) — 판정은 규칙 그대로, 문장만 원인과 오늘 세션을 잇는다.

- functions: rule_text, facts, item, collect, ai_view_for_adjustment

### `today_service.py` (240줄) — Phase 7 서비스 레이어 - Today(관여 계층 L0~L2) 데이터 조회 + 체크인 저장.

- functions: get_today_status, get_recent_activities, get_today_briefing, get_todays_checkin, get_today_milestones, get_today_narrative, save_checkin

### `training_balance_axes.py` (133줄) — Training Balance 6축 순수 계산 — target 우선순위·score·band·status·state (balance-radar 설계 §3·§4).

- functions: score, status, build_axis, volume_target, goal_long_run_km, long_run_target, recovery_ratio, overall_state

### `training_balance_service.py` (128줄) — Training Balance Radar 조립 — 기존 메트릭(tids·marathon_shape·acwr)·wellness·계획·목표로 6축 (07 §7d).

- functions: compute_axes, get_training_balance

### `user_settings_service.py` (52줄) — 사용자 UI 설정 key-value 저장소(user_settings, ADR-023) — 화이트리스트 키만 허용.

- functions: get_setting, set_setting, global_ui_default, resolve_ui_default, entry_path

### `user_switch_service.py` (38줄) — 개발용 사용자 전환 서비스 — v1 `/switch-user` 이관 (SRV 2.5, V1-3 (b)·V1-8·V1-9).

- functions: dev_switch_enabled, list_users, switch_user

### `week_digest.py` (107줄) — 주간 다이제스트 — 월간 내러티브의 주(週) 단위 근거 (DESIGN-U17 U17g).

- functions: week_start_of, weeks_overlapping, week_digest, week_digests, digest_prompt_lines

### `weekly_adapt_job.py` (74줄) — 주간 적응 잡 — 계획 조회 때 지난주 결과(적응)와 예보 폭염(페이스만, E10)으로 이번 주 남은 planner 행을 갱신한다(v2 목표만, 멱등).

- functions: run

### `weekly_adapt_service.py` (57줄) — 주간 적응 서비스 — 지난주 이행도·CRS·ACWR를 읽어 weekly_adapt 규칙으로 이번 주 계획 행을 조정한다(v2 목표만).

- functions: load_input, adapt_plan

### `wellness_day.py` (249줄) — 웰니스 /:date 일 상세 — 헤드라인·근거·준비도·수면·Body Battery·기준선·7일 점·이전/다음 날짜.

- functions: percentile_band, build_day

### `wellness_facts.py` (49줄) — AI 다듬기 근거용 웰니스 원값 — 그날 값과 본인 7·90일 평균(당일 제외) (ADR-059 D18, 사용자 결정 2026-11-20).

- functions: wellness_facts

### `wellness_service.py` (148줄) — Phase 5 서비스 레이어 - 웰니스 데이터 조회.

- functions: get_wellness_detail, get_wellness_trend

### `wording_deps.py` (61줄) — AI 다듬기 교차 의존 서명 — 활동 자신의 데이터를 반올림해 해시 근거로 쓴다 (ADR-059 D16).

- functions: activity_signature, period_signature

### `wording_warm_hooks.py` (20줄) — 동기화 뒤 AI 다듬기 warm 훅(ADR-059 2단계 표면) — bg_sync 가 부르는 단일 진입점, 전부 백그라운드 스레드.

- functions: after_sync

## `src/metrics/`

> Phase 4 메트릭 엔진.
> 
> CalcContext API로 데이터를 읽고 metric_store에 결과를 쓴다.
> 모든 calculator는 MetricCalculator를 상속. 의존성은 produces/depends로 선언.
> 데이터 부족 시 None 반환. confidence로 신뢰도 표시.
> 
> 설계 문서: v0.3/data/phase-4.md
> 의존: src/utils/db_helpers.py, src/utils/metric_registry.py, src/utils/metric_groups.py
> 주의: category는 calculator의 self.category가 DB 저장값 (registry 아님)

### `acwr.py` (54줄) — ACWR Calculator — 설계서 4-3 기준. P7-PRED-89: 만성 부하가 형성되기 전(CTL < 10 또는 28일 전 CTL 없음)엔

- class **ACWRCalculator**: compute
- functions: has_history

### `adti.py` (47줄) — ADTI (Adaptive Training Trend Index) — 설계서 4-4 기준.

- class **ADTICalculator**: compute

### `algo_changelog.py` (51줄) — Calculator 알고리즘 버전 변경 이력 — ◆ 마커·재계산 캡션의 단일 소스(순수 데이터, SQL 없음).

- class **AlgoChange**: 없음
- functions: changes_for

### `bands.py` (120줄) — 메트릭 등급 밴드 SSOT — 값 → (status, 한국어 라벨).

- functions: grade, band_ranges, with_grade

### `base.py` (557줄) — MetricCalculator 기본 클래스 + CalcContext + CalcResult.

- class **CalcResult**: is_empty
- class **MetricCalculator**: compute
- class **CalcContext**: activity, get_metric, get_metric_json, get_metric_text, get_daily_metric_series, get_activities_in_range, get_activity_metric, get_activity_metric_text, get_streams, get_group_metric, get_stream_meta, get_group_streams, get_laps, get_wellness, get_athlete_sex, get_daily_load, get_activity_metric_series, get_wellness_series, update_metric_cache
- class **ConfidenceBuilder**: add_input, compute
- functions: load_group_streams

### `cirs.py` (138줄) — CIRS (Composite Injury Risk Score) — 설계서 4-4 기준.

- class **CIRSCalculator**: compute
- functions: acwr_risk_band

### `classifier.py` (108줄) — Workout Classifier v2 — 세그먼트(랩 구조) 기반 세션 유형 판정(REVIEW-07 r4, REVIEW-09 §3, P7-PRED-23).

- class **WorkoutClassifier**: compute

### `cli.py` (132줄) — Metrics CLI 인터페이스 (보강 #10).

- functions: show_metric_status, main

### `context_runs.py` (153줄) — CalcContext 러닝 이력 API(RunHistoryMixin) — canonical 러닝 + 트윈 HR 병합 + 랩(경사보정 속도) + 대회 판정.

- class **RunHistoryMixin**: get_runs, get_activity_metric_json, get_active_goal, get_latest_daily_metric, get_best_efforts, get_race_results
- functions: nominal_distance, lap_block

### `critical_power.py` (98줄) — CP/W' (Critical Power / W Prime) — 임계 파워 및 무산소 용량.

- class **CriticalPowerCalculator**: compute

### `crs.py` (276줄) — CRS (Composite Readiness Score) — 복합 훈련 준비도 평가.

- class **CRSCalculator**: compute
- functions: evaluate

### `darp.py` (140줄) — DARP v2 레이스 예측 — 앵커 대회(15℃ 정규화·감쇠) + 작업 블록 + HR@LTHR 결합, 개인 내구성 지수, 마라톤 Daniels·Tanda.

- class **DARPCalculator**: hr_refs, compute
- class **DARPRefCalculator**: hr_refs, compute
- functions: sg_pairs

### `darp_r4.py` (180줄) — DARP r4 섀도 예측 — 전력 대회·품질 세트(Daniels 등가 강도)·심박-속도 H 를 칼만 필터로 정밀도 가중 결합.

- class **DARPShadowCalculator**: ctl_at, hr_refs, compute
- class **DARPShadowAsymCalculator**: ctl_at

### `decoupling.py` (77줄) — Aerobic Decoupling Calculator — 설계서 4-2 기준.

- class **AerobicDecouplingCalculator**: compute

### `di.py` (71줄) — DI (Durability Index) v2 — 90분 이상 러닝에서 후반 효율 유지율(P7-PRED-89).

- class **DICalculator**: compute

### `display_rules.py` (24줄) — 활동 메트릭 표시 규칙 — UX 리뷰 20 design §4-5 (계산은 그대로 두고 화면에 낼지만 정한다).

- functions: visible_activity_metrics

### `efficiency.py` (35줄) — Efficiency Factor Calculator — 설계서 4-2 기준.

- class **EfficiencyFactorCalculator**: compute

### `eftp.py` (103줄) — eFTP (Estimated Functional Threshold Pace) — 기능적 역치 페이스 추정.

- class **EFTPCalculator**: compute

### `engine.py` (796줄) — Metrics Engine — topological sort 기반 실행. 설계서 4-5 + 보강 #1,#2,#11 기준.

- class **ComputeResult**: summary
- functions: prune_noncanonical_runpulse, run_activity_metrics, run_daily_metrics, run_for_date, compute_for_activities, compute_for_dates, recompute_single_metric, run_for_date_range, recompute_recent, clear_runpulse_metrics, recompute_all, find_missing_load_dates, backfill_missing_loads

### `fearp.py` (77줄) — FEARP (Fitness & Environment Adjusted Running Pace) v2 — 외기 기온·이슬점·고도로 보정한 환경 보정 페이스(P7-PRED-90).

- class **FEARPCalculator**: compute
- functions: heat_penalty

### `gap.py` (86줄) — GAP (Grade Adjusted Pace) Calculator — Minetti (2002) 에너지 비용 모델.

- class **GAPCalculator**: compute
- functions: effort_factor, stream_grades

### `heat_model.py` (70줄) — 개인 기온 영향 모델(일별) — 정상 주행 랩의 HR·속도·외기 기온 회귀로 더위/추위 계수(%/℃)를 추정해 기본값으로 수축(P7-PRED-33).

- class **HeatModelCalculator**: compute
- functions: ols, fit_heat

### `hr_profile.py` (97줄) — HR 프로필(일별) — RunPulse 자체 추정(HRmax·LTHR·RHR)과 소스 참조값(Garmin 등)을 나란히 산출(P7-PRED-24).

- class **HRProfileCalculator**: compute
- functions: race_second_part_hr

### `hrss.py` (56줄) — HRSS Calculator — 설계서 4-2 기준.

- class **HRSSCalculator**: compute

### `lsi.py` (57줄) — LSI (Load Spike Index) Calculator — 설계서 4-3 기준.

- class **LSICalculator**: compute

### `marathon_shape.py` (80줄) — Marathon Shape v2 — 마라톤 볼륨·롱런 구조(P7-PRED-52, REVIEW-09 §7). 기기 불필요(GPS·시간).

- class **MarathonShapeCalculator**: compute
- functions: tanda_required_km

### `monotony.py` (61줄) — Monotony & Strain Calculator — 설계서 4-3 기준.

- class **MonotonyStrainCalculator**: compute

### `pmc.py` (99줄) — PMC (ATL/CTL/TSB/Ramp Rate) Calculator — 설계서 4-3 기준.

- class **PMCCalculator**: compute
- functions: elapsed_day_fraction, ewma_loads, get_daily_loads

### `rec.py` (54줄) — REC (Running Efficiency Composite) — 통합 러닝 효율성 지수.

- class **RECCalculator**: compute

### `relative_effort.py` (90줄) — Relative Effort (Strava 방식) — 심박존 기반 노력도 점수.

- class **RelativeEffortCalculator**: compute

### `rmr.py` (71줄) — RMR (Recovery & Metabolic Readiness) — 설계서 4-4 기준.

- class **RMRCalculator**: compute

### `rri.py` (74줄) — RRI (Race Readiness Index) — 레이스 준비도 종합 지수.

- class **RRICalculator**: compute

### `rtti.py` (87줄) — RTTI (Running Tolerance Training Index) — 달리기 내성 훈련 지수.

- class **RTTICalculator**: compute

### `sapi.py` (104줄) — SAPI (Seasonal-Adjusted Performance Index) — 계절·날씨 성과 비교.

- class **SAPICalculator**: compute

### `segments.py` (220줄) — 세그먼트 분해 — 랩/스트림 블록을 워밍업·작업·휴식·쿨다운으로 나누고 세트·세션 유형을 판정한다(순수 함수).

- functions: label_blocks, build_bouts, work_set, session_type, set_summary, stream_to_blocks, repair_time_axis, cumulative_distance

### `stream_meta_access.py` (28줄) — 스트림 시간축 meta 조회(U18c) — CalcContext.get_stream_meta 의 구현. meta 테이블이 없거나 행이 없으면 None.

- functions: load_stream_meta, is_trusted

### `stream_utils.py` (54줄) — 스트림·심박 공용 헬퍼 — 정지 제외 이동 샘플, 선수 최대심박.

- functions: sample_times, moving_segments, athlete_max_hr

### `teroi.py` (65줄) — TEROI (Training Effect Return On Investment) — 훈련 효과 투자 수익률.

- class **TEROICalculator**: compute

### `tids.py` (75줄) — TIDS (Training Intensity Distribution Score) — 8주 러닝 시간의 3구간 분포(P7-PRED-88, REVIEW-08 §R4).

- class **TIDSCalculator**: compute
- functions: distribution, pattern

### `today_refresh.py` (40줄) — 달력 오늘의 일별 메트릭을 "현 시각 기준"으로 유지하는 지연 갱신.

- functions: refresh_today_if_stale

### `tpdi.py` (64줄) — TPDI (Trainer Physical Disparity Index) — 실내/실외 FEARP 격차 지수.

- class **TPDICalculator**: compute

### `training_response.py` (36줄) — 훈련 반응(일별) — 품질 세트 구간별 주간 시간·품질 세션 수·롱런 MP 거리·세트 VDOT 추세(P7-PRED-41, r4).

- class **TrainingResponseCalculator**: compute

### `trimp.py` (83줄) — TRIMP Calculator — 설계서 4-2 기준.

- class **TRIMPCalculator**: compute

### `trimp_est.py` (101줄) — TRIMP 추정 Calculator — 심박 결측 활동의 부하를 페이스로 추정(DATA-CTL-WARMUP).

- class **TRIMPEstCalculator**: compute
- functions: fit_hr_from_speed

### `utrs.py` (114줄) — UTRS (Unified Training Readiness Score) — 설계서 4-4 기준.

- class **UTRSCalculator**: compute, tsb_component

### `vdot.py` (70줄) — VDOT Calculator — 설계서 4-2 기준.

- class **VDOTCalculator**: compute

### `wlei.py` (80줄) — WLEI (Weather-Loaded Effort Index) — 날씨 가중 노력 지수.

- class **WLEICalculator**: compute

### `workout_classifier.py` (38줄) — 운동 유형 분류 상수 — TAG_COLORS, TAG_LABELS, _EFFECTS.

- (public API 없음)

## `src/sync/`

> Phase 3 동기화 오케스트레이터.
> 
> API 호출 → raw 저장 → 추출 → DB 적재.
> 비즈니스 로직은 extractor에, sync는 배관(plumbing)만 담당.
> RateLimiter로 소스별 속도 제한. SyncResult로 결과 집계.
> 
> 진입점: orchestrator.full_sync()
> 개별 소스: garmin_activity_sync.sync(), strava_activity_sync.sync() 등.
> 
> 설계 문서: v0.3/data/phase-3.md
> 의존: src/sync/extractors/, src/utils/db_helpers.py, src/utils/rate_limiter.py
> 주의: Garmin은 rate-limit 감지 후 동적 대기 필요

### `_helpers.py` (129줄) — Orchestrator 내부 어댑터 — Extractor 출력을 db_helpers 인터페이스에 연결.

- functions: sanitize_activity_core, save_activity_core, save_metrics, save_laps, save_streams, save_best_efforts, save_daily_wellness, save_daily_fitness, resolve_primaries

### `auto_sync.py` (149줄) — 자동 주기 동기화 — 설정된 간격마다 incremental sync 트리거.

- functions: scheduler_mode, start, stop, restart, status

### `bg_sync.py` (586줄) — 백그라운드 기간 동기화 실행기 — 서비스별 Thread + pause/stop 제어.

- class **_Starting**: is_alive
- class **BgSyncThread**: pause, resume, stop, cancel, run
- functions: start_job, stop_job, cancel_job, start_basic_sync

### `bg_sync_wait.py` (85줄) — bg_sync 완료 대기·서비스 전역 토큰 — 스케줄러가 동기화 스레드 수를 실제로 제한하게 한다(multiuser-sync §3.2·T4).

- class **WaitResult**: 없음
- functions: acquire_services, release_services, reset_services, wait_user

### `dedup.py` (119줄) — 활동 중복 감지 — 7분 / 15% 규칙.

- functions: run

### `garmin.py` (250줄) — Garmin Connect 데이터 동기화 — 메인 진입점.

- functions: sync_activities, sync_wellness, sync_daily_extensions, sync_athlete_extensions, sync_garmin

### `garmin_activity_extras.py` (82줄) — Garmin 활동 부가 엔드포인트(/hrTimeInZones·/weather) 조회·저장·재조립.

- class **RateLimitStop**: 없음
- functions: fetch_activity_extras, load_activity_extras, save_detail_metrics

### `garmin_activity_sync.py` (300줄) — Garmin 활동 동기화 Orchestrator.

- functions: sync

### `garmin_api_extensions.py` (168줄) — Garmin 활동 확장 API — gear, exercise_sets.

- functions: sync_activity_gear, sync_activity_exercise_sets

### `garmin_athlete_extensions.py` (176줄) — Garmin 선수 프로필/통계/기록 동기화 — athlete_profile, athlete_stats,

- functions: sync_athlete_profile, sync_athlete_stats, sync_athlete_personal_records

### `garmin_auth.py` (184줄) — Garmin Connect 인증 — garminconnect 0.3.x 네이티브 DI OAuth.

- class **GarminAuthRequired**: 없음
- functions: check_garmin_connection

### `garmin_backfill.py` (233줄) — Garmin ZIP export → activity_summaries backfill (v2)

- functions: backfill_from_zip

### `garmin_backfill_job.py` (80줄) — Garmin 활동 강제 재수집 백필 잡 — 이미 받은 활동의 detail·심박존·날씨·splits·스트림을 다시 받아 A1~A3 수정을 반영.

- functions: pending_ids, run_backfill

### `garmin_bg_extensions.py` (85줄) — 웹 bg_sync 용 Garmin 일별 확장 동기화 — 훈련 상태·일중 HR(안정시 HR)·레이스 예측·젖산역치.

- class **_RateLimitGuard**: 없음
- functions: sync_bg_extensions

### `garmin_bulk_loader.py` (250줄) — Garmin Bulk Export ZIP 로더.

- class **GarminBulkLoader**: load

### `garmin_daily_extensions.py` (417줄) — Garmin 일별 확장 API — race_predictions, training_status, fitness_metrics,

- functions: sync_daily_race_predictions, sync_daily_training_status, sync_daily_fitness_metrics, sync_daily_user_summary, sync_daily_all_day_stress, sync_daily_body_battery_events, sync_daily_heart_rates, sync_daily_hydration, weigh_in_kg, sync_daily_weigh_ins, sync_daily_running_tolerance

### `garmin_helpers.py` (91줄) — Garmin 동기화 공통 헬퍼.

- (public API 없음)

### `garmin_maxmet_sync.py` (64줄) — Garmin maxmet/daily 수집 — 일별 VO2max 정밀값을 metric_store(daily/vo2max)에 저장.

- functions: sync_vo2max_range, backfill_vo2max

### `garmin_ref_parsers.py` (70줄) — Garmin 참조값 파서(순수) — 젖산역치(LTHR·역치속도·FTP)와 레이스 예측 payload → 날짜별 값(P7-PRED-25).

- functions: parse_lactate_threshold, parse_race_predictions

### `garmin_ref_sync.py` (99줄) — Garmin 참조값 동기화(P7-PRED-25) — 젖산역치(LTHR·역치속도) 일별 스냅샷, 레이스 예측 일별 스냅샷 + 이력 백필.

- functions: sync_lactate_threshold, sync_race_predictions, backfill_history

### `garmin_v2_mappings.py` (283줄) — Garmin → activity_summaries v2.5 필드 매핑 정의.

- functions: extract_summary_fields_from_api, extract_summary_fields_from_zip, extract_detail_fields, build_upsert_sql

### `garmin_wellness_sync.py` (166줄) — Garmin 일별 wellness 동기화 Orchestrator.

- class **_RateLimitStop**: 없음
- functions: sync

### `intervals.py` (82줄) — Intervals.icu 데이터 동기화 (Basic Auth) — 하위 모듈 wrapper.

- functions: sync_activities, sync_wellness, sync_intervals

### `intervals_activity_sync.py` (178줄) — Intervals.icu 활동 + wellness 동기화 Orchestrator.

- functions: sync, sync_wellness

### `intervals_athlete_sync.py` (123줄) — Intervals.icu 선수 프로필 동기화.

- functions: sync_athlete_profile, sync_athlete_stats_snapshot

### `intervals_auth.py` (60줄) — Intervals.icu API 인증 및 연결 상태 확인.

- functions: base_url, auth, check_intervals_connection

### `intervals_laps_sync.py` (34줄) — Intervals.icu 활동의 구간(icu_intervals) 조회·Lap 저장.

- functions: fetch_and_save_interval_laps

### `intervals_wellness_sync.py` (109줄) — Intervals.icu 웰니스 / 피트니스 동기화.

- functions: sync_wellness

### `ledger.py` (140줄) — 동기화 원장 기록 진입점 — sync_jobs.db에 실행 1건(manual·auto·cli)을 남긴다. bg 경로는 bg_sync가 직접 기록.

- functions: start_run, finish_run, claim_run, heartbeat

### `orchestrator.py` (120줄) — 통합 sync 진입점.

- functions: full_sync

### `plan_ingest.py` (244줄) — 외부 계획 인제스트(P7-PRED-44) — Garmin 저장 워크아웃·적응형 계획, Intervals 계획 이벤트 → planned_workouts.

- functions: parse_garmin_workout, parse_garmin_adaptive_task, store_planned, ingest_garmin_executed, ingest_garmin_adaptive, main

### `plan_ingest_intervals.py` (84줄) — Intervals 계획 이벤트 인제스트(P7-PRED-44) — planned_workouts 저장, paired_activity_id 로 실행 활동 연결.

- functions: parse_intervals_event, ingest_intervals_events

### `rate_limiter.py` (137줄) — 소스별 API Rate-Limit 관리.

- class **RateLimitPolicy**: 없음
- class **RateLimiter**: pre_request, post_request, handle_rate_limit, call_count, should_stop

### `raw_store.py` (46줄) — Raw payload 저장 — db_helpers.upsert_payload()의 Sync-friendly 래퍼.

- functions: upsert_raw_payload, update_raw_activity_id

### `reextract.py` (77줄) — 제자리 재추출 — 기존 activity_summaries id 를 유지한 채 source_payloads 에서 랩·스트림·활동 메트릭을 다시 뽑는다(P7-PRED-13).

- functions: orphan_activity_count, reextract_laps_streams

### `reprocess.py` (305줄) — Raw payload(Layer 0)에서 Layer 1/2 재구축.

- functions: reprocess_all

### `reprocess_refs.py` (59줄) — 재처리(clear_first)로 활동 id 가 바뀌어도 사용자 입력 참조(activity_feedback·activity_shoe)를 보존한다.

- functions: snapshot_refs, restore_refs

### `runalyze.py` (262줄) — Runalyze 데이터 동기화 (API Token).

- functions: sync_activities, check_runalyze_connection

### `runalyze_activity_sync.py` (88줄) — Runalyze 활동 동기화 Orchestrator.

- functions: sync

### `scheduler.py` (265줄) — MultiUserScheduler — 단일 스레드 tick 루프로 활성 사용자 전원을 자동 동기화한다(multiuser-sync §3.1·§3.2, T5).

- class **RunResult**: 없음
- class **SchedCfg**: 없음
- class **TickReport**: key
- class **MultiUserScheduler**: start, stop, running, poke, inflight, tick

### `scheduler_policy.py` (111줄) — 다중 사용자 스케줄러 정책 — due·휴면·지터·백오프·인증 중지 순수 함수(부작용·I/O 없음, multiuser-sync §3.3·§3.4).

- functions: pinned_uids, auto_cfg, activity_tier, effective_interval_h, backoff_interval, jitter, initial_due, next_due, classify, update_auth_streak, next_fail_streak, order_candidates

### `scheduler_run.py` (151줄) — 스케줄러 사용자 작업·기본 의존 — run_user(게이트·busy·서비스 토큰·완료 대기·원장 판정)와 multi 모드 기동(T5·T6).

- functions: default_users, ledger_last_auto_run, config_interval, suspend_source, release_user, run_user, build_default, start_multi, instance, poke

### `strava.py` (78줄) — Strava 데이터 동기화 (OAuth2) — 하위 모듈 wrapper.

- functions: sync_activities, sync_strava

### `strava_activity_sync.py` (190줄) — Strava 활동 동기화 Orchestrator.

- functions: sync

### `strava_athlete_sync.py` (194줄) — Strava 선수 프로필, 통계, 기어 동기화.

- functions: sync_athlete_profile, sync_athlete_stats, strava_gear_type, sync_gear, sync_athlete_and_gear

### `strava_auth.py` (91줄) — Strava OAuth2 토큰 관리 및 연결 상태 확인.

- functions: refresh_token, check_strava_connection

### `strava_laps_zones_sync.py` (50줄) — Strava 활동의 Lap(`/laps`)·HR 존(`/zones`) 조회·저장.

- functions: fetch_and_save_laps_zones

### `stream_meta_backfill.py` (31줄) — 스트림 meta 백필(U18e) — Garmin 은 payload 재추출로 meta 생성, 나머지는 기존 행 기준으로 meta 기록(없으면 unknown).

- functions: backfill_stream_meta

### `stream_meta_store.py` (70줄) — 스트림 저장 + 시간축 meta 기록(U18b) — scaled 환산, stored_count(동일 초 중복 탈락 반영), UPSERT.

- functions: summary_total_sec, save_stream_meta, store_streams

### `sync_errors.py` (105줄) — 동기화 오류 분류 — 예외/결과를 error_code로 정규화하고 한국어 안내 문구를 제공한다.

- class **SyncSourceError**: 없음
- functions: classify_exception, from_result, classify_text, public_message, check_failure_reason

### `sync_result.py` (72줄) — Sync 작업 결과 데이터 구조.

- class **SyncResult**: is_rate_limited, merge, to_sync_job_dict

### `wellness_series.py` (182줄) — Garmin 웰니스 raw payload → wellness_series 시계열 + 파생 요약 (REVIEW-10 A6).

- functions: parse_hrv, parse_sleep, parse_body_battery, parse_stress, parse_hr_day, derive_summary, save_series, ingest_day, ingest_hr_day

### `wellness_series_backfill.py` (37줄) — 저장된 Garmin wellness raw payload 로 wellness_series 과거분 채우기 (V2-REPAIR-BACKFILL, Garmin 호출 없음).

- functions: backfill_series

## `src/sync/extractors/`

> RunPulse v0.3 Extractor 모듈.
> 
> 각 소스(Garmin, Strava, Intervals, Runalyze)의 raw JSON을
> DB에 독립적인 dict/list로 변환하는 순수 함수 모듈입니다.
> 
> 설계 문서: v0.3/data/phase-2.md
> 의존: src/utils/metric_registry.py
> 주의: 순수 함수 — DB/API 접근 금지.
>       거리는 meters, 시간은 seconds (SI).
>       activity_summaries에 있는 값은 metric_store에 중복 저장 금지.

### `base.py` (139줄) — Extractor 공통 인터페이스 및 MetricRecord 데이터 구조.

- class **MetricRecord**: is_empty
- class **BaseExtractor**: extract_activity_core, extract_activity_metrics, extract_activity_laps, extract_activity_streams, extract_best_efforts, extract_wellness_core, extract_wellness_metrics, extract_fitness

### `garmin_extractor.py` (698줄) — Garmin raw JSON → Layer 1 + Layer 2 변환.

- class **GarminExtractor**: extract_activity_core, extract_activity_metrics, extract_activity_laps, extract_activity_streams, extract_wellness_core, extract_wellness_metrics, extract_fitness

### `garmin_lap_fields.py` (60줄) — Garmin 랩(lapDTOs)·스트림 확장 필드 — 예측 리뉴얼(P7-PRED-12)에서 보존하는 값.

- functions: lap_extras, pick, seconds_float

### `garmin_maxmet_fields.py` (35줄) — Garmin maxmet/daily 응답 → 일별 VO2max(소수 1자리) MetricRecord 변환.

- functions: extract_vo2max_daily

### `garmin_zone_weather.py` (44줄) — Garmin /hrTimeInZones·/weather 실제 응답 → 메트릭 변환 (단위 변환 포함).

- functions: f_to_c, mph_to_ms, hr_zone_seconds, weather_values

### `intervals_extractor.py` (267줄) — Intervals.icu raw JSON → Layer 1 + Layer 2 변환.

- class **IntervalsExtractor**: extract_activity_core, extract_activity_metrics, extract_wellness_core, extract_wellness_metrics, extract_activity_laps, extract_fitness

### `runalyze_extractor.py` (105줄) — Runalyze raw JSON → Layer 1 + Layer 2 변환.

- class **RunalyzeExtractor**: extract_activity_core, extract_activity_metrics

### `strava_extractor.py` (260줄) — Strava raw JSON → Layer 1 + Layer 2 변환.

- class **StravaExtractor**: extract_activity_core, extract_activity_metrics, extract_activity_laps, extract_zone_metrics, extract_activity_streams, extract_best_efforts

### `stream_time.py` (95줄) — 스트림 시간축 결정(U18a) — 경과시간 키 선택·보간·출처(time_basis) 판정과 meta 요약 (순수 함수).

- class **StreamRows**: 없음
- functions: resolve_time_axis, stream_meta

## `src/ai/`

> AI 코칭 컨텍스트 빌더.
> 
> 서비스 레이어 데이터를 LLM 프롬프트용 마크다운으로 변환.
> 직접 SQL 금지 — 서비스 레이어만 호출. None 메트릭은 출력에서 제외.
> 
> 설계 문서: v0.3/data/phase-5-impl/02-ai-context.md
> 의존: src/services/, src/utils/template_helpers.py

### `ai_cache.py` (173줄) — AI 캐시 관리 — DB 기반 AI 해석 결과 저장/조회/갱신.

- functions: get_cached, set_cached, get_cache_age, invalidate, clear_all_no_commit

### `ai_context.py` (15줄) — AI 컨텍스트 빌더 진입점 — 레거시 dict 경로 재노출.

- (public API 없음)

### `ai_context_legacy.py` (288줄) — 레거시 dict 기반 AI 컨텍스트 — build_context/format_context_text/format_activity_context.

- functions: build_context, format_context_text, format_activity_context

### `briefing.py` (101줄) — AI 코치 브리핑 프롬프트 조립.

- functions: build_briefing_prompt, build_chip_prompt, get_clipboard_prompt

### `chat_context.py` (103줄) — AI 채팅 전용 컨텍스트 빌더 — 의도 감지 → DB 자동 수집.

- functions: build_chat_context, build_chat_context_scoped

### `chat_context_builders.py` (310줄) — AI 채팅 컨텍스트 — 기본 + 의도별 빌더.

- (public API 없음)

### `chat_context_checkin.py` (45줄) — AI 채팅 컨텍스트 — 러너 자기 보고(QuickInput 체크인).

- functions: build_checkin_context, format_checkin_line

### `chat_context_format.py` (292줄) — AI 채팅 컨텍스트 — 포맷터 (컨텍스트 dict → 프롬프트 텍스트).

- (public API 없음)

### `chat_context_insight.py` (134줄) — Coach 컨텍스트 해석 보강 — Lap 요약·플랜 이행·HRV 분포 (V2-REPAIR C-2).

- functions: add_insight_context, format_insight_lines

### `chat_context_intent.py` (83줄) — AI 채팅 컨텍스트 — 의도 감지 모듈.

- functions: detect_intent

### `chat_context_rich.py` (202줄) — AI 채팅 컨텍스트 — 풍부한 컨텍스트 빌더 (Gemini/Claude용).

- (public API 없음)

### `chat_context_scope.py` (54줄) — AI 채팅 컨텍스트 — 외부 LLM으로 나가는 항목 목록(sent_scope, 30-coach-chat design §4.3).

- functions: describe_scope, scope_catalog

### `chat_context_utils.py` (32줄) — AI 채팅 컨텍스트 — 공통 유틸리티.

- functions: seconds_to_pace

### `chat_engine.py` (276줄) — AI 채팅 엔진 — 교체 가능 구조.

- functions: get_ai_provider, chat_result, llm_followups, chat

### `chat_engine_providers.py` (288줄) — AI 채팅 — 외부 API provider 호출 모듈.

- functions: complete, call_with_tools, call_claude, call_openai, call_gemini, call_groq, call_genspark, call_genspark_selenium

### `chat_engine_result.py` (174줄) — 채팅 엔진 결과 모델 + provider 체인 실행 (30-coach-chat design §4.1·§4.3·§6.2).

- class **Attempt**: 없음
- class **EngineInfo**: 없음
- class **ChatResult**: engine_dict
- functions: fallback_providers, build_chain, run_chain, engine_for_rule, engine_for_ok

### `chat_engine_rules.py` (24줄) — AI 채팅 — 규칙 기반 답변 디스패처 (30-coach-chat design §7.3).

- functions: rule_based_response

### `chat_readiness.py` (48줄) — Coach 채팅용 컨디션 판정 — Today 브리핑·계획 다운그레이드와 같은 `readiness_decision`을 쓴다.

- functions: attach_readiness, decision_lines, plan_line

### `claude_queue.py` (78줄) — claude_queue 앱 측 클라이언트 — 큐에 job 을 넣고 결과를 폴링한다 (flask 의존 없음).

- functions: enabled_for, status, run_job

### `coach_cq_context.py` (66줄) — 코치 claude_queue 컨텍스트 — 상주 세션용 고정 시스템 컨텍스트와 턴별 짧은 프롬프트를 만든다.

- functions: build_system_ctx, ctx_hash_of, build_turn_prompt, build_cq

### `coach_rule_grade.py` (55줄) — Coach 규칙 답변 — 회복 등급 → 오늘 강도 매핑 (30-coach-chat design §7.2).

- class **RecoveryGrade**: parse
- functions: checkin_drop, intensity_step, intensity_label

### `coach_rule_handlers.py` (223줄) — Coach 규칙 답변 핸들러 레지스트리 — chip_id → 핸들러 (30-coach-chat design §7.3).

- functions: today_advice, explain_metric, injury_check, answer_chip, answerable_chips, suggestion_chips, free_text_answer

### `coach_rule_intent.py` (47줄) — Coach 규칙 답변 — 자유 입력 키워드 → 관련 칩 순서(UX C-14). 답을 추측하지 않고 안내할 칩만 고른다.

- functions: intent_chips, rank_followups

### `coach_rule_plan_handlers.py` (176줄) — Coach 규칙 답변 — 목표·계획 계열 핸들러 (goal_feasibility · race_build · week_plan · taper_when).

- functions: goal_feasibility, race_build, week_plan, taper_when

### `coach_rule_types.py` (35줄) — Coach 규칙 답변 공통 타입 — RuleAnswer, 칩 문구 표 (30-coach-chat design §7.3).

- class **RuleAnswer**: 없음
- functions: chip_view

### `genspark_driver.py` (384줄) — Genspark AI 채팅 DOM 자동화 — proot subprocess 브릿지.

- functions: send_and_receive

### `llm_budget.py` (241줄) — LLM 예산 — 사용자·전역 일 상한, 분당 상한, 동시 실행 상한을 `_post` 한 지점에서 계량한다(multiuser-sync §4, T7).

- class **Scope**: 없음
- class **Ticket**: 없음
- functions: now_kst, limits, day_of, resets_at, scope, ensure_scope, uid_from_db, current, admit, settle, chars_of, usage_today, global_ratio, reset_for_tests

### `provider_claude_queue.py` (91줄) — claude_queue provider 어댑터 — 큐 가용 여부 확인과 ProviderError 매핑 (DESIGN-V2-AI-CLAUDE-QUEUE §E2).

- functions: db_path_of, uid_of, available, complete, try_complete, complete_coach

### `provider_common.py` (102줄) — AI provider 공통 — 구조화 오류(ProviderError), 모델 ID 해석, 타임아웃(30-coach-chat design §4.3·§6.2).

- class **ProviderError**: 없음
- class **RateLimitError**: 없음
- functions: model_for, api_key_for, reason_for_status, check_response, timeout_for, wrap_transport_error

### `suggestions.py` (20줄) — 추천 칩 레지스트리 — 칩 id → 라벨·프롬프트 템플릿 이름.

- (public API 없음)

### `tool_cli.py` (39줄) — 도구 CLI — `python -m src.ai.tool_cli <tool> '<json args>' [--user UID] [--db PATH]` (읽기 전용, 결과 JSON 출력).

- functions: main

### `tool_declarations.py` (287줄) — AI Function Calling 도구 선언 — Gemini function_declarations 형식.

- (public API 없음)

### `tool_exec_activity.py` (185줄) — 활동 단위 도구 실행기 — 요약, 기간 목록, 상세, 랩, 세트 비교.

- (public API 없음)

### `tool_exec_adherence.py` (38줄) — get_plan_adherence 도구 실행기 — 주별 계획 이행 수치(최대 8주).

- (public API 없음)

### `tool_exec_context.py` (241줄) — 일별/기간 단위 도구 실행기 — 메트릭, 웰니스, 피트니스, 날씨, 기간 비교, 프로필.

- functions: fitness_rows

### `tool_exec_laps.py` (112줄) — 랩(세트) 단위 도구 실행기 — 랩별 기록, 세션 간 세트 비교.

- (public API 없음)

### `tool_exec_plan_constraints.py` (39줄) — get_plan_constraints 도구 실행기 — 계획 초안이 지켜야 할 사용자 선호·게이트 한계값(읽기 전용).

- (public API 없음)

### `tool_exec_raw.py` (74줄) — 원본 payload 조회 도구 실행기 — source_payloads 목록·본문(경로 선택·길이 제한). 로컬 전용.

- (public API 없음)

### `tool_exec_series.py` (140줄) — 시계열·인사이트·체크인·예측 조회 도구 실행기 — get_wellness_series/get_activity_stream/get_insights/get_checkins/get_predictions.

- (public API 없음)

### `tool_exec_summary.py` (80줄) — 기간 요약 도구 실행기 — get_training_summary (주별 볼륨·부하 + 주요 세션).

- (public API 없음)

### `tool_format.py` (125줄) — 도구 응답 압축 헬퍼 — 호출당 토큰 사용량 절감.

- functions: num, columnar, span_days, resolve_granularity, week_start_of, group_by_week, weekly_activity_rows, weekly_mean, weekly_last

### `tool_guide.py` (26줄) — 도구 사용 가이드 — MCP initialize의 instructions로 전달되는 호출 레시피.

- (public API 없음)

### `tools.py` (63줄) — AI Function Calling 도구 진입점 — 선언 재노출 + 실행 디스패치.

- functions: execute_tool

## `src/web/`

> Flask 앱 셸 + 남은 v1 라우트.
> 
> v1 화면은 일몰 중(V1-1). S4-91(ADR-056)에서 대체 완료 화면을 퇴역 — `v1_retired`(GET→v2 302, POST→410).
> 남은 v1: `views_strava_oauth`(OAuth URL 불변)·`views_training_export`(.ics).
> 공용 파일은 view 밖으로 이관했다(V1-10·V1-19):
> bg_sync·auto_sync → src/sync/, 공용 3함수 → src/utils/user_context.py,
> views_mcp_remote → src/mcp_remote/http.py, template_helpers → src/utils/template_helpers.py.
> 
> 설계 문서: v0.3/data/phase-7-ui-renewal/design-2026-10/bundles/v1-sunset-prep.md
> 의존: src/services/, src/utils/metric_registry.py
> 주의: 기존 뷰는 v0.2 스키마 기준 — 새 스키마와 혼용 금지

### `app.py` (236줄) — RunPulse integration workbench web app.

- functions: create_app

### `auth_cf.py` (157줄) — Cloudflare Zero Trust 헤더 기반 사용자 식별 미들웨어.

- functions: init_cf_auth, get_current_user_email

### `auth_required.py` (50줄) — 인증 필요(401) 응답 — `/api/` 는 JSON 봉투, 그 외(화면 요청)는 로그인 안내 HTML (E-03).

- functions: login_target, auth_required_response

### `gunicorn_logging.py` (24줄) — gunicorn 로거 — 캘린더 구독 토큰(/feeds/cal/<token>.ics)을 접근 로그에서 마스킹.

- class **RedactingLogger**: access
- functions: redact

### `request_guard.py` (177줄) — 요청 경계 보호 — Origin 관문·봉투 경로 규칙·403 응답 (SRV 2.1, ADR-048). 앱 셸(`src/web/`) 전용.

- functions: is_envelope_path, forbidden_response, guard_mode, is_exempt, allowed_origins, request_origin, same_origin, init_request_guard

### `response_policy.py` (142줄) — 앱 전역 응답 정책 — 보안 헤더(공통)와 표면별 CSP (E-01, ADR-049).

- functions: classify_surface, csp_v2_mode, build_csp, common_headers, csp_header_for, default_index_path, apply_policy, init_response_policy

### `spa_static.py` (132줄) — SvelteKit 정적 빌드(`frontend/build`) 서빙 정책 — `/v2/` 경로 판정·캐시 규칙·인라인 스크립트 해시.

- functions: resolve_v2, cache_control_for, inline_script_hashes, serve_v2_response

### `v1_retired.py` (86줄) — 퇴역한 v1 화면·동작 URL — GET 은 v2 대응 화면으로 302, POST 는 410 (AUDIT-SERVICE-LAYER 2단계, ADR-056).

- functions: gone_response

### `views_strava_oauth.py` (92줄) — Strava OAuth2 시작·콜백 — `/connect/strava/oauth-start`·`/connect/strava/callback`.

- functions: strava_oauth_start, strava_oauth_callback

### `views_training_export.py` (42줄) — 훈련 계획 ICS 다운로드 라우트 (v1 push-garmin/push-caldav 는 S4-70 에서 제거).

- functions: training_export_ics

## `src/training/`

> 훈련 계획 및 프로그램 관리.
> 
> 설계 문서: v0.3/data/phase-7(preview).md

### `adjuster.py` (126줄) — 컨디션 기반 당일 훈련 계획 조정.

- functions: adjust_todays_plan

### `caldav_push.py` (136줄) — CalDAV 캘린더 연동 — 훈련 계획을 외부 캘린더에 등록·갱신·삭제 (ADR-036).

- class **CalDavUnavailable**: 없음
- functions: push_range, sync_after_replan, test_connection

### `constraints.py` (121줄) — 주간 제약 규칙(순수) — 폭염 보정·차단일 재분배·B 레이스 미니 테이퍼·교차훈련 대체 (DESIGN-U16 §3.5).

- functions: heat_tag, heat_adjust, redistribute_blocked, b_race_week, race_impact, cross_substituted

### `fatigue.py` (168줄) — 공용 피로도·컨디션 판정 — wellness(Body Battery/수면/스트레스) + TSB 결합.

- functions: get_todays_wellness, get_latest_tsb, fatigue_level, readiness_decision

### `garmin_push.py` (163줄) — Garmin Connect 워크아웃 전송 — 훈련 계획을 워치 + 캘린더에 등록.

- functions: push_workout_to_garmin

### `goals.py` (231줄) — 훈련 목표 CRUD.

- functions: get_rules_version, effective_rules_version, set_rules_version, set_reported_load, get_reported_load, add_goal, list_goals, get_goal, get_active_goal, update_goal, complete_goal, cancel_goal

### `hr_zone_bpm.py` (30줄) — 플랜 심박존 번호 → 러너 본인 LTHR 기준 bpm 구간 (Friel 5존, physio.zones_lthr).

- functions: latest_lthr, zone_bpm

### `interval_calc.py` (221줄) — 인터벌 트레이닝 처방 계산.

- functions: prescribe_interval, prescribe_from_vdot

### `ladder_apply.py` (93줄) — 품질 세션 사다리 처방 적용(순수, E8) — 사다리 단계(progression.py)를 v2 주간 행의 interval·tempo·long_mp 처방에 덮어쓴다.

- functions: long_mp_structure, apply_ladder

### `long_run_rules.py` (192줄) — 롱런 하한·상한 규칙(순수) — 엔진 후처리·주기화·게이트가 같은 함수를 부른다 (DESIGN-U16-LONGRUN §3~§5).

- class **LongCtx**: 없음
- class **LongBudget**: 없음
- functions: abs_min_km, basis_km, time_cap_km, abs_cap_km, share_ratio, long_floor_km, prog_cap_km, long_cap_km, min_viable_week_km, budget_floor_km, plan_long_budget, feasible_week_km

### `marathon_rules.py` (64줄) — 마라톤 페이스(MP) 규칙 R6(순수) — 처방 MP, 롱런 페이스, long_mp 비중, 테이퍼 MP 세션 (DESIGN-U16 §2.3).

- functions: prescribed_mp, long_run_pace, long_mp_km, taper_week1_mp_km, race_week_session, mp_now_from_prediction

### `match_hooks.py` (39줄) — 동기화 후 계획↔활동 매칭 훅 — 신규 활동이 있을 때만 최근 N주를 재매칭하고 결과를 반환한다(HSR-5 b, HSR-9).

- functions: count_canonical, run_post_sync_match

### `match_select.py` (62줄) — 계획↔활동 매칭 선택 규칙(순수) — 같은 날 활동 중 계획에 맞는 하나를 고르고, 결과 라벨을 분류한다.

- functions: compatible, pick_activity, is_done, classify_outcome

### `matcher.py` (266줄) — 날짜 기반 계획 ↔ 실제 활동 자동 매칭 + session_outcomes 저장.

- functions: match_week_activities, save_skipped_outcome, get_actual_activities_for_week

### `matcher_context.py` (123줄) — 세션 결과 컨텍스트 — 활동 HR 존 분포·훈련 당일 컨디션 스냅샷(matcher.py 에서 분리).

- (public API 없음)

### `outcome_store.py` (59줄) — 세그먼트 이행 결과 저장(P7-PRED-43) — 매칭된 계획·활동 쌍에 v2 비교(outcome_v2.compare)와 소스 컴플라이언스를 기록.

- functions: update_outcome_v2

### `outcome_v2.py` (130줄) — 계획↔실행 세그먼트 비교(순수, P7-PRED-42) — 계획 단계 구조(structure_json)와 실행 bout(classifier v2 json)를 맞춰 이행률 산출.

- functions: expand_work, is_continuous, compare_continuous, compare, prediction_note

### `periodization.py` (117줄) — 목표 대회 역산 주기화(순수) — 대회 주에서 거꾸로 감량·피크·빌드 구간을 배치하고 주간 거리·롱런을 점진 증가시킨다.

- class **WeekTarget**: 없음
- functions: build_schedule

### `personalize.py` (35줄) — 개인화 규칙(순수) — 복귀 구간 램프율과 시작 롱런 (DESIGN-U16-PLAN-ENGINE §3.2, v2 전용).

- functions: is_comeback, comeback_ceiling, next_level, start_long_km

### `plan_anchor.py` (56줄) — 재계획 anchor 접기(순수 + 조회) — plan_replans 의 적용된 anchor 이후 주만 새 시작 부하로 다시 만든 일정으로 바꾼다(ADR-035 부록 R).

- class **Anchor**: 없음
- functions: load_anchors, fold

### `plan_backtest.py` (237줄) — 계획 엔진 백테스트(읽기 전용) — v1/v2 엔진을 같은 시나리오로 돌려 plan_gates 로 판정한다.

- class **Scenario**: start_monday
- functions: workout_mask, rest_mask, rows_to_weekplan, engine_v1, engine_v2, grid_scenarios, seed_grid_history, history_inputs, history_scenarios, judge, run_scenario, summarize

### `plan_backtest_replan.py` (83줄) — 재계획(v1 계획 중간 anchor 에서 v2 로 전환) 백테스트 — 전환 이후 주(꼬리)를 게이트로 판정한다 (PLAN-ENGINE E7).

- functions: engine_replan, run_replan_scenario, replan_grid, run_replan_grid

### `plan_finalize.py` (67줄) — 주간 계획 최종 정합화(PLN-4) — 변형이 모두 끝난 뒤 행 불변식을 검사하고 자동 보정한다.

- functions: week_violations, finalize_week

### `plan_first_week.py` (63줄) — 시작 주(부분 주) 보정 — PLN-32 a · PLN-45 b-lite.

- functions: classes_run_between, trim_first_week

### `plan_gates.py` (182줄) — 계획 백테스트 게이트(순수) — 주간 계획이 구조 불변식(G1~G9)과 실행 가능성(F1~F6)을 지키는지 판정한다.

- class **Session**: 없음
- class **WeekPlan**: km, run_days, long_km, mp_session_km
- class **GateResult**: ok
- functions: g1_rest_days, g3_min_session, g4_mp_sessions, g5_taper, g6_ramp, g7_mp_not_faster, serialize, g8_deterministic, f1_start_fit, f2_peak_long, f3_peak_week, f4_total_ratio, f5_race_pace

### `plan_gates_long.py` (108줄) — 롱런 게이트(순수) — G2a 공유 상한·G2b 외피·G9 하한·F6 진행 (DESIGN-U16-LONGRUN §4.4).

- functions: week_ctx, g2a_long_cap, g2b_long_envelope, g9_long_floor, f6_long_step

### `plan_overlay.py` (65줄) — 수락된 계획 조정(plan_adjustments)을 planned_workouts 행에 읽기 시점으로 겹쳐 적용 (ADR-035).

- functions: live_adjustments, apply

### `plan_readiness.py` (65줄) — 계획 준비 볼륨·경고 — 피크 롱런 하한을 담을 주간 거리에 대회 전까지 닿는지 판정한다 (DESIGN-U16-LONGRUN §5.2-5).

- functions: ready_week_km, cold_peak_km, readiness_warning, plan_warnings

### `plan_replace.py` (63줄) — 계획 구간 교체(ADR-035 부록 R) — [start, end] 의 planner 행을 새 계획으로 바꾸되 이력이 있는 행은 지킨다.

- functions: replace_range

### `plan_structure.py` (43줄) — 계획 행 → 세그먼트 구조(structure_json, 순수) — 거리뿐 아니라 세트 수·반복 거리·구간 페이스로 이행을 판정하기 위한 기준.

- functions: structure_for_plan

### `planned_query.py` (51줄) — 주간 planned_workouts 조회(결과·대체됨 플래그 포함) — planner.py 에서 분리.

- functions: get_planned_workouts

### `planner.py` (231줄) — 규칙 기반 주간 훈련 계획 생성 (v2 — 논문 기반 재설계).

- functions: generate_weekly_plan

### `planner_config.py` (207줄) — 훈련 계획 — 상수 및 설정/메트릭 조회 헬퍼.

- class **WeekdaysRequired**: 없음
- functions: load_prefs, resolve_run_weekdays, resolve_long_run_weekday, weekdays_to_mask, get_available_days, get_latest_fitness, get_vdot_adj, get_eftp, get_marathon_shape_pct, get_week_index

### `planner_rules.py` (325줄) — 훈련 계획 — 훈련 단계·볼륨·Q-day·페이스·볼륨 배분·설명 규칙.

- functions: weeks_to_race, plan_weeks_until_race, plan_start_monday, apply_race_week, training_phase, resolve_distance_label, weekly_volume_km, assign_qday_slots, assign_long_run_slot, get_paces_from_vdot, pace_range, distribute_volume, description

### `planner_schedule.py` (220줄) — 목표 대회 역산 주간 목표 조회 — 최근 훈련량(DB)을 읽어 periodization.build_schedule 에 넣는다.

- functions: recent_load, recent_long_max, recent_avg_km, cold_start_km, start_load, schedule_for_goal, recent_run_days_per_week, week_cap_km, plan_start_source, week_target

### `planner_store.py` (117줄) — planner 행 저장 단일 진입점(PLN-38) — planned_workouts 에 source='planner' 행을 넣는 유일한 경로.

- functions: write_planner_rows, save_weekly_plan, ensure_user_training_prefs, upsert_user_training_prefs, set_workout_weekdays, set_long_run_weekday

### `planner_v2.py` (207줄) — 계획 규칙 v2 후처리(DESIGN-U16) — v1 주간 행에 MP 세션·롱런 페이스·주간 구조 규칙을 입힌다.

- functions: apply_v2, apply_for_goal

### `planner_v2_long.py` (107줄) — 계획 규칙 v2 롱런 후처리 — 예산(§5.1)으로 러닝 일수·롱런 거리를 정하고 주간 합계를 보존해 재분배한다.

- functions: total, rebalance, trim_run_days, plan_long_week, long_fill_km

### `progression.py` (46줄) — 품질 세션 진행 사다리(순수) — 유형별 단계 정수와 R5 라벨 기반 승급·유지·강등 (DESIGN-U16 §3.3).

- functions: max_step, next_step, prescription

### `readiness.py` (458줄) — 훈련 준비도 분석 + 목표 달성 가능성 예측.

- functions: vdot_to_time, get_taper_weeks, get_recommended_weeks, recommend_weekly_km, get_phase_for_week, analyze_readiness

### `rematch.py` (131줄) — 기존 계획 정정 도구 — 자동 매칭 재평가 + 대회일 기준 미래 주차 재생성.

- functions: rematch, rematch_goal, replan_future, main

### `run_history.py` (37줄) — 커넥션 단위 러닝 거리 이력 캐시 — v_canonical_activities(윈도우 뷰, 조회당 ~8ms)를 요청당 1회만 읽는다.

- functions: run_rows, window_distances

### `week_compliance.py` (253줄) — 날짜별 유효 계획·이행 수치 — UX 리뷰 31-coach-plan design §4.1 R1·R2·R3·R5 (읽기 시점 계산).

- functions: original_of, outcome_label, reasons_for, compute

### `week_structure.py` (132줄) — 주간 구조 규칙 R7(순수) — 러닝 일수 기본값, 롱런 상한, 최소 세션 병합·재분배 (DESIGN-U16 §2.3).

- functions: default_run_days, default_ctx, long_ratio, long_cap_km, feasible_week_km, apply_week_structure, spill

### `weekly_adapt.py` (78줄) — 주간 적응 규칙(순수, DESIGN-U16 §3.4) — 지난주 이행도로 다음 주 목표 km·퀄리티 수·사다리 동결을 정한다.

- class **AdaptInput**: 없음
- class **AdaptDecision**: 없음
- functions: decide, apply_to_rows

## `src/utils/`

> 공유 유틸리티.
> 
> DB 헬퍼, 메트릭 레지스트리, 시맨틱 그룹, rate limiter 등.
> 다른 모듈이 공통으로 사용하는 기능만 배치.
> metric_registry는 category의 single source of truth.
> 
> 설계 문서: v0.3/data/architecture.md
> 주의: db_helpers의 upsert 함수는 Phase 3 sync에서만 호출.
>       서비스 레이어는 read 함수만 사용.

### `activity_types.py` (121줄) — 활동 유형 정규화.

- functions: normalize_activity_type, sport_family, family_raw_types, family_clause

### `api.py` (189줄) — httpx 기반 HTTP GET/POST 래퍼. 재시도 및 에러 처리.

- class **ApiError**: 없음
- functions: get, get_with_headers, post

### `canonical.py` (25줄) — 캐노니컬 활동 — 같은 활동의 소스 사본(Garmin·Intervals·Strava·Runalyze) 중 대표 1개(`v_canonical_activities`).

- functions: canonical_activity_id, group_activity_ids

### `clipboard.py` (44줄) — termux-clipboard-set 래퍼 유틸리티.

- functions: copy_to_clipboard, handle_clipboard_option

### `config.py` (203줄) — 설정 파일(config.json) 로드/저장 유틸리티.

- functions: get_config_path, enabled_sources, is_source_enabled, set_sync_source, load_config, save_config, update_service_config, redact_config_for_display

### `credential_store.py` (186줄) — 자격증명 암호화/복호화 유틸리티 (Fernet AES-128-CBC + HMAC-SHA256).

- functions: encrypt_config_credentials, decrypt_config_credentials, generate_key, encrypt_value, decrypt_value

### `daniels_table.py` (146줄) — Jack Daniels VDOT 유틸 — 훈련 페이스·레이스 시간은 Daniels–Gilbert 공식(`metrics/prediction/daniels.py`)으로 계산,

- functions: get_training_paces, get_race_predictions, get_marathon_volume_targets, get_race_volume_targets, vdot_to_t_pace, t_pace_to_vdot

### `db_helpers.py` (766줄) — RunPulse v0.3 DB 헬퍼 유틸리티.

- functions: upsert_payload, get_payload, upsert_activity, get_activity, get_activity_list, upsert_metric, upsert_metrics_batch, get_primary_metric, get_primary_metrics, get_all_providers, get_metrics_by_category, get_metric_history, upsert_daily_wellness, get_db_status, upsert_laps_batch, upsert_streams_batch, load_activity_streams, upsert_best_efforts_batch

### `db_status.py` (147줄) — DB 상태 대시보드 — 빠른 현황 확인.

- functions: get_status, print_status, main

### `dedup.py` (293줄) — 중복 활동 매칭 유틸리티 (timestamp ±5분, distance ±3%).

- functions: distance_matches, is_duplicate, find_duplicates, assign_group_id, auto_group_all, assign_group_to_activities, remove_from_group

### `format_ko.py` (78줄) — 한국어 표시 포맷터 — Coach 규칙 답변·근거 칩이 같은 숫자 표기를 쓰도록 하는 단일 소스 (30-coach-chat §4.5).

- functions: fmt_distance, fmt_pace, fmt_duration, fmt_gap, fmt_signed, fmt_int, workout_ko, grade_ko, sanitize

### `korean_josa.py` (29줄) — 한국어 조사 선택 — 받침 유무로 '이/가'·'은/는'을 고른다('이(가)' 템플릿 노출 방지, M-31).

- functions: has_final, josa

### `log_config.py` (39줄) — 로깅 중앙 설정 — 모든 진입점에서 setup_logging() 한 번 호출.

- functions: setup_logging

### `metric_def.py` (24줄) — MetricDef — 메트릭/컬럼 정의 dataclass (metric_registry·metric_defs_* 공용, 순환 import 방지).

- class **MetricDef**: 없음

### `metric_defs_layer1.py` (89줄) — 메트릭 정의 — Layer 1 (activity_summaries·daily_wellness 컬럼). metric_registry가 합쳐서 사용.

- (public API 없음)

### `metric_defs_load.py` (146줄) — 메트릭 정의 — Layer 2 hr~load 도메인. metric_registry가 합쳐서 사용.

- (public API 없음)

### `metric_defs_misc.py` (175줄) — 메트릭 정의 — Layer 2 efficiency~meta/athlete 도메인. metric_registry가 합쳐서 사용.

- (public API 없음)

### `metric_groups.py` (150줄) — 메트릭 의미 그룹핑 — 소스 비교 뷰 지원 (보강 #8).

- functions: get_group_for_metric, get_group_members

### `metric_label_texts.py` (115줄) — 지표 한 줄 설명(description_short)·상태별 행동 힌트(action_hint) — B-4 1차 범위(기본 8 + 대표 20).

- (public API 없음)

### `metric_label_texts_c.py` (37줄) — 지표 한 줄 설명 2차분(M-07) — 상세 화면에 설명이 비던 지표. 문구는 TXT-1 확정.

- (public API 없음)

### `metric_labels.py` (134줄) — 메트릭 표시 이름 SSOT — 레지스트리 canonical name → (name_ko, abbr). ADR-018.

- class **MetricLabel**: 없음
- functions: label_for

### `metric_priority.py` (139줄) — RunPulse 메트릭 우선순위 해소 (Provider Priority Resolution) v0.3

- functions: get_provider_priority, resolve_primary, resolve_for_scope, resolve_all_primaries

### `metric_registry.py` (111줄) — RunPulse 메트릭 레지스트리 v0.3.1

- functions: canonicalize, get_metric, list_by_category, list_by_scope, list_by_storage

### `pace.py` (73줄) — 페이스 변환 유틸리티 (초 ↔ 분:초, km/h ↔ min/km).

- functions: seconds_to_pace, pace_to_seconds, kmh_to_pace, pace_to_kmh, format_duration

### `provider_matrix_rows.py` (116줄) — Provider 매트릭스 행 정의 SSOT (S6, ADR-021).

- class **MatrixRow**: providers
- functions: get_row, compare_group_for_slug, normalize_provider

### `public_url.py` (14줄) — 외부에 노출되는 앱 기준 URL — PUBLIC_BASE_URL 환경변수 우선, 없으면 요청 url_root.

- functions: public_base_url

### `rate_window.py` (46줄) — 프로세스 메모리 슬라이딩 윈도 레이트 리미터 (워커 1개 전제).

- functions: hit, count, remaining, reset

### `raw_payload.py` (117줄) — source_payloads 저장/병합 유틸리티.

- functions: store_raw_payload, update_changed_fields, fill_null_columns

### `reference_day.py` (71줄) — '오늘' 기준일 헬퍼 — 최근 활동의 UTC 오프셋으로 사용자 현지 날짜를 구한다 (TZ T5, TZ-17/18/21).

- functions: reference_offset, reference_today

### `sync_gates.py` (79줄) — 동기화 게이트 — 429/인증 만료 후 재시도 가능 시각(sync_gates 테이블, 사용자별 sync_jobs.db).

- class **Gate**: remaining_sec
- functions: gate, wait_sec, bump_backoff, block, clear

### `sync_jobs.py` (262줄) — 백그라운드 동기화 작업 관리 — DB 기반 상태 추적 (sync_jobs 테이블).

- class **SyncJob**: progress_pct, current_to, rate_limit
- functions: windows, insert_job, create_job, get_job, get_active_job, get_latest_job, update_job, list_recent_jobs

### `sync_jobs_maintenance.py` (52줄) — 원장 정리(유지보수) — 재시작·stale 로 남은 running/pending 행을 stopped 로 닫는다.

- functions: cleanup_stale_running_jobs, cleanup_stale_running_jobs_all_users

### `sync_jobs_schema.py` (57줄) — sync_jobs.db 스키마 — 테이블 생성과 원장 열(error_code·http_status·source_path·counts_json·trigger·started_at·finished_at·result_json·params_json) 멱등 보장.

- functions: ensure_ledger

### `sync_ledger_query.py` (89줄) — 동기화 원장 읽기 전용 질의 — 실행 중·마지막 성공·자동 실행 시각을 sync_jobs.db 한 곳에서 낸다(부작용 없음).

- functions: busy_job, is_busy, last_success_at, last_auto_run, legacy_card_states

### `sync_policy.py` (176줄) — 동기화 정책 — 서비스별 rate limit / cooldown / 기간 제한 정책 정의 및 검사.

- class **SyncPolicy**: 없음
- class **SyncGuardResult**: 없음
- functions: check_incremental_guard, check_range_guard, should_reduce_expensive_calls

### `template_helpers.py` (204줄) — Phase 5 템플릿 헬퍼 — UI와 AI context 공용 포맷/해석 함수.

- functions: format_distance, format_pace, format_duration, format_speed, format_time_prediction, format_metric, interpret_metric_level, metric_level_color, confidence_badge, provider_badge, metric_display_name, metric_unit

### `timefmt.py` (67줄) — 시각 직렬화·현지화 단일 출처 (TZ-1~, patterns/timezone-display.md).

- functions: to_iso_instant, to_local_wallclock, offset_between_sec

### `tz_peers.py` (203줄) — 교차 소스 시간대 추정 — 다른 소스의 같은 활동에서 UTC 오프셋을 빌린다 (TZ T2, ADR-052).

- class **PeerTime**: 없음
- class **PeerMatch**: 없음
- class **PeerTzIndex**: add_confirmed, build, lookup, nearest_confirmed

### `user_context.py` (133줄) — 사용자 컨텍스트 — request context 없는 스레드/subprocess에서 user_id를 해석한다.

- class **InvalidUserId**: 없음
- class **NoUserContext**: 없음
- functions: mask_uid, validate_uid, users_root, list_user_ids, set_current_user, clear_current_user, set_current_job, current_job, resolve_user_id, project_root, get_current_user_id, db_path

### `vo2max_source.py` (53줄) — Garmin VO2max 값 선택 — 일별 정밀값(maxmet)과 활동별 정수값 중 더 최근 측정 우선 (DESIGN-GARMIN-VO2MAX-PRECISE D3).

- functions: garmin_vo2max_between, garmin_vo2max_asof

### `wellness_source.py` (49줄) — daily_wellness 값의 항목별 출처(provider) 기록·조회 — daily_wellness_source (v52, ADR-073).

- functions: record, providers_for, fill_if_null

### `worker_count.py` (53줄) — 웹 프로세스 워커 수 추정 — gunicorn `--workers`/`-w`, `GUNICORN_CMD_ARGS`, `WEB_CONCURRENCY`. 메모리 상태 기능의 단일 워커 전제 점검용.

- functions: detect_worker_count, check_single_worker

### `zones.py` (90줄) — HR존 및 페이스존 계산 유틸리티.

- functions: hr_zones, get_hr_zone, pace_zones, get_pace_zone

## `src/validation/`

> RunPulse 데이터 검증 패키지.
> 
> 초기 데이터 적재 후 파이프라인 정합성을 자동 검증합니다.
> 12개 체크: row_counts, source_distribution, unmapped_metric_ratio,
> metric_density, primary_uniqueness, provider_distribution,
> dedup_consistency, data_quality, wellness_coverage,
> fitness_continuity, referential_integrity, engine_coverage.
> 
> 사용법:
>     from src.validation.validator import DataValidator
>     results = DataValidator(conn).run_all()

### `__main__.py` (92줄) — python -m src.validation CLI 진입점.

- functions: main

### `validator.py` (334줄) — DataValidator — 12개 데이터 정합성 체크.

- class **CheckResult**: 없음
- class **DataValidator**: run_all

## `src/mcp_remote/`

> MCP 원격/공용 코어 — stdio(src/mcp_server.py)와 HTTP(/mcp)가 공유하는 프로토콜·안전 장치.
> 
> - protocol.py   : JSON-RPC 처리(허용 도구 집합·연결 팩토리 주입, 프로토콜 버전 협상)
> - safe_conn.py  : 읽기 전용 SQLite 연결(ro + query_only + authorizer + 시간 제한)
> - policy.py     : 원격 노출 도구 분류(REMOTE_TOOLS / REMOTE_DENIED)
> - token_index.py: Bearer 토큰 인덱스(data/mcp_tokens.db, 해시만 저장)
> - audit.py      : 호출 감사 로그(mcp_audit)
> - http.py       : 원격 MCP HTTP 엔드포인트 POST /mcp (Flask Blueprint, V1S-3 — src/web/views_mcp_remote.py 에서 이관)
> 설계: v0.3/data/phase-7-ui-renewal/ux-review-2026-09/DESIGN-MCP-REMOTE.md

### `audit.py` (83줄) — 원격 MCP 호출 감사(mcp_audit) 기록·정리·조회, IP 해시. 토큰·원문 IP는 저장하지 않는다.

- functions: ip_hash, record, purge, query

### `http.py` (132줄) — 원격 MCP 엔드포인트 — POST /mcp (Streamable HTTP, JSON 단발·무상태, Bearer 토큰 인증).

- functions: enabled, mcp_endpoint

### `policy.py` (20줄) — 원격(HTTP) 노출 도구 정책 — 모든 도구는 REMOTE_TOOLS·REMOTE_DENIED·LOCAL_ONLY_TOOLS 중 하나로 분류돼야 한다.

- functions: unclassified_tools

### `protocol.py` (92줄) — MCP JSON-RPC 처리 코어 — 전송(stdio/HTTP)과 무관. 연결 팩토리·허용 도구 집합을 주입받는다.

- functions: negotiate_version, handle_message

### `safe_conn.py` (41줄) — 읽기 전용 SQLite 연결 — mode=ro + query_only + authorizer(ATTACH 포함 쓰기 거부) + 쿼리 시간 제한.

- functions: connect_readonly

### `token_index.py` (164줄) — 원격 MCP Bearer 토큰 인덱스 (data/mcp_tokens.db) — 발급·목록·폐기·조회·사용 기록.

- class **TokenError**: 없음
- functions: index_path, connect, hash_token, issue, list_tokens, revoke, revoke_all, lookup, touch

## `src/api/`

> Phase 7 `/api/v1/` 블루프린트 — SvelteKit(v2)용 JSON API.
> 
> 기존 v1 뷰의 `{ok, error}` ad-hoc 포맷과 달리, `05-tech-architecture.md` §3.3이 정한
> `{data, meta?}` / `{error: {code, message}}` 포맷을 쓴다 — SvelteKit `apiFetch()`
> 클라이언트가 `res.json().data`를 그대로 destructure하기 때문(같은 문서 §4.2).
> 
> 새 비즈니스 로직 없음 — routes_*.py는 src/services/의 기존 함수를 그대로 호출한다.
> 
> 설계 문서: v0.3/data/phase-7-ui-renewal/05-tech-architecture.md §3

### `routes_ai_queue.py` (69줄) — `/api/v1/ai/queue*` — Claude 큐 상태 조회·핑 (V2-AI-CLAUDE-QUEUE E1). 핑은 쓰기라 Origin 관문 대상.

- functions: get_ai_queue, get_ai_queue_status, ping_ai_queue

### `routes_auth.py` (58줄) — 인증 상태 API — GET /api/v1/auth/session (공개 경로, AUTH_MODE=registry 에서 의미 있음).

- functions: get_auth_session, post_auth_invite

### `routes_calendar_feed.py` (91줄) — 캘린더 구독 공개 피드 — GET|HEAD /feeds/cal/<token>.ics (토큰 인증, 세션·쿠키 없음).

- functions: client_family, calendar_feed

### `routes_coach.py` (293줄) — /api/v1/coach — threads(+:id, +:id/messages) · messages(:id, /stream, /cancel, /regenerate) · suggestions · activity-context · engine · consent.

- functions: get_coach_suggestions, get_coach_activity_context, get_coach_threads, post_coach_threads, get_coach_thread_detail, post_coach_thread_messages, get_coach_message, get_coach_message_stream, post_coach_cancel, post_coach_regenerate, get_coach_engine, put_coach_consent

### `routes_context.py` (172줄) — `/api/context-episodes*` — 질병·부상·여행·고도 컨텍스트 에피소드와 AI 동의 (NEW-40, ADR-035 v3).

- functions: list_episodes, create_episode, confirm_episode, dismiss_episode, close_episode, remove_episode, get_consent, post_consent

### `routes_csp_report.py` (116줄) — `POST /api/v1/csp-report` — 브라우저 CSP 위반 보고 수신(로그 전용, DB 저장 없음, D6).

- functions: is_extension, parse_reports, csp_report

### `routes_data.py` (270줄) — `/api/v1/data/*` — 데이터 관리(동기화 상태 등). 40-v2-unimplemented design §7.3.

- functions: get_sync_state, post_data_sync, get_sync_estimate, cancel_sync_run, get_data_summary, get_data_sources, get_data_source, get_data_runs, patch_data_source, get_sync_auto, patch_sync_auto, post_data_recompute, get_data_job, connect_data_source, test_data_source, disconnect_data_source

### `routes_data_ai.py` (66줄) — AI 설정 라우트 — GET/PATCH /data/settings/ai, POST /data/settings/ai/test (F-DATA-12).

- functions: get_ai_settings, patch_ai_settings, test_ai_connection

### `routes_data_calendar.py` (56줄) — `/api/v1/data/calendar-feed` — 캘린더 구독 주소 조회/발급·재발급/해제. design ICS-SUBSCRIBE §6.

- functions: get_data_calendar_feed, post_data_calendar_feed, delete_data_calendar_feed

### `routes_data_export.py` (74줄) — `/api/v1/data/export*` — 빠른 CSV 스트림, 아카이브 작업, 내보내기 이력/다운로드. design §2.4·§7.2, data-export §2.3.

- functions: post_data_export, get_data_exports, download_data_export

### `routes_data_garmin.py` (119줄) — `/api/v1/data/sources/garmin/*` — Garmin 비밀번호 로그인·MFA·토큰 붙여넣기·로컬 동기화 키트. 설계: garmin-connect.md §3.4·§3.5.

- functions: garmin_connect, garmin_mfa, garmin_mfa_cancel, garmin_token, garmin_local_kit_script, local_env_text, garmin_local_kit_env

### `routes_data_import.py` (95줄) — `/api/v1/data/import*` — 업로드+미리보기, 실행 작업, 가져오기 이력. design §2.4 가져오기.

- functions: post_data_import_preview, post_data_import, get_data_imports, get_data_import

### `routes_data_profile.py` (77줄) — `/api/v1/data/profile*` — 러너 기준값 조회·미리보기·저장 (routes_data 에서 분리, D-07·D-08 상태 검사).

- functions: get_data_profile, preview_data_profile, patch_data_profile

### `routes_deep_analysis.py` (56줄) — `/api/v1/coach/deep*` — 사용자 요청 심화 분석 시작(코치 스레드 생성)·조회·취소 (V2-AI-CLAUDE-QUEUE E5-d).

- functions: deep_state, deep_start, deep_cancel

### `routes_dev.py` (41줄) — 개발용 사용자 전환 API — GET /api/v1/dev/users, POST /api/v1/dev/switch-user (V1-8, SRV 2.5).

- functions: get_dev_users, post_dev_switch_user

### `routes_garmin_local_sync.py` (116줄) — Garmin 로컬 동기화 수신 — `POST /api/garmin/local-sync` (외부 클라이언트 `scripts/garmin_local_sync.py`).

- functions: garmin_local_sync

### `routes_insights.py` (52줄) — `/api/v1/insights*` — 능동 인사이트 사건 조회·확인·닫기 (V2-REPAIR D2).

- functions: get_insights, post_insight_dismiss, post_insight_seen

### `routes_library.py` (303줄) — GET /api/v1/library/activities(+:id, +:id/providers) + /archive + /metrics/:slug + /wellness — Phase 7a/7b.

- functions: get_library_activities, get_library_activity_detail, get_library_metric_breakdown, get_library_activity_providers, get_library_metrics_browser, get_library_metric_trend, get_library_wellness, get_library_providers_status, get_library_providers_coverage, get_library_providers_matrix, get_library_providers_pairs, get_library_wellness_trend, get_library_archive

### `routes_library_activities.py` (42줄) — GET /api/v1/library/activities/facets · /summary — 목록 칩·월/주 요약 (UX 리뷰 20 §7-2 ⑤, B-3).

- functions: invalid_filter, get_library_activity_facets, get_library_activity_summary

### `routes_library_balance.py` (46줄) — GET /api/v1/library/metrics/training-balance — Training Balance Radar 6축 (07 §7d, balance-radar 설계 §6).

- functions: get_library_training_balance

### `routes_library_export.py` (48줄) — 활동 원본 링크·GPX 내보내기 — /api/v1/library/activities/<id>/source-links · export.gpx (ADR-022).

- functions: get_activity_source_links, get_activity_gpx

### `routes_library_feedback.py` (63줄) — 활동 피드백(RPE·통증·메모) GET/PUT/DELETE — /api/v1/library/activities/<id>/feedback (ADR-022).

- functions: get_activity_feedback, put_activity_feedback, delete_activity_feedback

### `routes_library_milestones.py` (34줄) — GET /api/v1/library/milestones — 마일스톤 전체 이력(최신순, 커서 페이지네이션·종류 필터, ADR-057).

- functions: get_library_milestones

### `routes_library_streams.py` (57줄) — GET /api/v1/library/activities/:id/streams + 활동 하위 경로의 잘못된 id JSON 봉투 (UX 리뷰 A-20·A-22).

- functions: get_library_activity_streams, bad_library_activity_path

### `routes_mcp_tokens.py` (84줄) — `/api/v1/settings/mcp-tokens` — 원격 MCP 토큰 목록/발급/폐기(세션 사용자 한정). design MCP-REMOTE R8.

- functions: get_mcp_tokens, post_mcp_token, delete_mcp_token

### `routes_me.py` (57줄) — 사용자 설정 API — /api/v1/me/preferences (ADR-023). 저장소만 제공하며 `/` 분기 연결은 G0 작업.

- functions: get_preferences, patch_preferences

### `routes_plan.py` (297줄) — GET /api/v1/coach/plan/* 조회 + POST /api/v1/coach/plan 생성 + GET /api/v1/coach/plan/adaptation — Phase 7b.

- functions: get_active_plan_route, get_adherence_review_route, get_restorable_plans_route, get_plan_weeks_route, get_plan_adjustment, get_plan_adaptation, get_plan_by_id, get_plan_templates, get_session_detail_route, save_session_note_route, create_plan, restore_plan_route

### `routes_plan_adjust.py` (186줄) — `/api/v1/coach/plan/adjustments*` — 계획 조정 수락·되돌리기·이력 (ADR-035).

- functions: accept_plan_adjustment, revert_plan_adjustment, plan_workout_action, plan_workout_action_preview, list_plan_adjustments, plan_advisories

### `routes_plan_draft.py` (71줄) — `/api/v1/coach/plan/draft*` — AI 플랜 초안 생성·조회·적용 (V2-AI-CLAUDE-QUEUE E5-c).

- functions: plan_draft_state, plan_draft_start, plan_draft_apply

### `routes_plan_replan.py` (168줄) — `/api/v1/coach/plan/replan*` — 안전한 재계획 미리보기·적용·되돌리기 (ADR-035 부록 R).

- functions: replan_preview, plan_methods, plan_methods_recommend, plan_methods_draft, replan_last, replan_apply, replan_undo, replan_garmin_targets, replan_garmin_cleanup

### `routes_prediction.py` (88줄) — GET /api/v1/prediction/compare, GET /api/v1/prediction/profile, GET /api/v1/races/candidates, PUT·DELETE /api/v1/races/<activity_id>/confirm — P7-PRED-53·71.

- functions: get_prediction_compare, get_prediction_profile, get_race_candidates, put_race_confirm, delete_race_confirm

### `routes_race_calendar.py` (211줄) — `/api/v1/race-calendar*` — 대회 캘린더 CRUD·영향 미리보기·플랜 반영·복원·되돌리기 (RC-c, S4-28).

- functions: list_races, create_race, get_race, update_race, cancel_race, race_impact_route, race_plan_route, restore_route, reopen_route

### `routes_shoes.py` (214줄) — `/api/v1/shoes*` + 활동 신발 배정 — 신발 관리 v2(V2-SHOES). 설계 shoes.md §6.

- functions: list_shoes, shoe_alert, unassigned_runs, get_shoe, shoe_activities, create_shoe, update_shoe, delete_shoe, merge_shoe, link_gear, unlink_gear, import_gear, assign_bulk, put_activity_shoe, delete_activity_shoe

### `routes_story.py` (37줄) — GET /api/v1/library/story/<period> — Phase 7 Story endpoint.

- functions: get_story

### `routes_today.py` (174줄) — GET /api/v1/today, GET /api/v1/today/checkin, POST /api/v1/today/checkin,

- functions: get_today, get_today_checkin, get_today_milestones, get_today_narrative, get_today_race_hub, post_today_checkin

### `validation.py` (252줄) — 라우트 경계 요청 검증 — 선언형 Field + `parse_body`/`parse_args` (SRV 2.2, ADR-048).

- class **FieldError**: 없음
- class **Field**: 없음
- functions: int_field, float_field, enum_field, date_field, bool_field, str_field, int_list_field, dict_field, parse_body, parse_args, json_object

## `tests/`

### `conftest.py` (241줄) — pytest 공통 fixture — v0.3 스키마.

- functions: isolated_users_root, db_conn, db_conn_default, db_conn_user, sample_config

### `helpers_garmin.py` (58줄) — Garmin 연결 테스트 공용 가짜 `garminconnect.Garmin` — 실제 로그인·네트워크 호출 없음.

- class **FakeTokenClient**: dump
- class **FakeGarmin**: login, resume_login
- functions: install

### `helpers_pred.py` (36줄) — 예측 v2 테스트 공용 시드 헬퍼(P7-PRED-11).

- functions: mem_conn, with_days, seed_run, seed_laps

### `test_a7_laps_wellness.py` (159줄) — A7: Intervals wellness 확장 지표, Intervals/Strava Lap·존 수집 테스트.

- class **TestIntervalsWellnessMetrics**: test_extra_keys, test_empty
- class **TestIntervalsLaps**: test_extract_kind_mapping, test_extract_invalid, test_fetch_saves, test_non_run_skipped, test_request_failure_is_nonfatal
- class **TestStravaLapsZones**: test_extract_laps, test_extract_zones, test_extract_zones_invalid, test_fetch_saves_laps_and_zones, test_zones_403_skipped, test_429_reraised
- functions: conn

### `test_activity_calcs.py` (172줄) — Activity-Scope calculator 테스트 (decoupling, gap, classifier, vdot, ef).

- class **TestDecoupling**: test_with_streams, test_too_short, test_no_streams
- class **TestGAP**: test_with_streams, test_no_streams
- class **TestClassifier**: test_easy_run, test_long_run, test_non_running
- class **TestVDOT**: test_compute, test_too_short, test_non_running
- class **TestEF**: test_compute, test_no_hr
- class **TestClassifierV2Segments**: test_interval_from_laps, test_continuous_tempo_auto_laps

### `test_activity_core_sanitize.py` (97줄) — 센서 미측정/GPS 글리치 값 정리 — sanitize_activity_core, ACWR 캡.

- class **TestSanitizeActivityCore**: test_zero_hr_becomes_none, test_valid_hr_is_kept, test_impossible_max_speed_becomes_none, test_plausible_max_speed_is_kept, test_input_is_not_mutated, test_save_activity_core_stores_null
- class **TestStreamHeartRate**: test_zero_heart_rate_becomes_null
- class **TestACWRCap**: test_steady_load_ratio, test_low_chronic_load_returns_empty, test_no_history_returns_empty, test_zero_ctl_returns_empty

### `test_activity_counts.py` (29줄) — activity_counts 단위 테스트 (HSR-12).

- functions: test_counts_use_running_family_not_like, test_empty_db, test_sync_state_activity_count_matches

### `test_activity_derived_v2.py` (159줄) — tests/test_activity_derived_v2.py — 1-3 활동 파생 수치(UX 리뷰 20 design S1): RE·디커플링·스트림 헬퍼.

- functions: test_easy_run_re_uses_athlete_max_not_activity_max, test_re_integrates_stream_zones, test_moving_segments_drop_stops_and_rescale_index_elapsed, test_decoupling_excludes_warmup_and_stops, test_activity_vdot_and_low_confidence_re_hidden, test_te_bands_follow_garmin_scale, test_gap_uphill_is_faster_than_actual_pace, test_gap_without_elevation_is_empty, test_u18c_measured_meta_skips_rescale, test_u18c_dwell_sum_matches_measured_moving_time, test_u18c_ctx_get_stream_meta

### `test_activity_detail_tz.py` (19줄) — 활동 상세 tz_estimated 플래그 (TZ-8).

- functions: test_tz_estimated_only_for_fallback

### `test_activity_display.py` (54줄) — activity_display.build_display 단위 테스트 (NRA-3/4/5).

- functions: test_running_pace_moving_basis, test_elapsed_fallback_basis, test_swimming_per_100m, test_strength_hides_distance_and_pace, test_cycling_speed, test_walking_pace_km, test_hiit_is_other, test_unknown_type_is_other_and_alt_only_existing, test_times_equal_when_no_moving

### `test_activity_export.py` (70줄) — 원본 링크·GPX 내보내기 테스트.

- functions: conn_ids, test_source_links_skip_unsafe_id, test_gpx_no_gps, test_gpx_ok_and_missing, test_export_routes

### `test_activity_feedback_service.py` (90줄) — activity_feedback_service 테스트.

- functions: conn, test_upsert_and_get, test_two_activities_same_day_independent, test_all_empty_deletes, test_invalid_rejected, test_pain_none_clears_sites, test_group_member_lookup_and_canonical_cleanup, test_missing_activity_raises, test_feedback_for_activities_bulk, test_delete

### `test_activity_impact_service.py` (271줄) — tests/test_activity_impact_service.py — activity_impact_service 단위 테스트.

- functions: test_non_running_returns_none, test_no_distance_returns_none, test_missing_activity_returns_none, test_ctl_delta_computed, test_ctl_delta_none_when_no_prev_day, test_tsb_none_when_missing, test_similar_distance_basis_n5, test_similar_under_min_returns_none, test_similar_same_class_preferred_over_distance, test_similar_same_course_preferred, test_similar_excludes_self_and_future, test_race_present, test_race_none_when_no_goal, test_race_ignores_past_goals, test_get_activity_detail_includes_impact_key, test_get_activity_detail_impact_none_for_non_running, test_race_uses_activity_date_not_today, test_load_is_activity_trimp

### `test_activity_list_b2.py` (131줄) — 활동 목록 입력 검증·종목 칩·행 표시 계약 테스트 (V2-AUDIT-INDIV 묶음 B2: A-14·A-17·A-18·A-19·A-31).

- functions: conn, test_parse_args_rejects_silent_fallbacks, test_parse_args_accepts_to_with_time_and_date_sort, test_like_pattern_escapes_wildcards, test_q_percent_and_underscore_match_literally, test_facets_group_non_family_types_as_other_last, test_sport_group_other_lists_hiit_and_yoga, test_list_rows_carry_display_contract, client, test_list_api_rejects_bad_paging_and_filters, test_list_api_accepts_max_per_page, test_facets_api_rejects_bad_sort

### `test_activity_list_summary.py` (118줄) — 활동 목록 facets·summary·확장 필터/정렬/행 필드 테스트 (U10, A-17/A-18/B-3).

- functions: conn, test_facets_running_group_counts_indoor, test_facets_types_respect_sport_group, test_list_type_filter_maps_long_run, test_list_sport_group_month_and_row_fields, test_list_sort_load_and_q, test_parse_args_rejects_bad_values, test_display_title_keeps_user_names, test_summary_boundary_week_in_range_only, test_summary_month_block_prev_month_pct, test_summary_prev_month_empty_is_null_and_no_month_without_param, test_summary_avg_12w_ignores_filters_and_needs_history, test_summary_shares_type_filter

### `test_activity_service.py` (318줄) — tests/test_activity_service.py — Phase 5-A 서비스 레이어 테스트.

- functions: conn, test_get_activity_list_basic, test_get_activity_list_filter_type, test_get_activity_list_filter_date_range, test_get_activity_list_pagination, test_get_activity_list_sort, test_get_activity_list_sort_injection_guard, test_get_activity_list_empty, test_get_activity_detail_core, test_get_activity_detail_metrics_by_category, test_get_activity_detail_source_comparison, test_get_activity_detail_semantic_groups, test_get_activity_detail_streams, test_get_activity_detail_streams_downsampled_over_500_points, test_get_activity_detail_not_found, test_get_activity_streams, test_get_activity_streams_source_filter, test_get_activity_streams_meta_unknown_without_row, test_get_activity_streams_empty, test_get_activity_trend, test_get_activity_trend_empty, test_list_route_preview_downsampled_and_none_without_gps, test_route_previews_skips_when_too_many, test_list_source_count_merged_and_solo

### `test_activity_splits.py` (84줄) — activity_splits — 서버 스플릿·series 계산 테스트.

- functions: test_splits_even_pace, test_splits_stop_excluded_from_pace, test_splits_partial_and_short, test_cumulative_distance_integrates_speed_when_missing, test_series_bounded_and_aligned, test_series_none_without_distance, test_detail_includes_splits_series_siblings

### `test_activity_summary_extras.py` (98줄) — activity_summary_extras 단위 테스트.

- functions: test_pace_cv_needs_three_splits, test_workout_class_and_environment, test_hr_zones_from_detail_and_device, test_source_diffs_threshold, test_verdict_text_and_none, test_verdict_running_unchanged_with_display, test_verdict_swimming_uses_label_and_100m_without_running_chips, test_verdict_strength_hr_only, test_hr_zones_from_extractor_names

### `test_activity_types.py` (82줄) — activity_types.py 단위 테스트.

- class **TestNormalizeActivityType**: test_garmin_running, test_garmin_trail, test_strava_run, test_strava_trail_run, test_strava_ride, test_intervals_run, test_unknown_type_passthrough, test_empty_string, test_case_insensitive, test_cycling_variants, test_garmin_indoor_running, test_indoor_running_case_whitespace
- class **TestSportFamily**: test_boundary_types, test_family_raw_types_running, test_family_clause, test_sport_labels_reexport, test_open_water_swim_is_swimming

### `test_adaptation_service.py` (121줄) — tests/test_adaptation_service.py — adaptation_service.get_adaptation_status() 단위 테스트.

- functions: test_acwr_zone_boundaries, test_hrv_zone_boundaries, test_get_adaptation_status_all_none, test_get_adaptation_status_acwr_latest_before_date, test_get_adaptation_status_hrv_zone, test_get_adaptation_status_hrv_null_baseline, test_get_adaptation_status_fatigue_avg

### `test_adherence_review.py` (171줄) — 지난주 이행 리뷰 — 검증·캐시·API·도구 (V2-AI-CLAUDE-QUEUE E3).

- functions: conn, test_scope_and_last_week, test_evidence_keys_and_hash, test_validate, test_build_input_none_without_goal, test_generate_caches_and_skips_unavailable, test_generate_rejects_bad_output, test_no_consent_no_call_and_hidden, test_tool_without_goal, test_route_returns_null_then_review, test_all_tools_classified, test_build_input_and_tool_with_real_week, test_prompt_lists_evidence_keys_and_rounding_ok

### `test_adj_flag_sync.py` (32줄) — R3 — adj_accepted 가 plan_adjustments(accepted) 와 동기화된다.

- functions: test_flag_follows_accepted_adjustment

### `test_adjuster.py` (120줄) — tests/test_adjuster.py — adjuster 단위 테스트.

- functions: conn, test_adjust_returns_none_no_plan, test_adjust_returns_dict_with_plan, test_adjustment_reason_parts_is_list, test_adjust_past_date_uses_that_dates_data, test_adjust_today_default_unchanged, test_adjust_past_date_no_plan_returns_none

### `test_adjuster_frequency.py` (73줄) — adjuster_frequency: 주간 빈도·수락률 하락 롤백 판정.

- functions: test_weekly_counts_and_rollback_needs_two_weeks, test_acceptance_drop_and_min_sample, test_acceptance_no_drop_when_prev_zero_or_stable, test_check_and_rollback_switches_version, test_backtest_run_summarizes_without_plan

### `test_adjuster_v3_proposal.py` (129줄) — adjuster_v3 제안·signals_json 저장·rev 규칙 (ADR-035 개정).

- functions: test_and_trigger_proposes_replace_with_signals, test_single_signal_does_not_trigger, test_rest_and_race_rows_excluded, test_ensure_proposal_v3_stores_signals_and_rev_rule, test_default_version_is_v2, test_get_day_adjustment_exposes_signals_and_evidence_items, test_trigger_items_empty_for_manual_or_none, test_trigger_label, test_weekly_job_rolls_back_v3, test_trigger_items_redact_illness_without_consent, test_trigger_items_keep_illness_with_consent

### `test_adjustment_reason_wording.py` (97줄) — 계획 조정 카드의 Today '오늘 이유' AI 문장 재사용(ADR-059 D20) — 캐시만, adjust 사유만, 실패는 None.

- functions: conn, test_rule_only_returns_none, test_same_ai_sentence_as_today, test_hold_reason_is_not_adjustment, test_errors_fall_back_to_none, test_route_attaches_only_for_live_proposal

### `test_adjustment_signals.py` (72줄) — 조정 신호 수집(adjustment_signals, _race) 단위 테스트.

- functions: test_phase_of_windows, test_collect_race_filters, test_collect_isolates_failures_and_reads_db, test_collect_missing_when_collector_raises, test_evaluate_no_trigger

### `test_adjustment_signals_context.py` (66줄) — 컨텍스트 신호 수집(illness·travel·altitude) — 신선도·재확인·창 경계.

- functions: c, test_illness_freshness_and_reconfirm, test_illness_return_context_boundary, test_travel_windows, test_travel_departure_window_expires, test_altitude_adapt_and_return, test_collect_wires_illness_trigger

### `test_adjustment_triggers_v3.py` (53줄) — adjuster_v3 트리거 판정(순수 함수) 단위 테스트.

- functions: S, test_standalone_triggers, test_and_needs_two_members, test_missing_signal_ignored, test_intensity, test_primary_order, test_classify_roles

### `test_ai_cli_runner.py` (104줄) — ai_worker.cli_runner — argv·stream-json 파싱·쿼터 감지·서브프로세스 마감/취소.

- functions: test_feed_success, test_feed_quota_via_rate_limit_event, test_feed_quota_via_error_result, test_feed_non_quota_error, test_parse_line_ignores_noise, test_build_argv_isolation_and_sessions, test_build_mcp_config_pins_uid, test_run_collects_result, test_run_deadline_kills, test_run_cancel, test_run_no_result

### `test_ai_context.py` (149줄) — tests/test_ai_context.py — Phase 5-D AI 컨텍스트 빌더 테스트.

- functions: conn, test_build_context_today_activity, test_build_context_no_activity, test_build_context_fitness, test_build_context_no_data_graceful, test_format_context_text_is_string, test_format_context_text_no_data_graceful, test_format_activity_context_is_string, test_format_activity_context_missing_activity, test_rule_based_response_does_not_raise, test_rule_based_response_no_data_graceful, test_legacy_reexport_paths_identical

### `test_ai_queue_api.py` (87줄) — claude_queue 클라이언트·상태/핑 API.

- functions: dbp, test_enabled_for, test_status_worker_down, test_run_job_timeout_when_nobody_claims, test_run_job_done, test_ping_api_disabled_and_origin, test_status_api_reports_worker_and_jobs

### `test_ai_queue_store.py` (161줄) — ai_worker.queue_store + db_schema_v48 — claim 경합·정체 회수·만료·일시정지·CHECK 제약.

- functions: db, test_v48_idempotent_and_checks, test_claim_order_priority_then_id, test_claim_sets_running_and_attempts, test_claim_race_no_double_claim, test_claim_skips_expired_and_cancelled, test_finish_only_from_running, test_recover_stale_requeue_then_fail, test_recover_on_startup_by_worker_id, test_heartbeat_keeps_alive, test_progress_and_cancel_flag, test_pause_and_worker_available, test_purge_bodies

### `test_ai_session_pool.py` (118줄) — session_pool — 상주 세션 다중 턴·재개·퇴역·취소·툴 상한 (가짜 CLI).

- functions: argv_for, mk, turn, row, test_multi_turn_same_process, test_retire_reasons, test_seed_prompt_limits, test_retire_starts_new_session, test_resume_failure_marks_broken_and_reseeds, test_tool_cap_interrupts, test_cancel_interrupts_and_keeps_process, test_deadline_kills_process, test_pool_lru_and_idle_reap

### `test_ai_settings.py` (116줄) — ai_settings_service + /data/settings/ai 라우트 — 키 값 비노출, PATCH 검증, 사용량, 연결 테스트.

- functions: conn, test_mask_and_validate, test_view_never_leaks_key_and_usage, test_apply_patch_updates_config_and_consent, test_connection_test, test_routes, test_claude_queue_choice_and_ping, test_validate_patch_fallback_order

### `test_ai_tool_format.py` (115줄) — 도구 응답 압축 헬퍼 — columnar, 반올림, 주별 롤업.

- class **TestNum**: test_integer_valued_float_becomes_int, test_rounds_to_digits, test_none_passthrough, test_integer_after_rounding_drops_decimal
- class **TestColumnar**: test_rows_follow_fields, test_all_null_column_is_dropped, test_empty_rows
- class **TestGranularity**: test_auto_short_is_daily, test_auto_long_is_weekly, test_explicit_day_within_limit, test_explicit_day_beyond_limit_falls_back_with_note, test_explicit_week, test_unknown_value_is_auto, test_span_days_inclusive
- class **TestWeekStart**: test_sunday_start, test_monday_start, test_accepts_timestamp
- class **TestWeeklyActivity**: test_totals_pace_and_long_run, test_pace_is_time_over_distance_not_mean_of_paces, test_hr_is_time_weighted, test_gap_weeks_are_filled_within_span, test_no_span_keeps_only_active_weeks
- class **TestWeeklyAggregates**: test_mean_skips_nulls_and_counts_days, test_last_takes_final_non_null_per_column

### `test_ai_tool_guide.py` (46줄) — 호출 가이드 — 도구 목록과 어긋나지 않는지, 세션 고정 비용이 상한을 넘지 않는지.

- functions: test_guide_within_length_budget, test_guide_mentions_every_tool, test_guide_and_skill_reference_only_real_tools, test_skill_mentions_every_tool, test_declaration_fixed_cost_budget, test_tool_system_text_mentions_every_tool

### `test_ai_tool_raw.py` (58줄) — 원본 payload 도구·tool_cli 테스트.

- functions: test_list_filters, test_get_truncates_and_path, test_local_only_policy, test_tool_cli, test_local_declarations_match_dispatch_and_stay_out_of_chat

### `test_ai_tools_compact.py` (276줄) — 토큰 최적화 도구 — 압축 응답(fields+rows), 주별 롤업, get_training_summary.

- class **TestActivitiesRange**: test_short_range_is_daily_columnar_with_id, test_long_range_rolls_up_weekly, test_weekly_fills_gap_weeks, test_explicit_day_overrides_auto_within_limit, test_day_beyond_limit_falls_back_with_note, test_columnar_is_much_smaller_than_keyed_rows
- class **TestWellness**: test_daily_values_are_rounded, test_long_range_weekly_mean_with_day_count
- class **TestFitness**: test_daily_and_weekly, test_weekly_takes_end_of_week_value
- class **TestMetricsTrend**: test_daily_columnar, test_long_period_weekly
- class **TestTrainingSummary**: test_totals_and_weekly_rows_include_gap_week, test_weekly_load_is_end_of_week_value, test_notable_has_race_and_structured_session_with_sets, test_notable_is_capped_with_omitted_count_and_races_first, test_empty_period_returns_zero_totals, test_monday_week_start
- class **TestWorkoutTypeFromTextValue**: test_get_activity_reports_workout_type, test_race_history_matches_classified_race_without_keyword_in_name
- class **TestWeather**: test_columnar_and_empty
- class **TestDeclarations**: test_all_tools_execute_without_error_on_empty_db, test_list_tools_expose_granularity, test_response_json_has_no_padding_whitespace

### `test_ai_tools_laps.py` (193줄) — 랩(세트) 조회 도구 — get_activity_laps, compare_workout_sets.

- class **TestToolDeclarations**: test_new_tools_declared, test_declarations_have_schema
- class **TestGetActivityLaps**: test_returns_compact_rows, test_pace_formatted, test_lap_types_counted, test_filter_active_only, test_all_null_column_dropped, test_no_laps_returns_message
- class **TestCompareWorkoutSets**: test_sessions_sorted_recent_first, test_set_aggregates, test_positive_drift_means_slowdown, test_excludes_non_active_laps, test_name_filter, test_date_range_filter, test_limit, test_auto_lap_run_is_not_a_workout
- class **TestActivityIdExposed**: test_get_activity_includes_id, test_get_activities_range_includes_id

### `test_ai_wording.py` (143줄) — 규칙 문구 AI 다듬기 공통 계층(ai_wording, ADR-059).

- functions: queue, test_numbers_ok, test_redact_health_text_sentence_level, test_validate, test_present_rule_then_ai_then_stale, test_warm_rejects_invalid_and_unchanged_is_not_ai, test_id_numbers_are_not_evidence, test_health_is_redacted_before_prompt, test_gate_requires_consent, test_gate_static_surface_skips_consent_but_not_budget, test_register_conflict_and_missing_template, test_get_cached_without_table_is_none, test_queue_failure_stores_nothing, test_consent_any_provider

### `test_ai_wording_regen.py` (172줄) — AI 다듬기 재생성 기준(ADR-059 D15~D17) — 반올림 해시, 스냅샷형 활동 문구, 교차 의존, 생성 범위.

- functions: conn, test_quantize_steps, test_small_change_same_hash_big_change_regenerates, test_default_basis_masks_only_covered_numbers, test_snapshot_ignores_later_ctl_tsb_and_new_activities, test_snapshot_regenerates_on_own_data, test_snapshot_tiny_own_change_is_ignored, test_relative_compare_only_direct_previous_target, test_edit_and_rematch_invalidate_month_and_week_story, test_milestone_create_delete_invalidates_month_story_and_activity, test_rematch_invalidates_that_day_metric_interp_only, test_sync_warm_covers_last_14_days_only, test_old_activity_generates_once_on_open

### `test_ai_wording_surfaces.py` (256줄) — ADR-059 1단계 표면 — Today 조정·보류 사유, '이 러닝의 의미', Story 문단 (캐시 적중·미스·해시 변경·익명화·폴백).

- functions: conn, test_present_or_warm_schedules_once_and_not_on_hit, test_present_or_warm_memory_db_never_schedules, test_today_adjust_rule_then_ai, test_today_reason_ai_cached_and_stale_on_fact_change, test_today_hold_reason_item, test_today_health_reason_redacted_for_ai, test_today_no_reason_no_wording, test_impact_lines_parity_with_old_frontend, test_impact_attach_rule_ai_and_hash, test_impact_attach_none, test_story_rule_then_ai_then_stale, test_story_no_records_and_future_have_no_item, test_story_current_periods, test_collectors_run_on_db, test_warm_after_sync_runs_all_surfaces, test_story_warm_end_to_end_and_invalid_falls_back

### `test_ai_worker_coach_session.py` (79줄) — ai_worker 코치 스레드 — 상주 세션 풀 연동, ai_sessions 갱신, 퇴역·복구 (가짜 CLI).

- functions: env, test_multi_turn_updates_session, test_forced_retire_new_session, test_restart_resumes_active_session

### `test_ai_worker_housekeeping.py` (24줄) — 워커 jsonl 정리.

- functions: test_purge_transcripts_removes_only_old_jsonl, test_purge_transcripts_missing_dir

### `test_ai_worker_main.py` (139줄) — ai_worker.main — tick/claim/settle, 쿼터 일시정지, 연속 오류 자가정지, preflight, 취소 (가짜 runner).

- functions: env, test_tick_runs_job_done, test_concurrency_limit, test_quota_pauses_and_fails_job, test_self_pause_after_consecutive_errors, test_cancel_marks_cancelled, test_bad_input_fails_without_retry, test_read_job_builds_mcp_config_with_uid, test_preflight_cli_missing, test_preflight_work_dir_must_be_empty, test_preflight_version_unsupported

### `test_algo_changelog.py` (45줄) — algo_changelog 계약 테스트 — Calculator 버전과 변경 이력의 일치를 강제.

- functions: test_every_non_default_version_has_entry, test_calculator_names_exist_and_latest_matches, test_dates_well_formed_and_ascending, test_prev_chain_consistent, test_reason_non_empty_and_short, test_silent_entries_flagged_value_unchanged

### `test_api.py` (81줄) — api.py httpx 래퍼 테스트.

- class **TestGet**: test_success, test_retry_then_success, test_double_failure_raises
- class **TestPost**: test_post_json

### `test_api_activity_feedback.py` (56줄) — 활동 피드백 API 테스트.

- functions: client, test_get_empty_null, test_unknown_activity_404, test_put_get_delete, test_put_invalid_400_code

### `test_api_coach.py` (272줄) — tests/test_api_coach.py — /api/v1/coach 테스트(스레드·메시지·SSE·취소·재생성·엔진·동의).

- functions: mini_app, test_list_threads_empty, test_create_thread, test_create_thread_missing_message, test_get_thread_detail, test_get_thread_detail_not_found, test_add_message, test_add_message_thread_not_found, test_add_message_missing_content, test_engine_rule_by_choice_without_consent, test_consent_roundtrip_builds_chain, test_consent_rejects_bad_provider, test_suggestions_are_handler_backed, test_create_thread_by_chip_id, test_unknown_chip_or_empty_body_rejected, test_stream_returns_sse_events_and_headers, test_stream_resumes_with_last_event_id, test_get_message_poll, test_client_msg_id_makes_resend_idempotent, test_cancel_route, test_regenerate_ai_and_rule_modes, test_activity_context_endpoint, test_create_thread_with_activity_context, test_get_thread_returns_context

### `test_api_context_episodes.py` (99줄) — /api/context-episodes* — 목록·생성·확정·종료·삭제·동의 + 봉투 오류.

- functions: client, test_create_list_close_illness, test_validation_errors_are_envelopes, test_dismiss_only_candidates_and_confirm, test_delete_with_chat_threads_and_404, test_consent_roundtrip, test_today_context_block_and_forged_origin, test_create_injury_no_consent_prompt_and_milestones

### `test_api_data_sync.py` (115줄) — POST /api/v1/data/sync — 상태코드 매핑·입력 검증, api_error details.

- functions: client, test_202_partial_start, test_422_no_sources, test_409_all_running, test_429_cooldown_has_retry_after, test_400_invalid, test_non_json_body_is_empty, test_503_missing_db, test_api_error_details_optional, test_cancel_404, test_cancel_running_requests_stop, test_cancel_finished_is_idempotent

### `test_api_garmin_connect.py` (166줄) — `/api/v1/data/sources/garmin/*`(T5·T8) — 상태코드·레이트리밋·쿨다운·no-store·비밀 미노출·로컬 키트.

- functions: client, test_connect_success_no_store_and_no_secrets, test_connect_validation_400, test_connect_auth_failed_401_with_code, test_upstream_429_cooldown_retry_after_and_no_calls, test_local_rate_limit_uid_5_per_15m, test_local_rate_limit_ip_10, test_mfa_flow_and_cross_user, test_mfa_bad_code_400_and_rate_limit, test_mfa_cancel_idempotent, test_mfa_unavailable_503, test_token_paste, test_generic_disconnect_and_test_still_work, test_local_kit_env_blanks_cf_secret, test_local_kit_script

### `test_api_input_contracts.py` (287줄) — tests/test_api_input_contracts.py — SRV 1차 적용 4개 라우트 입력 계약 (T-15·P-04·P-05·C-02, ADR-048).

- functions: ctx, test_checkin_rejects_bad_fatigue, test_checkin_rejects_bad_pain_and_long_note, test_checkin_boundaries_accepted, test_checkin_non_json_is_415_and_broken_json_400, test_save_checkin_service_keeps_minimal_invariant, test_templates_rejects, test_templates_rejects_race_date_past_5_years, test_templates_today_race_date_and_optional_fields_ok, test_plan_create_rejects, test_plan_create_missing_required_fields, test_plan_create_non_json_415, test_plan_create_string_numbers_accepted, test_plan_create_weeks_adjusted_returns_meta_warning, test_plan_create_race_date_today_ok, test_plan_service_keeps_minimal_invariant, test_coach_create_thread_rejects_non_string_message, test_coach_rejects_long_message_and_bad_ids, test_coach_message_boundaries_and_whitespace, test_coach_context_and_client_msg_id_pass_through, test_coach_non_json_415, test_unvalidated_route_exception_is_json_500

### `test_api_insights.py` (61줄) — GET/POST /api/v1/insights* + 체크인 훅 (V2-REPAIR D2).

- functions: ctx, test_list_open, test_invalid_state, test_seen_then_dismiss, test_checkin_hook_creates_pain_event

### `test_api_library.py` (448줄) — tests/test_api_library.py — GET /api/v1/library/activities(+:id, +:id/streams, /metrics/:slug) 테스트.

- functions: mini_app, test_list_activities_default, test_list_activities_sport_filter, test_list_activities_search_filter, test_list_activities_dist_min_filter, test_list_activities_dist_min_invalid, test_get_activity_detail, test_get_activity_detail_not_found, test_get_activity_streams, test_get_activity_streams_unknown_id_404, test_non_integer_activity_id_json_400, test_unknown_activity_subpath_json_404_and_static_routes_intact, test_get_activity_streams_returns_meta, test_get_activity_detail_etag_304_on_revalidate, test_get_activity_streams_etag_304_on_revalidate, metric_app, test_get_metric_breakdown_200, test_get_metric_breakdown_404, test_get_metric_breakdown_missing_scope_id, test_get_metric_breakdown_default_scope_type, test_get_activity_providers_200, test_get_activity_providers_404, test_get_metrics_browser_200, test_get_metrics_browser_no_date, test_get_metric_trend_200, test_get_metric_trend_404, test_get_wellness_200, test_get_wellness_no_date, test_get_wellness_bad_date_400, test_get_wellness_future_date_clamped_to_today, test_get_wellness_trend_bad_end_400, test_get_wellness_trend_200, test_get_wellness_trend_invalid_days, test_get_providers_matrix_200, test_get_providers_matrix_invalid_days, test_get_providers_pairs_route, test_get_providers_coverage_200, test_get_activity_detail_streams_opt_in

### `test_api_library_balance.py` (72줄) — GET /api/v1/library/metrics/training-balance — 스키마 키·파라미터 검증·503·<slug> 라우트 비충돌 (§8 T3).

- functions: client, test_schema_keys_fixed, test_default_date_uses_reference_today, test_invalid_params_400, test_compare_zero_skips, test_no_db_503, test_static_route_wins_over_slug

### `test_api_plan.py` (348줄) — tests/test_api_plan.py — GET /api/v1/coach/plan/* 라우트 테스트.

- functions: mini_app, app_with_goal, test_get_active_plan_404_no_goal, test_get_active_plan_200, test_get_plan_by_id_200, test_get_plan_by_id_404, test_get_adjustment_200_no_plan, test_get_adjustment_200_with_plan, test_get_templates_400_no_distance, test_get_templates_200, test_post_plan_400_missing_fields, test_post_plan_201_creates_goal, test_post_plan_with_race_id_links_race, test_post_plan_race_id_not_linkable, app_with_session, test_get_session_detail_200, test_get_session_detail_404_missing_date, test_get_session_detail_404_invalid_goal, test_post_session_note_200, test_post_session_note_empty_deletes, test_post_session_note_400_missing_note, test_get_plan_adaptation_empty, test_get_plan_adaptation_with_acwr

### `test_api_plan_adjustments.py` (168줄) — POST/GET /api/v1/coach/plan/adjustments* — 수락·되돌리기·충돌·이력.

- functions: client, test_accept_then_revert, test_rev_mismatch_is_409, test_not_found_and_bad_request, test_list, test_workout_action, test_workout_action_errors, test_workout_action_easy_and_reps, test_preview_and_load_delta_field, test_pain_levels_force_rest_and_validate, test_preview_accepts_pain_sites_csv, test_advisories_replan_with_link_and_no_record, test_advisories_suppressed_by_recent_pain_and_errors, test_advisory_replan_hidden_when_race_near

### `test_api_plan_draft.py` (64줄) — /api/v1/coach/plan/draft* — 상태·시작·적용 (V2-AI-CLAUDE-QUEUE E5-c).

- functions: client, test_state_none_and_availability, test_start_unavailable_409, test_start_202, test_apply_requires_anchor_and_no_draft

### `test_api_plan_r2.py` (71줄) — R2 API — 활성 플랜 교체 409 확인 흐름, 복원 라우트, 비활성 플랜 재계획 undo 차단.

- functions: api, test_409_then_confirm_replaces_and_restore_swaps, test_undo_blocked_for_non_active_goal, test_weeks_route

### `test_api_plan_replan.py` (117줄) — /api/v1/coach/plan/replan* — 200/400/404/409/503 (ADR-035 부록 R).

- functions: client, test_preview_apply_undo, test_last_endpoint, test_bad_request_and_conflict, test_no_goal_404_and_no_db_503, test_garmin_cleanup_api, test_methods_recommend_rule_fallback_and_warm_once

### `test_api_plan_reported.py` (53줄) — POST /api/v1/coach/plan 선택 입력(최근 주간·최장 km)과 준비도 경고(warnings) — DESIGN-U16-LONGRUN §5.2.

- functions: mini_app, test_post_plan_reported_load_saved_and_warnings, test_post_plan_400_bad_reported_load

### `test_api_prediction.py` (55줄) — P7-PRED-53·71: 예측 비교·대회 확인 API.

- functions: client, test_compare, test_profile, test_confirm_flow

### `test_api_today.py` (200줄) — tests/test_api_today.py — GET/POST /api/v1/today Flask 라우트 테스트.

- functions: mini_app, test_get_today_no_data, test_get_today_reflects_saved_checkin, test_post_checkin_saves_and_returns, test_post_checkin_no_body, test_get_today_checkin_none, test_get_today_checkin_after_post, test_get_today_narrative_no_data, test_get_today_narrative_highlights_field, test_get_today_narrative_year_month_params, test_get_today_narrative_invalid_year_month, test_get_today_narrative_future_month_rejected, test_checkin_partial_update_keeps_other_fields, test_get_race_hub_no_goal, test_get_library_archive_empty, test_get_today_includes_data_health, test_get_today_status_date_is_local, test_today_response_has_v2_fields, test_today_includes_unlock

### `test_api_validation.py` (212줄) — tests/test_api_validation.py — src/api/validation.py Field·parse_body·parse_args (SRV 2.2, ADR-048).

- functions: test_int_accepts_lossless, test_int_rejects, test_float_exclusive_lower_bound, test_float_inclusive_lower_bound, test_float_rejects, test_enum_field, test_str_field_limits_and_strip, test_date_field_strict_format_and_bounds, test_date_field_callable_bounds_evaluated_each_time, test_int_list_dedupes_keeps_order, test_int_list_rejects, test_dict_field_nested, app, test_parse_body_ok_and_defaults, test_parse_body_null_and_empty_string_mean_absent, test_parse_body_details_shape, test_parse_body_missing_required, test_parse_body_non_json_is_415, test_parse_body_no_content_type_is_415, test_parse_body_require_json_false_allows_empty, test_parse_body_broken_json_is_400, test_parse_body_non_object_json_is_400, test_parse_args, test_bool_accepts, test_bool_rejects

### `test_archive_service.py` (89줄) — tests/test_archive_service.py — 러닝 아카이브 집계.

- functions: test_months_back_crosses_year, test_empty_db, test_totals_monthly_heatmap_longest, test_personal_bests_pick_min_and_skip_missing, test_personal_bests_merge_race_results_with_source_labels

### `test_aud_manual_services.py` (123줄) — AUD 수동 개발분 — 히어로 상태(2fc0cf·3c3a14), CTL 기준일(98113e), 플랜 기준값(dd4c72), 입력 출처(7497cf),

- functions: conn, test_before_plan_start_is_pre_plan_with_first_session, test_user_skip_is_skipped_with_original_session, test_manual_completion_without_activity_is_completed, test_latest_fitness_picks_newest_per_metric, test_plan_baseline_delta_and_missing, test_plan_baseline_uses_started_replan_anchor, test_input_sources_unknown_for_wellness_core_without_record, test_input_sources_empty_for_external_gauge_value, test_balance_aux_carries_tanda_basis

### `test_audit_agents.py` (25줄)

- functions: test_group_issues_and_prompt, test_parse_findings_graceful, test_backlog_lines_dedup_and_models

### `test_audit_budget_release.py` (74줄) — Opus 게이트(budget)·ask 폴백·버전업 감사(release)·비전 프롬프트.

- functions: test_budget_utilization_caps, test_ask_falls_back_to_sonnet_when_opus_blocked, test_prompts_carry_vision_and_release_models_are_opus, test_release_due_and_run, test_release_failed_audit_not_marked, test_ask_records_rate_limit_and_pacing_blocks, test_pacing_hold_until_file

### `test_audit_bundle_c.py` (115줄) — V2-AUDIT-INDIV 묶음 C(지표·웰니스·이야기·소스 비교) 서버 측 수정 테스트.

- functions: test_display_meta_formats_m10_m21, test_josa_m31, test_merge_reasons_groups_same_input_m31, test_explain_avg7d_uses_seven_days_m11, test_compare_basis_partial_month_m14, test_story_future_month_has_no_next_and_no_compare_m16, test_risk_peak_carries_grade_m15, test_headline_adds_cirs_caveat_m17, test_signed_pct_and_lagging_m19, test_second_batch_descriptions_m07, test_trend_reports_source_m08

### `test_audit_consume.py` (135줄) — C1 — 결정 소비(chosen→queued, redo→재제안·상한).

- functions: test_chosen_promotes_to_queued, test_chosen_when_not_needs_decision_only_closes, test_redo_requests_new_proposal_then_hits_limit, test_promote_saves_undo_and_reopen_queued, test_reopen_closed_already_done, test_reopen_refused_when_progressed_or_no_undo, test_prune_caps_applied_only, test_install_dep_success_requeues, test_install_dep_failure_marks_failed, test_apply_leaves_deploy_failed_for_deploy_hold

### `test_audit_cycle.py` (42줄) — audit.procs 레지스트리와 audit.cycle 스킵 판정.

- functions: test_reap_kills_only_registered_matching, test_cycle_skips_below_min_interval, test_cycle_logs_skip_when_pacing_blocks

### `test_audit_decision_guard.py` (84줄) — decision_guard — DECISIONS.md 결정 상태 vs BACKLOG.md stage 불일치 검출.

- functions: test_latest_statuses_picks_last_occurrence, test_pending_status_but_stage_not_needs_decision_is_flagged, test_pending_status_with_needs_decision_stage_is_clean, test_no_code_done_without_pending_wording_is_flagged, test_resolved_decision_with_done_stage_is_clean, test_missing_decisions_file_is_clean, test_free_text_pending_without_status_line_is_flagged, test_repeated_retry_memos_still_pending_is_flagged, test_later_resolution_section_clears_pending

### `test_audit_decisions.py` (72줄) — A2 — 구조화 결정함(pending_decisions.json) build/append/choose.

- functions: test_build_fields, test_append_dedup_and_load, test_choose, test_build_fallback_fills_summary_and_default_options, test_tests_do_not_touch_live_decisions_store, test_cards_stored_in_queue_state_decisions_key, test_corrupt_state_file_fails_closed, test_save_note_keeps_items_section

### `test_audit_dedupe.py` (41줄) — 등록 전 중복 필터(dedupe) — kind·위치 근접 판정과 propose 연동.

- functions: test_same_kind_open_is_duplicate, test_applied_kind_only_not_duplicate_but_near_cell_is, test_runtime_cell_match_and_queue_item, test_propose_skips_duplicate

### `test_audit_deploy.py` (80줄) — audit/deploy.py — 운영 반영 가드·병합·빌드 분기 (git/npm 은 주입한 sh 로 대체).

- functions: run, test_guards_leave_everything_untouched, test_diverged_and_merge_failure_report_failed, test_ff_fails_but_real_merge_succeeds_is_not_a_failure, test_merge_builds_frontend_only_when_changed, test_full_pytest_gates_merge_with_lf_retry, test_flaky_failure_passes_on_lf_rerun

### `test_audit_develop_step.py` (124줄) — develop_step — 배치 실행의 변경 집합 승격(앵커 1개가 아니라 stage 가 바뀐 항목 전부).

- functions: test_snapshot_and_changed_only_see_auto_items, test_promote_review_marks_every_changed_item_done, test_promote_review_leaves_untouched_items_alone, test_failed_lists_only_items_failed_in_this_call, test_loop_batch_two_reviews_both_done_in_one_step, test_loop_batch_item_level_failure_does_not_halt, test_loop_batch_systemic_failure_still_halts, test_single_item_path_unchanged_for_review

### `test_audit_docs_ctx.py` (42줄)

- functions: test_vision_text_strips_header, test_context_by_role, test_context_skips_missing_and_unsafe, test_vision_constant_loaded, test_augment_appends_docs_or_passthrough

### `test_audit_e_plan_coach.py` (175줄) — V2-AUDIT-INDIV 묶음 E — 훈련 계획·코치 서버 쪽(P-10·P-12·P-16, C-05·C-11·C-14·C-16).

- functions: test_acwr_range_comes_from_metric_definition, test_ctl_scale_uses_one_year_peak, test_finish_goal_templates_skip_achievability, test_finish_goal_summary_mentions_short_period, test_target_pace_error, app, test_templates_and_create_reject_impossible_target, test_save_empty_session_note_deletes, test_derive_title_strips_markdown_and_spaces, test_coach_service_reexports_title, test_list_threads_tie_breaks_by_id, test_list_threads_page_has_more, test_threads_route_paging_and_validation, test_unexpected_exception_is_not_network, test_run_chain_marks_unexpected

### `test_audit_failed_handling.py` (151줄) — failed 처리 — 분류·asked 카드·선택 반영(consume)·프롬프트 주입·콘솔 요약.

- functions: test_classify_verify, test_added_text_sees_committed_change_with_pre_head, test_parse_and_asked_card, test_scope_choice_appends_scope_and_answered, test_done_and_dropped, test_failed_env_retry_resets_verify, test_redefine_text_becomes_scope, test_sync_has_only_drop_option, test_console_blocked_split, test_migrate_failed, test_migrate_verify_requeues_with_target, test_migrate_verify_in_scope_makes_card

### `test_audit_g_held.py` (187줄) — V2-AUDIT-INDIV 묶음 G — 보류 항목 추천안 반영(P-14 롱런 요일, D-21 확장, A-36 스트림 다운샘플, D-32 표기).

- functions: test_resolve_and_store_long_run_weekday, test_plan_puts_long_run_on_preferred_weekday, test_plan_without_preference_keeps_weekend_default, test_long_run_weekday_must_be_run_day, client, test_non_object_json_body_is_400, test_create_plan_rejects_long_run_outside_run_days, test_parse_max_points, test_downsample_keeps_ends_and_order_per_source, test_streams_route_max_points, test_intervals_display_name_is_intervals_icu, test_consent_defaults_are_opt_in, test_consent_route_defaults_opt_in, test_engine_lists_fallback_providers_before_consent, test_rule_engine_labels_share_one_format

### `test_audit_inventory.py` (55줄) — scripts/audit/inventory.py — 화면 추출·셀 생성·원장·diff.

- functions: test_frontend_screens_handles_dynamic_and_groups, test_real_routes_nonempty, test_cells_and_coverage, test_record_rejects_bad_status, test_diff_detects_added_removed, test_committed_inventory_matches_live

### `test_audit_known_discover.py` (74줄) — audit.known(알려진 이슈 원장·재검증) 와 audit.discover(도구 사용 발견 감사·라운드 상한) 단위 테스트.

- functions: test_key_stable_and_distinct, test_filter_new_skips_open_only, test_record_marks_reopened, test_reverify_resolves_and_keeps, test_current_round_reads_state, test_tunable_override, test_discover_respects_cap_and_round_reset, test_discover_drops_already_known

### `test_audit_loop.py` (330줄) — P6 — 중첩 반복 오케스트레이터(상태 복원·승인 게이트·스윕 안쪽 루프·정지 조건).

- functions: test_state_roundtrip_and_default, test_propose_blocked_and_idempotent, test_needs_decision_items_do_not_stop_loop, test_legacy_await_state_resumes_like_develop, test_develop_review_goes_straight_to_done, test_round_ends_and_unit_cap, test_audit_failures_halt_and_pacing_block, test_audit_phase_runs_release_audit_when_version_due, test_audit_phase_falls_back_to_normal_when_release_blocked, test_round_end_deploys_when_units_done_and_reports_failure, test_run_until_stop_chains_steps_and_stops_on_skip, test_stop_flag_ends_after_round_without_new_audit, test_stop_flag_honored_when_no_new_candidates, test_only_needs_decision_left_does_not_stop, test_run_until_stop_converts_exception_and_pacinghold, test_propose_keeps_design_summary, test_no_candidate_design_goes_through_end_round, test_propose_limit_and_checkpoint, test_step_records_cursor_and_reset_clears, test_run_until_stop_saves_state_immediately_on_resume, test_item_level_failure_does_not_halt_loop, test_systemic_failure_still_halts, test_pause_flag_stops_step_cleanly_and_human_resume, test_develop_gate_block_waits_instead_of_spinning, test_develop_env_block_stops_as_blocked_with_cause, test_halt_is_written_to_progress_log

### `test_audit_orchestrator.py` (119줄)

- functions: test_record_round_resets_on_new_defects, test_gate_requires_clean_rounds_and_empty_queue, test_gate_round_cap, test_after_round_sets_plan_phase, test_plan_step_without_planner_awaits_user, test_end_round_routes_to_plan_when_gate_passes, test_critical_parsed_and_preferred, test_critical_blocks_gate_and_plan, test_propose_carries_critical, test_plan_step_waits_while_vision_decision_pending, test_gate_ignores_needs_decision_and_decided_failed

### `test_audit_p5.py` (92줄) — P5 — 필수 브라우저 스윕 가드, 독립 검토 게이트, 사이클 요약.

- class **_Proc**: wait
- functions: test_browser_sweep_fails_on_zero_cells, test_browser_sweep_ok_and_no_node, test_cycle_skips_agents_when_sweep_fails, test_cycle_runs_agents_with_review_after_sweep, test_parse_verdict_and_confirmed, test_review_uses_different_model_and_skips_non_real, test_browser_sweep_retries_once_then_succeeds, test_browser_sweep_failure_reports_stderr_tail

### `test_audit_pacing.py` (7줄)

- functions: test_latest_observation_fills_utilization_from_unified_windows

### `test_audit_planner.py` (83줄)

- functions: test_next_version, test_evidence_requires_real_quote_and_inside_root, test_valid_initiative_guards, test_parse_drops_invalid, test_plan_writes_doc_state_and_decision, test_plan_all_dropped_stops, test_phases_assign_orphans_and_drop_unknown, test_render_plan_and_record_include_goal_phases

### `test_audit_progress.py` (10줄)

- functions: test_mark_appends_line_and_returns_it

### `test_audit_release_plan.py` (79줄)

- functions: test_load_default_and_roundtrip, test_link_idempotent, test_sync_maint_links_only_unlinked_aud, test_rollup_counts, test_rollup_phases_active_and_goal, test_rollup_counts_unlinked_auto_items, test_sync_groups_by_prefix

### `test_audit_roles.py` (73줄)

- functions: test_set_flag_validates, test_gate_none_without_flags, test_gate_paused_stops_with_role_pause, test_gate_skip_persists_until_released, test_gate_rerun_consumes_flag, test_resume_keeps_phase_on_role_pause, test_resume_keeps_phase_on_pacing_stop, test_resume_after_failed_still_restarts_audit, test_blocked_for_helper_role

### `test_audit_round_sweep.py` (64줄) — 브라우저 스윕은 라운드 종료 시 1회 — 단위 test 단계는 스윕 없이 done, 스윕 실패 시 반영 보류.

- functions: test_unit_test_phase_runs_no_sweep, test_end_round_sweep_failure_runs_fix_round_then_gives_up, test_sweep_fix_item_names_failed_combos, test_sweep_error_text_formats_dicts

### `test_audit_steward.py` (73줄)

- functions: test_parse, test_step_creates_proposal_and_decision_once, test_step_no_change_writes_nothing, test_apply_choice_A_replaces_vision_with_backup, test_apply_choice_B_rejects, test_apply_choice_A_supersedes_planned_version_only

### `test_audit_stopreason.py` (79줄) — stopreason: 정지 사유 enum 과 자동 재개 정책.

- functions: test_stop_rejects_unknown_reason, test_is_stopped_follows_reason, test_resume_auto_reasons, test_resume_refused_for_failed_and_flag, test_resume_without_reason_is_noop_true, test_legacy_blocked_normalized, test_resume_at_recorded_once_and_restored_by_human, test_resume_timer_refuses_stop_flag_but_keeps_state, test_pause_flag_is_human_resume_only, test_resume_clears_stop_cause_and_describe, test_blocked_is_human_resume_only

### `test_audit_sweep.py` (36줄) — 감사 스윕 러너의 순수 로직(경로 치환·원장 기록) 테스트.

- functions: test_resolve_path_uses_db_sample_and_defaults, test_apply_results_records_ledger, test_stop_kills_stubborn_process

### `test_audit_sweep_progress.py` (33줄) — sweep 진행 로그 + cycle._sweep_once 스트리밍 파싱.

- functions: test_sweep_main_prints_progress, test_sweep_main_reports_failure, test_sweep_once_streams_and_parses

### `test_audit_triage.py` (154줄) — P6 — 판단 등급 분류(위험 가드·교차 검토·결정 보고서)와 loop 설계 단계 연동.

- functions: test_parse_design_and_check_conservative, test_risk_keyword_forces_user_without_calling_models, test_auto_requires_cross_review_with_other_model, test_disagree_or_bad_scope_or_missing_verify_is_user, test_report_has_options_and_reason, test_design_phase_splits_auto_and_user, test_is_large, test_large_design_escalates_to_opus_with_sonnet_reviewer, test_large_design_stays_sonnet_when_opus_not_allowed, test_open_unit_covering_kind_suppresses_duplicate_finding, test_design_prompt_asks_for_root_cause_and_recommendation, test_normalize_verify_runs_frontend_tests_from_frontend_dir, test_unsure_reasked_once_then_agree, test_disagree_not_reasked, test_design_parse_failure_retried_once, test_docs_scope_allowed, test_ops_code_scope_needs_user, test_design_prompt_requires_korean

### `test_audit_versioning.py` (108줄)

- functions: test_set_doc_status, test_approve_switches_current, test_apply_choice_a_b_redo, test_parse_guards, test_design_step_writes_doc_and_items, test_design_step_fails_without_valid_items, test_loop_idesign_branch_goes_develop, test_server_choose_initiative_applies

### `test_audit_wake.py` (35줄) — pacing 재개 시각 일회성 타이머 예약 테스트.

- functions: test_schedule_builds_transient_timer, test_schedule_skips_without_resume_at, test_schedule_past_time_uses_margin, test_sync_cancels_when_allowed_and_reschedules_when_blocked

### `test_audit_watch.py` (33줄) — audit/watch.py — 문제 판정과 중복 알림 억제.

- functions: test_problems_detects_each_failure, test_check_alerts_on_change_only_and_reports_recovery, test_check_problem_alert_includes_console_link

### `test_auth_cf.py` (241줄) — auth_cf.py 테스트 — Cloudflare Zero Trust 헤더 기반 사용자 식별.

- functions: dev_app, prod_app, test_dev_cf_header_sets_session, test_dev_no_header_fallback_to_dev_user, test_dev_session_reused_without_reparse, test_dev_email_with_special_chars, test_prod_cf_header_sets_session, test_prod_no_header_returns_401, test_prod_empty_header_returns_401, test_invalid_cf_email_403_no_session_masked_log, test_invalid_cf_email_in_prod_is_403_not_401, test_invalid_cf_email_on_envelope_path_is_json_403, test_session_with_invalid_stored_uid_is_403_and_key_cleared, test_session_with_valid_uid_still_passes, test_invalid_dev_user_id_is_403_no_default_fallback, test_invalid_svc_user_is_403, test_valid_svc_user_still_passes, test_get_db_path_value_error_does_not_become_html_500, test_app_level_handler_registered_in_create_app

### `test_auth_registry.py` (198줄) — AUTH-2026-11 stage 1 — registry 모드 신원 해석·공개 경로·F1~F4 방어.

- functions: app, test_auth_mode_default_legacy, test_safe_next_blocks_open_redirect, test_is_public, test_anonymous_private_path_401, test_header_email_without_jwt_is_ignored, test_invalid_jwt_401, test_public_path_anonymous_has_no_user, test_new_signup_is_pending_without_user_id, test_active_account_reaches_data, test_session_alone_not_enough_on_private_path, test_disabled_account_403, test_identity_switch_clears_previous_session, test_backfilled_account_links_new_identity, test_invalid_uid_email_403, test_pending_cannot_use_private_path_but_start_ok, test_logout_clears_session, test_no_user_context_not_default, test_backfill_filters_and_collisions, test_cf_jwt_unconfigured_fails_closed, test_real_session_endpoint_reports_mode

### `test_auth_required.py` (58줄) — E-03 — 401 응답: 화면 요청은 로그인 안내 HTML, /api/ 는 JSON 봉투.

- functions: test_login_target_registry_uses_safe_next, test_login_target_legacy_reopens_same_path, test_auth_required_response_escapes_message, prod_app, test_prod_page_without_header_shows_login_html, test_prod_api_without_header_is_json_envelope

### `test_auth_signup.py` (123줄) — AUTH-2026-11 stage 2 — 초대코드·일일 상한·프로비저닝·가입 엔드포인트.

- functions: client, test_invite_hash_only_and_consume_limits, test_invite_expired, test_provision_idempotent, test_signup_flow_activates_and_provisions, test_daily_cap_429, test_provision_failure_rolls_back, test_rate_limit, test_allowlist_and_open_modes, test_pending_touches_no_user_db, test_cli_issue_and_list

### `test_auto_sync_reload.py` (54줄) — auto_sync — 실행마다 config 재로딩(G1), restart 후 스레드 유지(G7).

- functions: test_trigger_uses_reloaded_config, test_trigger_falls_back_on_reload_failure, test_trigger_skips_when_all_disabled, test_restart_keeps_thread_running

### `test_autopilot_card_review.py` (85줄)

- functions: test_parse_rejects_bad_output, test_review_success_fallback_and_pacing, test_review_card_caches_and_split_plan_reaches_scope, test_review_card_retries_when_stuck_on_rule_fallback, test_legacy_split_card_without_path

### `test_autopilot_dep_install.py` (38줄) — 누락 의존성 설치 — 허용 입력·명령 구성·결과 메시지, 결정 카드.

- functions: test_command_npm_and_pip, test_command_rejects_bad_input, test_install_results, test_build_dep_card

### `test_autopilot_gate.py` (43줄) — tests/test_autopilot_gate.py — gate.check()의 ignore_budget 옵션 테스트.

- functions: test_ignore_budget_false_blocks_when_over_daily_cap, test_ignore_budget_true_skips_budget_check, test_idle_check_sees_both_app_and_console_sessions

### `test_autopilot_git_util.py` (32줄) — scripts/autopilot/git_util.find_commit — 항목 ID 커밋 판정(접두 충돌 방지 포함).

- functions: test_find_commit_matches_exact_id_only, test_find_commit_respects_rev_range

### `test_autopilot_isolation.py` (51줄) — 무인 claude -p 격리(scripts/autopilot/isolation.py) — 개인 설정·외부 연결·자동 메모리를 싣지 않는다.

- functions: test_unit_command_is_isolated, test_audit_command_is_isolated, test_env_disables_memory_and_connectors, test_stream_run_passes_isolated_env, test_tests_never_touch_live_state

### `test_autopilot_migrate_state.py` (65줄) — S3 이행 스크립트 — dry-run 은 파일을 쓰지 않고, apply 는 옮기며, 두 번 돌려도 같은 결과(멱등)인지 검증.

- functions: test_dry_run_plans_without_writing, test_apply_moves_items_and_cards_then_is_idempotent, test_missing_pending_file_is_fine, test_broken_pending_file_fails_closed, test_main_defaults_to_dry_run

### `test_autopilot_pacing.py` (115줄) — pacing.py — 세션·주간 rate_limit 기반 페이싱 판정.

- functions: test_week_start_is_previous_thursday_22, test_session_ceiling_blocks_until_reset, test_expired_observation_ignored, test_weekly_pace_target_grows_with_time, test_weekly_over_target_blocks_and_under_allows, test_no_session_observation_is_allowed, test_session_pacing_toggle_via_tunables_json, test_weekly_block_resumes_at_nearer_five_hour_reset, test_weekly_target_is_ceiling_in_final_day, test_weekly_block_resumes_when_target_reaches_utilization, test_weekly_block_at_ceiling_resumes_at_reset, test_weekly_pacing_toggle_off_skips_weekly_gate, test_nested_unified_window_used_when_weekly_expired

### `test_autopilot_prompts.py` (58줄) — scripts/autopilot/prompts.py — 배치 프롬프트·배치 예산 스케일링.

- functions: test_single_item_batch_equals_build_prompt, test_batch_prompt_lists_items_in_order_with_ids, test_batch_prompt_contains_required_instructions, test_batch_prompt_embeds_per_item_scope_and_verify, test_batch_rejects_docs_items, test_build_cmd_default_budget_unchanged, test_build_cmd_budget_scales_with_batch_size

### `test_autopilot_queue.py` (256줄) — scripts/autopilot/queue.py 테스트 — kind="code" 확장(scope/verify) 라운드트립 중심.

- class **TestParseKindDefault**: test_missing_kind_defaults_to_docs
- class **TestParseCodeKind**: test_reads_kind_scope_verify
- class **TestUpdateItemPreservesCodeFields**: test_stage_update_keeps_scope_and_verify, test_docs_item_meta_shape_unchanged
- class **TestFindMalformedMeta**: test_wrapped_meta_flagged, test_wellformed_meta_not_flagged, test_wrapped_meta_item_silently_becomes_manual
- class **TestMissingMeta**: test_find_and_add_meta, test_add_meta_rejects_existing
- class **TestNextRunnableIgnoresKind**: test_code_and_docs_both_runnable
- class **TestMoveItem**: test_up_swaps_with_previous_queued_skipping_done, test_top_moves_before_first_queued_and_keeps_meta, test_first_and_non_queued_rejected
- class **TestNextBatch**: test_empty_when_nothing_runnable, test_disjoint_scopes_run_alone, test_overlapping_scopes_are_grouped, test_transitive_overlap_through_union, test_cap_stops_growth, test_empty_scope_never_joins_as_follower, test_empty_scope_anchor_runs_alone, test_different_kind_not_grouped, test_critical_is_always_alone, test_critical_not_pulled_into_batch, test_max_size_one_matches_next_runnable, test_deps_not_done_are_excluded, test_real_aud_chain_capped

### `test_autopilot_queue_reset.py` (36줄) — queue_reset — 실패·결정 대기 항목을 queued 로 되돌리고 실행 이력만 비우는지 검증.

- functions: test_reset_clears_history_and_keeps_definition, test_reset_unknown_item_reports_error, test_main_returns_nonzero_for_unknown_item

### `test_autopilot_queue_state.py` (102줄) — queue_state 상태 저장소 + queue.py external 오버레이 테스트.

- class **TestLoad**: test_missing_file_raises_not_empty, test_corrupt_file_raises, test_wrong_version_raises
- class **TestUpdate**: test_creates_file_and_merges_fields, test_keeps_backup_of_previous_file, test_refuses_to_overwrite_corrupt_file
- class **TestDeclaresExternal**: test_detects_declaration, test_absent_declaration_is_false
- class **TestNonExternalUnchanged**: test_update_writes_stage_into_meta
- class **TestExternalOverlay**: test_stage_goes_to_state_file_not_meta, test_seed_from_meta_when_no_state_record, test_missing_state_file_fails_closed

### `test_autopilot_reconcile.py` (34줄) — review 항목 중 BASE_BRANCH 에 병합된 것만 done 으로 승격되는지.

- functions: test_promote_merged, test_prune_pending

### `test_autopilot_run_batch.py` (238줄) — scripts/autopilot/run_batch.py — 배치 1회 실행의 항목별 판정(임시 git repo, claude 호출은 가짜).

- functions: repo, test_committed_item_goes_review_and_unreached_stays_queued, test_decision_section_makes_needs_decision, test_unreached_item_after_blocking_sibling_gets_batch_blocked_note, test_nothing_reached_on_failed_run_counts_attempt_and_fails_on_second, test_nothing_reached_first_failure_only_requeues, test_success_without_any_progress_is_not_retried_forever, test_leftover_commit_skipped_when_some_item_unreached, test_two_reviews_skip_leftover_autocommit, test_run_once_batch_end_to_end_mixed_outcomes, test_run_once_single_item_stays_on_legacy_path

### `test_autopilot_run_unit.py` (305줄) — scripts/autopilot/run_unit.py 테스트 — kind="code" 확장 부분만.

- class **TestBuildPrompt**: test_docs_kind_uses_docs_template, test_code_kind_uses_code_template_with_scope_and_verify, test_code_kind_prompt_requires_following_embedded_spec, test_code_kind_prompt_forbids_git_dash_c, test_code_kind_missing_scope_warns_instead_of_empty
- class **TestBuildCmd**: test_docs_kind_uses_base_allowed_tools_and_budget, test_code_kind_uses_code_allowed_tools_and_budget
- class **TestPostVerify**: test_docs_kind_skips_verification, test_code_kind_passes_when_command_succeeds, test_code_kind_fails_when_command_fails, test_code_kind_defaults_to_full_pytest_when_verify_empty
- class **TestCommitLeftovers**: test_clean_worktree_is_noop, test_commits_in_scope_files_only, test_directory_scope_prefix_matches
- class **TestVerifyFailureRequeue**: test_first_verify_failure_requeues_without_card, test_env_failure_provisions_then_requeues_without_card, test_env_failure_unfixable_fails_with_card, test_second_verify_failure_still_retries, test_third_verify_failure_fails_with_card
- class **TestDecisionsChangedCommitAware**: test_no_change_is_false, test_committed_change_is_detected, test_uncommitted_change_is_still_detected
- functions: test_abs_venv_rewrites_relative_venv_python, test_sync_block_holds_item_in_queue, test_verify_card_options_and_fresh_append, test_abs_venv_redirects_absolute_cd_to_worktree, test_verify_card_has_review_recommendation_and_add_target, test_promote_add_target_and_retry_scope_note, test_verify_failure_widens_scope_once_then_cards

### `test_autopilot_settings.py` (41줄) — settings.py 경로 상수 — QUEUE_PATH/STATE_DIR는 AUTOPILOT_HOST_DIR, DECISIONS_PATH는

- functions: test_queue_is_under_autopilot_host_dir, test_decisions_path_is_under_worktree_dir, test_host_dir_env_override_changes_queue_path

### `test_autopilot_size_followup.py` (42줄)

- functions: test_oversize_waits_for_decision, test_recommendation_by_overshoot, test_choose_split_queues_and_defer_closes

### `test_autopilot_split_migrate.py` (30줄)

- functions: test_migrates_queued_split, test_dry_run_changes_nothing, test_skips_started_or_decided

### `test_autopilot_stream.py` (43줄) — claude 스트림 실행기 — rate_limit_event 도착 즉시 원장 기록(값이 바뀐 경우만), 관측 시각 노출.

- functions: test_append_observation_dedupes_unchanged, test_stream_run_records_observation_before_exit, test_stream_run_timeout_kills, test_budget_summary_exposes_observed_at

### `test_autopilot_trailers.py` (21줄)

- functions: test_strip_trailers, test_scrub_range_rewrites

### `test_autopilot_verify_doctor.py` (137줄) — verify 진단·lint·재시도 분기.

- functions: test_diagnose, test_reason_tag_and_stop, test_retry_hint_contains_output, test_lint, test_handle_missing_target_extends_scope_then_stops, test_prompt_uses_hint, test_lint_absence_baseline_outside_scope, test_tag_reason_puts_errors_before_warnings, test_missing_package, test_lint_rejects_uninstalled_runner, test_handle_missing_dep_registers_install_card, test_count_absence_is_absence_hit, test_hit_target_finds_out_of_scope_file, test_handle_absence_hit_extends_scope, test_fix_target_real_and_absence_hit

### `test_autopilot_worktree_provision.py` (145줄) — worktree.provision — 워크트리에 없는 untracked 의존성(.venv·node_modules)을 메인 체크아웃에서 링크.

- functions: test_links_missing_paths_and_excludes, test_idempotent, test_replaces_broken_link, test_repoints_link_to_another_checkout, test_default_source_is_autopilot_host, test_skips_existing_real_dir_and_missing_source, test_noop_when_same_dir_or_missing_wt, test_verify_env_normalizes_minimal_systemd_env, test_retry_prompt_includes_previous_verify_failure, test_discard_leftovers_and_sync_recovers, test_sync_merges_and_regenerates_files_index_conflict, test_sync_aborts_on_other_conflict

### `test_backfill_activity_groups.py` (84줄) — activity_groups 백필 스크립트 테스트.

- class **TestBackfill**: test_backfill_creates_groups, test_backfill_primary_source_priority, test_backfill_ignores_ungrouped, test_backfill_idempotent, test_backfill_multiple_groups, test_backfill_activity_date_from_start_time
- functions: conn

### `test_bg_sync_batch_error.py` (63줄) — bg_sync — 일반 예외로 끝난 배치는 전체 0건일 때 failed로 마감한다.

- class **_Timeout**: 없음
- functions: test_all_batches_failed_marks_failed, test_partial_success_stays_completed, test_exception_in_batch_is_classified

### `test_bg_sync_concurrency.py` (83줄) — bg_sync — 동시 시작 중복 방지, (user, service) 키 분리.

- class **_FakeThread**: start, is_alive
- functions: test_concurrent_start_creates_one_job, test_different_users_do_not_collide, test_create_failure_releases_slot, test_cancel_job_marks_cancelled_with_reason, test_cancel_job_without_active_job_is_noop

### `test_bg_sync_wait.py` (80줄) — bg_sync_wait(T4) — 가짜 스레드 join, 타임아웃 반환, 서비스 토큰 비차단 실패.

- class **FakeThread**: is_alive, join
- functions: test_wait_user_joins_until_done, test_wait_user_timeout_returns_pending, test_wait_user_no_threads_is_done, test_real_thread_join, test_garmin_slot_global_one_nonblocking, test_acquire_failure_releases_partial, test_over_release_ignored

### `test_boost_hold.py` (97줄) — BOOST 보류(ADR-050 F4) — adjuster boost_hold 주입, todays_adjustment_with_hold, Hero hold_reason.

- functions: conn, test_boost_allowed_without_hold, test_boost_allowed_when_hold_false, test_boost_held, test_hold_irrelevant_when_no_boost_condition, test_wrapper_holds_without_crs, test_wrapper_holds_on_hold_error, test_wrapper_releases, test_hero_held_is_as_planned_with_reason, test_no_direct_adjust_todays_plan_calls

### `test_briefing.py` (79줄) — tests/test_briefing.py — briefing.py 클립보드 프롬프트 조립 테스트.

- functions: conn, test_build_briefing_prompt_contains_context, test_build_briefing_prompt_no_data_graceful, test_build_chip_prompt_weekly_review, test_build_chip_prompt_today_deep_injects_activity_extra, test_build_chip_prompt_unknown_chip, test_get_clipboard_prompt_briefing_mode, test_get_clipboard_prompt_chip_mode

### `test_bulk_loader.py` (247줄) — GarminBulkLoader 테스트.

- class **TestSingleSummary**: test_loads_one_activity, test_activity_core_fields
- class **TestMultipleSummaries**: test_loads_multiple_activities
- class **TestDuplicateSkip**: test_duplicate_is_skipped
- class **TestInvalidJson**: test_bad_json_is_counted_as_error
- class **TestMissingZip**: test_missing_file_returns_failed
- class **TestBadZip**: test_not_a_zip_returns_failed
- class **TestSummaryAndDetail**: test_detail_metrics_saved, test_detail_without_summary_is_skipped
- class **TestNonJsonFilesIgnored**: test_fit_and_gpx_ignored

### `test_calculate_acwr_canonical.py` (32줄) — calculate_acwr 는 metric_store 의 정식 acwr(EWMA 7/42)를 읽는다 (D1f 통일).

- functions: test_none_when_no_metric, test_latest_primary_value_and_status

### `test_caldav_push.py` (97줄) — CalDAV 연동: UID 멱등 등록·사라진 일정 삭제·실패 사유·재계획 동기화 (mocked DAVClient).

- class **FakeEvent**: delete
- class **FakeCal**: save_event, event_by_uid
- functions: cal, c, test_push_is_idempotent_and_dtend_next_day, test_removed_workout_is_deleted_remotely, test_not_installed_raises, test_connection_reasons, test_sync_after_replan_noop_without_pushes_and_swallows_errors

### `test_calendar_feed_index.py` (69줄) — calendar_feed_index — 발급/재발급/해제/조회, 평문 토큰 미저장.

- functions: test_issue_lookup_and_status, test_rotate_invalidates_old_token, test_revoke, test_no_plaintext_token_on_disk, test_not_revealable_without_key, test_lookup_rejects_bad_format, test_touch_throttled

### `test_calendar_feed_routes.py` (169줄) — 공개 캘린더 피드 라우트 + auth_cf 우회 + gunicorn 로그 마스킹 + rate_window.

- functions: client, test_valid_token_serves_ics_without_cookie, test_etag_304_and_head, test_unknown_and_rotated_token_404, test_ip_404_rate_limit, test_token_rate_limit, test_client_family, test_auth_cf_bypass_on_feed_path, test_redact_token_in_logs, test_redacting_logger_masks_access, test_rate_window_basic, test_api_lifecycle, test_api_not_revealable_without_key, test_public_base_url

### `test_calendar_feed_service.py` (123줄) — calendar_feed_service — RFC 5545 준수, 제외 필드, 결정성, UID 안정성.

- functions: conn, test_valid_structure_and_crlf, test_rest_excluded_and_dtend_next_day, test_summary_description_format, test_excluded_fields_absent, test_deterministic_bytes_and_dtstamp, test_uid_stable_across_regeneration_and_salt, test_escape_and_fold, test_empty_plan_valid, test_no_identity_and_event_cap, test_default_range, test_accepted_rest_removes_event_and_move_shifts_date, test_move_into_range_from_outside

### `test_chat_context_checkin.py` (131줄) — tests/test_chat_context_checkin.py — build_checkin_context / format_checkin_line 단위 + 통합.

- functions: test_no_checkin_returns_none, test_today_checkin_fields, test_old_checkin_ignored, test_yesterday_checkin_included, test_empty_checkin_returns_none, test_empty_checkin_note_whitespace_returns_none, test_note_truncated_at_200, test_integration_checkin_in_chat_context, test_integration_no_checkin_not_in_context

### `test_chat_context_insight.py` (62줄) — Coach 컨텍스트 해석 보강(C-2) — Lap 요약·플랜 이행·HRV 분포.

- functions: test_empty_db_adds_nothing, test_plan_adherence_and_hrv, test_lap_summary_fade

### `test_chat_context_intents.py` (69줄) — AI 채팅 의도별 컨텍스트 빌더 회귀 테스트 — 스키마 드리프트 방지.

- functions: test_every_intent_builder_runs_on_current_schema, test_today_context_reads_todays_activity, test_today_context_without_activity_is_none, test_lookup_context_reads_target_date_activities

### `test_chat_context_race.py` (87줄) — test_chat_context_race.py — _add_race_context + _format_chat_context 통합 테스트.

- class **TestRaceContextWithGoal**: test_race_hub_in_context, test_formatted_text_contains_form_prediction, test_formatted_text_contains_target_prediction, test_formatted_text_contains_tsb_values
- class **TestRaceContextNoGoal**: test_race_hub_is_none_or_no_goal, test_formatted_text_no_form_prediction, test_formatted_text_no_target_prediction
- functions: ctx_with_goal, ctx_no_goal

### `test_chat_context_scope.py` (30줄) — chat_context_scope·exclude_notes — 전송 범위 목록과 메모 제외 (design §4.3).

- functions: test_describe_scope_marks_note_optional, test_describe_scope_no_note_when_blank, test_exclude_notes_drops_memo_from_prompt

### `test_chat_context_workout_type.py` (122줄) — workout_type_classified 컬럼 버그 수정 회귀 테스트 (BUG-WORKOUT-TYPE-COLUMN).

- class **TestRaceHistoryFromTextValue**: test_race_included_without_name_keyword, test_race_not_included_when_only_numeric_value
- class **TestTodayDetailWorkoutType**: test_today_detail_has_workout_type, test_today_detail_no_classification_key_absent
- class **TestSimilarActivities**: test_similar_activities_populated, test_no_similar_activities_without_classification

### `test_chat_engine_cq.py` (14줄)

- functions: test_trailing_reco_line_stripped, test_complete_coach_passes_allowed_tools

### `test_chat_engine_events.py` (52줄) — chat_result on_event/cancelled 훅 — 비동기 답변 단계 이벤트(30-coach-chat design §6.2).

- class **_Resp**: json
- functions: test_stage_events_per_provider_and_rule, test_cancelled_stops_chain_before_next_provider, test_tool_stage_emitted

### `test_chat_engine_result.py` (138줄) — chat_result — 엔진 상태·동의 게이트·체인 구성·예산 (30-coach-chat design §4.1·§4.3·§8).

- class **_Resp**: json
- functions: calls, test_404_on_selected_falls_to_second_provider, test_all_fail_gives_rule_fallback_with_reason, test_no_external_call_before_consent, test_consent_for_other_provider_requires_reconsent, test_fallback_disabled_uses_single_provider, test_rule_only_without_keys_and_rule_by_choice, test_exclude_notes_keeps_memo_out_of_prompt, test_budget_exhausted_stops_chain, test_legacy_chat_returns_tuple, test_rule_text_has_no_ai_coach_self_reference, test_v2_chip_with_ai_uses_free_text_path_with_tools, test_fallback_order_custom_and_cq_third, test_fallback_order_empty_means_no_fallback_and_default_kept

### `test_chat_engine_rules_grade.py` (54줄) — Coach 규칙 답변 — 회복 등급 → 강도 매핑과 오늘 판정 일치 (design 30-coach-chat §7.2, §8).

- functions: test_grade_to_intensity, test_no_grade_uses_fatigue_level, test_grade_codes_match_recovery_output, test_fatigue_level_caps_good_grade, test_checkin_steps_down_at_least_one_level, test_no_abc_grade_strings_in_rule_modules

### `test_chat_engine_threads.py` (42줄) — chat_engine._load_recent_chat()의 thread_id 필터링 — Phase 7 Coach 다중 스레드(D3).

- class **TestLoadRecentChat**: test_default_thread_id_none_ignores_thread, test_thread_id_filters_to_that_thread_only, test_empty_thread_returns_empty

### `test_chat_readiness.py` (81줄) — tests/test_chat_readiness.py — Coach 채팅이 Today·adjuster와 같은 readiness_decision을 쓰는지 검증.

- functions: conn, test_adjuster_fatigue_matches_readiness_decision, test_build_context_has_decision_and_adjustment, test_plan_line_shows_original_and_adjusted, test_chat_verdict_equals_today_headline, test_rested_runner_keeps_planned_session, test_no_data_graceful

### `test_check_race_invariants.py` (70줄) — RC-e: 대회 불변식 3·4 검사.

- functions: db, test_clean_and_empty, test_invariant3_violation, test_invariant4_cache_mismatch, test_finish_race_expects_null_target, test_inactive_null_date_exception

### `test_check_user_dirs.py` (51줄) — scripts/check_user_dirs.py — 운영 점검 스크립트(S3-1) 단위 테스트.

- functions: test_clean_root_returns_0, test_violations_masked_and_exit_1, test_show_names_flag, test_symlink_escape_flagged, test_read_only_and_missing_root

### `test_cirs.py` (83줄) — CIRS (Composite Injury Risk Score) 단위 테스트 — 설계서 4-6.

- class **TestCIRS**: test_high_acwr_means_high_cirs, test_optimal_acwr_means_low_cirs, test_confidence_present, test_category_is_readiness, test_no_data, test_child_metrics_have_parent_and_correct_names
- functions: test_acwr_risk_band

### `test_claude_queue_client.py` (60줄) — claude_queue.run_job 스레드·진행·취소 확장 (E4-a).

- functions: test_thread_fields_and_progress, test_should_cancel_queued

### `test_coach_activity_context.py` (72줄) — tests/test_coach_activity_context.py — Coach 활동 컨텍스트(근거 카드·추천 질문·프롬프트 요약).

- functions: test_suggested_questions_by_class, test_activity_context_card, test_activity_context_missing, test_prompt_summary_and_thread_injection, test_prompt_summary_includes_feedback_and_respects_note_consent, test_list_rows_carry_rpe

### `test_coach_async.py` (153줄) — coach_async 테스트 — 워커 실행·이벤트 로그·SSE 복원·취소 (INLINE 모드로 결정적 실행).

- functions: db_file, test_start_runs_and_streams_events, test_stream_honors_last_event_id, test_stream_restores_from_db_when_log_is_gone, test_duplicate_start_while_running_is_rejected, test_start_unknown_message_returns_false, test_rule_mode_skips_ai, test_worker_exception_emits_error, test_cancel_running_sets_flag, test_cancel_orphan_pending_marks_row, test_orphan_pending_stream_becomes_error, test_source_text_follows_regenerate_chain

### `test_coach_cq_context.py` (55줄)

- functions: test_insight_lines_order_and_filter, test_insight_lines_missing_table, test_system_ctx_and_hash_stable, test_turn_prompt_truncates, test_build_cq, test_run_chain_picks_prompt_per_provider

### `test_coach_engine_health.py` (136줄) — coach_engine_health / coach_consent — 엔진 라벨, H0 집계, 동의 upsert.

- functions: test_labels, test_health_degraded_after_three_fallbacks_and_clears_on_ok, test_health_ignores_rule_only, test_save_consent_upsert_keeps_accepted_at_for_same_provider, test_save_consent_rejects_non_llm, test_get_engine_rule_only_when_no_keys, test_legacy_rule_label_single_source, test_row_status_overrides_engine_json, test_message_engine_view_lists_actual_attempts, test_failure_history_prefix_on_retry_success, test_failure_history_absent_for_plain_and_legacy_messages, test_every_status_reason_has_label, test_consent_accepts_claude_queue_and_engine_is_llm

### `test_coach_evidence.py` (181줄) — coach_evidence 테스트 — 답변 근거 v2 (role·스냅샷·drift·legacy).

- class **TestPureHelpers**: test_rest_signal, test_is_drifted_threshold_and_sign, test_cited_needs_keyword_and_number, test_cited_by_topic_without_number, test_cited_rounding_tolerance
- class **TestBuildAnswerEvidence**: test_rule_path_roles_and_snapshot, test_llm_path_keeps_only_cited_and_pinned, test_db_error_returns_empty, test_dedupes_by_metric
- class **TestViewEvidence**: test_legacy_without_snapshot, test_user_message_and_empty, test_drift_detected_after_recalc, test_no_drift_when_unchanged, test_wellness_current, test_kst_date_invalid
- functions: test_adjustment_in_effect_follows_state, test_briefing_extras_skip_items_without_metric, test_expected_source_failure_degrades_with_warning, test_code_defect_is_not_swallowed

### `test_coach_rule_handlers.py` (153줄) — Coach 규칙 핸들러 레지스트리 (design 30-coach-chat §7.3, §8).

- functions: conn, test_registry_and_chip_text_match, test_today_advice_first_sentence_is_today_headline, test_today_advice_no_recovery_row, test_today_advice_checkin_fatigue_steps_down, test_unknown_chip_and_free_text_are_honest, test_chips_hide_unanswerable, test_every_answerable_chip_answers_without_raw_numbers, test_no_goal_answers_point_to_registering, test_goal_without_prediction, test_goal_answer_has_goal_prediction_and_gap, test_taper_date, test_week_plan_lists_remaining, test_free_text_answer_without_data

### `test_coach_rule_intent.py` (64줄) — 규칙 답변 자유 입력 키워드 → 칩 순서 (UX C-14). 답을 추측하지 않고 칩 안내만 바꾼다.

- functions: conn, test_intent_chips_keywords_in_priority_order, test_rank_followups_falls_back_to_default_order, test_free_text_answer_varies_by_question, test_rule_based_response_passes_message_and_uses_goal_chips

### `test_coach_service.py` (370줄) — coach_service 테스트 — Phase 7a D5.

- class **TestListThreads**: test_empty, test_lists_with_last_message_preview
- class **TestGetThread**: test_not_found, test_returns_thread_and_messages
- class **TestCreateThread**: test_creates_thread_and_stores_both_messages, test_title_truncated_for_long_message, test_does_not_leak_into_other_threads
- class **TestEvidence**: test_create_thread_evidence_is_list, test_create_thread_evidence_has_snapshot_and_role, test_create_thread_empty_db_has_no_evidence, test_get_thread_assistant_has_evidence_list, test_get_thread_user_message_evidence_empty, test_get_thread_no_evidence_json_key
- class **TestAddMessage**: test_appends_to_existing_thread, test_updates_thread_timestamp
- class **TestEngineState**: test_message_carries_engine_view_and_as_of, test_get_thread_exposes_engine, test_legacy_message_without_engine_json, test_engine_called_with_stored_consent_and_require_consent
- class **TestRegenerate**: test_creates_pending_child_and_hides_parent_after_success, test_failed_child_keeps_parent_visible, test_unknown_or_user_message_returns_none
- class **TestAsyncContract**: test_create_returns_pending_and_user_message_immediately, test_create_thread_is_idempotent_by_client_msg_id, test_add_message_is_idempotent_by_client_msg_id, test_status_mapping, test_followups_json_preferred_over_engine_json
- class **TestChipAndFollowups**: seen, test_chip_only_thread_uses_chip_text, test_followups_exclude_asked_chips, test_regenerate_keeps_chip_id, test_user_messages_have_no_followups
- functions: create_thread, add_message

### `test_config_sync_sources.py` (28줄) — 레거시 `<소스>_disabled` 키 마이그레이션과 is_source_enabled.

- functions: test_legacy_key_moves_and_disables, test_canonical_key_not_overwritten, test_idempotent_and_default_base_is_all, test_load_config_applies_migration

### `test_config_utils.py` (99줄) — config.py 헬퍼 함수 테스트 — save_config, update_service_config, redact.

- functions: tmp_config, test_save_config_creates_file, test_save_config_roundtrip, test_save_config_overwrites, test_update_service_config_creates_file, test_update_service_config_partial_update, test_update_service_config_new_service, test_redact_masks_password, test_redact_masks_token, test_redact_does_not_mutate_original, test_redact_empty_value_unchanged

### `test_console_control.py` (76줄) — 관제 제어 — 플래그·화이트리스트·타이머 drop-in·감사 로그.

- functions: test_pause_resume_stop, test_tunables_validation, test_start_clears_stopped_cycle_state, test_pause_keeps_cycle_state, test_resume_starts_loop_but_pause_does_not, test_resume_after_failed_halt_keeps_cursor, test_set_timer_whitelist_and_commands

### `test_console_deploy.py` (159줄) — 배포(C5) — 머지·게이트·push·p0 반영·서비스 재시작을 run() 가짜로 검증(실제 git/systemctl 미호출).

- functions: fake_run, test_candidates_filters_base_zero_ahead_symbolic_head_and_ops_host, test_preview_detects_ops_paths, test_deploy_blocks_on_dirty_trunk, test_deploy_aborts_merge_conflict, test_deploy_resets_on_gate_failure, test_deploy_success_without_ops_skips_p0, test_deploy_success_with_ops_merges_p0_and_restarts, test_deploy_skips_p0_when_host_dirty, test_ops_gate_runs_trunk_tests_with_console_interpreter, test_audit_changes_count_as_ops

### `test_console_flow.py` (143줄) — 진행 흐름(flow.build) 계산 + 루프 이벤트 기록.

- functions: test_build_from_events, test_design_batches_are_summed, test_deploy_stage_and_old_round_ignored, test_fallback_from_progress_log, test_loop_records_events, test_event_trims_large_file, test_sub_states_reset_on_new_audit_pass, test_steps_only_current_phase_with_failures, test_sweep_stream_emits_step_events, test_sweep_fix_badge_only_during_fix_round, test_open_decisions_counts_only_open, test_deploy_hold_marks_stage5_with_reason

### `test_console_items.py` (88줄) — 개발 항목 목록·상세(items) + 라우팅.

- functions: test_item_list_groups_and_counts, test_item_detail_review_and_report, test_routes, test_pipeline_steps_from_stage_ledger_and_git, test_git_facts_parses_ids_and_base, test_done_items_sorted_by_recent_completion, test_done_at_prefers_ledger_over_commit_time

### `test_console_overview.py` (47줄) — C1 — 관제 콘솔 overview/decision_list.

- functions: test_queue_summary, test_overview_and_decisions, test_overview_has_release, test_redo_not_counted_and_closed_capped

### `test_console_server.py` (243줄) — 관제 서버 — 라우팅·결정 선택 검증·HTTP 실호출(127.0.0.1 임시 포트).

- functions: test_choose_validation, test_save_note_keeps_status, test_log_tail_and_route, test_deploy_routes, test_http_origin_and_content_type, test_static_files_served, test_timers_and_tunable_values, test_notify_console_hint, test_change_choice_from_chosen_and_blocked_kinds, test_change_choice_applied_reopen_fail, test_review_action, test_failed_action, test_review_text_not_truncated, test_pause_action_writes_progress_log, test_pipeline_running_step, test_timed_verify_marks_and_clears_state, test_deploy_failed_applied_cannot_be_reopened, test_choose_promotes_item_immediately, test_failed_action_verify_requeue_carries_diagnosis, test_queued_action_moves_item_up

### `test_constraints.py` (65줄)

- functions: test_heat_moves_quality_and_keeps_km, test_heat_tag_includes_forecast_temp, test_heat_below_threshold_noop, test_blocked_redistribute_cap, test_b_race_week, test_cross_substituted, test_race_impact_windows_and_protection, test_race_impact_empty_outside_window

### `test_consumer_migration.py` (257줄) — Phase 5-J consumer migration 검증 테스트.

- class **TestActivityService**: test_distance_m_present_in_row, test_filter_min_distance_m
- class **TestTrends**: test_weekly_distance_km, test_fitness_trend_daily_metrics, test_fitness_trend_activity_metrics, test_fitness_trend_returns_none_when_no_data
- class **TestWeeklyScore**: test_total_distance_km
- class **TestActivityDeep**: test_distance_km_alias_sql
- class **TestDedup**: test_assign_group_no_crash, test_auto_group_all_no_crash
- class **TestGarminV2Mappings**: test_extract_api_returns_distance_m, test_extract_zip_returns_distance_m
- class **TestRunalyzeExtractor**: test_extract_core_distance_m
- class **TestIntervalsExtractor**: test_extract_core_distance_m
- class **TestViewsExportCSV**: test_csv_distance_km_conversion
- functions: conn

### `test_context_autodetect.py` (83줄) — 여행·고지대 자동 감지 + RHR/HRV 질문 (NEW-2·8).

- functions: test_detect_travel_flags_large_tz_shift, test_detect_travel_ignores_small_shift_and_no_data, test_detect_altitude_needs_threshold_and_delta, test_rhr_hrv_question_requires_both, test_run_creates_candidates_once, test_reference_today_honors_injected_clock_without_tz_data

### `test_context_episode_delete.py` (62줄) — 에피소드 삭제 연쇄 테스트 (NEW-18·28).

- functions: test_missing_returns_none, test_travel_keeps_history, test_illness_anonymizes_and_withdraws, test_illness_clears_cache_and_chats

### `test_context_episodes.py` (85줄) — context_episodes·illness_consent 서비스 단위 테스트 (NEW-1~3·9·13·19·22·12~17).

- functions: conn, test_open_confirmed_and_idempotent, test_invalid_kind, test_close_not_before_start, test_candidate_expires_after_two_days, test_fresh_candidate_stays_and_confirm, test_dismiss_only_candidate, test_illness_reconfirm_boundary, test_list_all_hides_dismissed, test_consent_state_machine, test_redact_without_consent

### `test_context_runs.py` (66줄) — P7-PRED-14: RunHistoryMixin.get_runs / get_active_goal / get_race_results / canonical 시리즈.

- functions: test_get_runs_twin_hr_and_race, test_get_runs_excludes_end_day_and_laps, test_tempo_name_not_race, test_perf_time_uses_elapsed_when_close, test_active_goal_and_race_results, test_metric_series_canonical_only

### `test_cq_coach_chain.py` (50줄) — 코치 체인의 claude_queue 선두 처리·진행 콜백·tool_names 수집 테스트.

- functions: test_chain_cq_leads_with_fallback, test_chain_cq_unavailable_no_fallback_is_empty, test_chain_cq_requires_consent, test_complete_coach_maps_progress, test_complete_coach_no_conn, test_feed_collects_tool_names

### `test_credential_store.py` (195줄) — credential_store.py 테스트 — Fernet 암호화/복호화 라운드트립.

- functions: fernet_key, with_key, without_key, production_without_key, test_roundtrip, test_non_sensitive_fields_unchanged, test_encrypted_values_have_prefix, test_no_double_encryption, test_empty_values_not_encrypted, test_plaintext_passthrough_on_decrypt, test_no_key_development_passthrough, test_no_key_production_raises, test_generate_key_is_valid_fernet_key, test_original_config_not_mutated

### `test_critical_power.py` (81줄)

- class **TestCriticalPower**: test_with_power_data, test_no_power, test_confidence

### `test_crs.py` (243줄)

- class **TestCRS**: test_full_level, test_high_acwr_restricts, test_low_body_battery, test_boost_condition, test_no_signals, test_missing_inputs_are_not_reported_as_pass, test_category
- class **TestEvaluate**: test_roundtrip_matches_calculator_output, test_no_row_returns_none, test_exact_date_only, test_ignores_non_primary_other_metric_and_scope, test_newest_primary_row_wins_on_same_date, test_invalid_data_returns_none, test_field_defaults_and_type_normalization, test_db_error_propagates, test_does_not_write
- class **TestCRSConfidence**: test_full_inputs_with_rolling_confidence_one, test_short_rolling_marks_estimated, test_no_signals_confidence_zero_row_kept

### `test_csp_report.py` (197줄) — POST /api/v1/csp-report — 로그 전용 보고 수신 (S3 8단계, SRV-12·SEC-12).

- functions: app, client, post, lines, test_legacy_report_204_without_origin, test_reporting_api_format_204, test_charset_in_content_type_ok, test_exempt_from_origin_gate_but_other_post_is_not, test_get_not_allowed, test_wrong_content_type_204_logged, test_no_content_type_204, test_unparsable_204_logged, test_reporting_api_non_csp_types_ignored, test_oversize_body_204_logged_not_parsed, test_body_at_limit_is_accepted, test_extension_scheme_flagged_and_excluded, test_inline_blocked_judged_by_source_file, test_extension_logged_below_warning_real_violation_at_warning, test_is_extension_unit, test_query_and_fragment_stripped_from_logs, test_fields_truncated_and_non_str_safe, test_newline_injection_stays_in_one_record, test_report_count_capped, test_not_enveloped_and_has_security_headers, test_parse_reports_unit

### `test_daily2_calcs.py` (139줄) — Daily-Scope 2차 calculator 테스트.

- class **TestUTRS**: test_with_wellness_and_tsb, test_no_data
- class **TestCIRS**: test_with_metrics, test_no_data
- class **TestFEARP**: test_compute, test_non_running
- class **TestRMR**: test_with_wellness, test_no_data
- class **TestADTI**: test_with_ctl_series, test_insufficient_data

### `test_daily_calcs.py` (108줄) — Daily-Scope 1차 calculator 테스트 (PMC, ACWR, LSI, Monotony).

- class **TestPMC**: test_compute, test_no_data
- class **TestACWR**: test_compute, test_no_ctl
- class **TestLSI**: test_compute, test_no_today
- class **TestMonotony**: test_compute, test_no_data

### `test_daniels_kalman.py` (33줄) — P7-PRED-20: Daniels–Gilbert 공식·강도 구간·세트 등가 지속시간, 로컬 레벨 칼만(순수).

- functions: test_formula_anchors, test_zone_order, test_equivalent_minutes_rest_ratio, test_kalman_weights_and_decay

### `test_daniels_table.py` (75줄) — daniels_table 유틸리티 테스트.

- class **TestTrainingPaces**: test_vdot_50_paces, test_interpolation, test_boundary_low, test_boundary_high
- class **TestRacePredictions**: test_vdot_50_predictions, test_sub3_marathon
- class **TestVolume**: test_marathon_volume, test_race_volume_half, test_race_volume_10k
- class **TestTpaceConversion**: test_vdot_to_t_pace, test_t_pace_to_vdot_roundtrip, test_t_pace_to_vdot_interpolated

### `test_darp_r4.py` (114줄) — P7-PRED-51: DARP r4 섀도 — 칼만 결합, 비대칭·유지 앵커 변형, T0 동작, 섀도는 primary 가 아님.

- functions: test_path_c_kalman_combination, test_shadow_providers_never_primary, test_asym_maint_variant, test_maint_loss_only_when_ctl_drops, test_t0_without_heart_rate, test_no_data_returns_empty, test_paced_race_is_lower_bound_not_anchor, test_auto_effort_by_duration

### `test_darp_v2.py` (77줄) — P7-PRED-51: DARP v2 (c)/(b) 경로.

- functions: test_path_c_values, test_path_b_needs_ref, test_pairs_same_distance_skipped, test_5k_best_effort_signal

### `test_dashboard_service.py` (202줄) — tests/test_dashboard_service.py — Phase 5-B 서비스 레이어 테스트.

- functions: conn, test_get_dashboard_data_full, test_get_dashboard_data_wellness, test_get_dashboard_data_readiness_values, test_get_dashboard_data_training_status, test_get_dashboard_training_phase_maintaining, test_get_dashboard_data_race_predictions, test_get_dashboard_data_weekly_summary, test_get_dashboard_data_no_wellness, test_get_dashboard_data_no_metrics, test_get_dashboard_data_default_date, test_get_pmc_chart_data, test_get_pmc_chart_data_structure, test_get_pmc_chart_data_empty, test_get_daily_metric_chart, test_get_daily_metric_chart_empty, test_get_daily_metric_chart_nonexistent_metric

### `test_data_audit_d_io.py` (219줄) — V2-AUDIT 묶음 D(데이터·설정) — 가져오기 판별·크기 제한, 내보내기 기간·행 수·진행률, 토큰·AI 키·본문 검증.

- functions: test_detect_unknown_csv_and_source_mismatch, test_detect_broken_csv_field, test_detect_zip_traversal, test_extension_hint_follows_source, import_client, test_import_rejections_leave_no_upload_dir, test_import_too_large_before_write, econn, test_export_params_messages_and_future, test_quick_filename_includes_period, test_wellness_csv_skips_empty_rows, test_export_route_content_type_and_rows, test_build_archive_reports_progress, token_client, test_mcp_token_body_validation, test_mcp_token_days_integer_ok, test_json_object_rejects_array_on_calendar_feed, test_ai_key_format_rejected, test_ai_key_ok_and_blank_feedback

### `test_data_audit_d_sync.py` (195줄) — V2-AUDIT 묶음 D(데이터·설정) — 오류 문구 정리·연결 실패 구분·동기화 상태·소스 토글·기준값 검사.

- functions: test_classify_text_and_public_message, test_check_failure_reason, test_sync_state_error_has_no_raw_detail, test_sync_state_finds_success_beyond_recent_window, test_list_recent_jobs_filters_services_and_status, test_runs_hide_raw_error_and_non_sync_jobs, test_connect_failure_message_distinguishes_network, test_connection_skip_codes, test_strava_app_ready, rd_client, test_trigger_unreachable_is_503, test_patch_unconnected_source_is_409, test_is_connected, pconn, test_check_changes_lthr_must_be_below_hrmax, test_check_changes_source_without_value, test_profile_patch_status_codes

### `test_data_connect.py` (88줄) — POST /data/sources/<p>/connect|test|disconnect — 키 연결·테스트·해제·return_to 검사.

- functions: env, test_safe_return_to, test_connect_intervals_saves_and_reports, test_connect_failure_rolls_back, test_connect_validation, test_connect_strava_redirect_validates_return_to, test_test_endpoint, test_disconnect_clears_credentials_only_keep_data

### `test_data_health_service.py` (36줄) — tests/test_data_health_service.py — 부하 커버리지.

- functions: test_empty, test_counts_missing_within_window_only

### `test_data_quality.py` (318줄) — 분석 파이프라인 데이터 품질 검증 테스트.

- class **TestTrendsRanges**: test_weekly_distances_in_km, test_weekly_pace_range, test_fitness_ctl_atl_range, test_fitness_tsb_range, test_nonzero_weeks_exist, test_fitness_ctl_present
- class **TestWeeklyScoreRanges**: test_score_0_to_100, test_grade_valid, test_components_non_negative, test_data_distance_km
- class **TestActivityDeepRanges**: first_act_id, test_structure_keys, test_pace_format, test_distance_km_not_m, test_hr_range, test_fitness_context_ctl_present
- class **TestDashboardRanges**: test_required_keys, test_training_phase_valid, test_weekly_summary_non_negative, test_ctl_range_when_present, test_recent_activities_have_distance
- class **TestWellnessRanges**: test_hrv_range, test_resting_hr_range, test_sleep_score_range, test_trend_arrays_same_length, test_wellness_detail_has_core
- functions: rich_conn

### `test_data_service.py` (102줄) — data_service·GET /data/{summary,sources,runs} — 소스 카드·상세·개요·기록.

- functions: conn, test_sources_cards_have_two_axes_and_counts, test_source_detail_counts_and_coverage, test_source_detail_unknown_is_none, test_runs_parse_counts_and_filter_errors, test_summary_tiles, test_summary_empty_db_does_not_raise, client, test_endpoints

### `test_data_settings.py` (78줄) — PATCH /data/sources/<p>, /data/sync/auto — 소스 on/off·자동 동기화 설정.

- functions: env, test_disable_source_stops_pending, test_enable_source_does_not_stop, test_source_validation, test_auto_patch_saves_and_restarts, test_auto_patch_rejects, test_auto_settings_next_run

### `test_db_helpers.py` (238줄) — db_helpers.py 단위 테스트 — Phase 1 조건 8, 9

- class **TestUpsertActivitySummary**: test_insert_new, test_upsert_updates, test_no_duplicate_rows
- class **TestUpsertMetric**: test_insert_single, test_batch_upsert, test_upsert_updates_value
- class **TestUpsertDailyWellness**: test_insert, test_merge_keeps_first_non_null, test_default_does_not_overwrite_existing, test_overwrite_updates_non_null_values, test_overwrite_ignores_null_new_values
- class **TestGetPrimaryMetrics**: test_get_primary_returns_list, test_get_all_providers, test_get_primary_empty_scope
- class **TestUpsertPayload**: test_insert_and_no_change, test_update_on_change
- class **TestDbStatus**: test_returns_dict
- functions: db

### `test_db_helpers_batch.py` (101줄) — db_helpers batch 함수 테스트 (Phase 3 추가분).

- class **TestLapsBatch**: test_insert_laps, test_upsert_laps_update, test_skip_no_lap_index
- class **TestStreamsBatch**: test_insert_streams, test_replace_on_reinsert
- class **TestBestEffortsBatch**: test_insert_efforts, test_upsert_effort, test_skip_no_effort_name

### `test_db_schema_v25.py` (41줄) — v25 스키마(activity_feedback·user_settings) 테스트.

- functions: test_tables_created_and_idempotent, test_rpe_check_rejects_out_of_range, test_note_length_check, test_create_tables_wires_v25_and_version

### `test_db_schema_v31.py` (54줄) — 스키마 v31 plan_adjustments: 멱등, CHECK, 부분 유니크.

- functions: conn, test_idempotent, test_check_constraints, test_partial_unique_live, test_registered_in_create_tables

### `test_db_schema_v32.py` (57줄) — 스키마 v32 plan_replans·ux_goals_one_active: 멱등, 중복 active 정리, 유니크 강제.

- functions: test_idempotent, test_duplicate_active_cleanup_keeps_newest, test_second_active_insert_fails, test_check_constraints, test_registered_and_migrates

### `test_db_schema_v33.py` (39줄) — 스키마 v33 plan_replans.start_source 확장: 멱등, 행·인덱스 보존, 새 값 허용.

- functions: test_preserves_rows_and_index_and_idempotent, test_new_sources_allowed_bogus_rejected, test_schema_version

### `test_db_schema_v34.py` (17줄) — 스키마 v34 caldav_pushes: 멱등, (date, slot) 유일.

- functions: test_ensure_idempotent_and_unique

### `test_db_schema_v35.py` (55줄) — 스키마 v35 — plan_replans.rules_version, effective_rules_version, anchor 별 규칙 버전.

- functions: test_ensure_v35_idempotent, test_effective_follows_goal_without_anchor_version, test_effective_by_week_and_undone, test_schedule_prefix_unchanged_and_tail_uses_anchor_version

### `test_db_schema_v36.py` (23줄)

- functions: test_drops_retired_tables_idempotent, test_migrate_drops_legacy_in_old_db

### `test_db_schema_v37.py` (106줄) — 스키마 v37 — plan_adjustments 재생성(source 11종·signals_json·묶음 유니크·crs 재분류).

- functions: test_classify_crs, test_rebuild_reclassifies_and_keeps_rows, test_idempotent_and_new_sources_allowed, test_grouped_unique_index, test_duplicate_live_rolls_back_and_dry_run_reports, test_dry_run_distribution_no_write, test_file_db_backup

### `test_db_schema_v38.py` (83줄) — 스키마 v38 — race_calendar·context_episodes·illness_consent_events 가산 CREATE.

- functions: conn, test_creates_and_idempotent, test_race_defaults_and_checks, test_race_unique_indexes, test_context_episodes_checks, test_illness_consent_checks, test_full_chain_reaches_v38, test_lookup_indexes_exist_and_used

### `test_db_schema_v39.py` (164줄) — 스키마 v39 — goals.race_id + race_calendar 백필.

- functions: conn, test_empty_and_idempotent, test_completed_creates_done_a_race_and_idempotent, test_done_bc_reuse_promoted_and_reported, test_active_reuses_planned_and_promotes, test_active_plan_state_by_date_range, test_active_without_date_stays_null, test_inactive_without_date_uses_created_date_with_offset, test_inactive_without_date_server_local_fallback, test_cancelled_goal_makes_cancelled_race_and_future_counted, test_resync_cache, test_backup_file_created_and_failure_blocks, test_invariant3_blocks_index

### `test_db_schema_v40.py` (126줄) — 스키마 v40 + planner_store(PLN-38) 테스트.

- functions: test_adds_columns_and_idempotent, test_check_rejects_planner_without_goal, test_existing_planner_row_blocks_migration, conn, test_write_requires_goal_id, test_write_restore_keeps_id, test_save_weekly_plan_scoped_delete, test_save_weekly_plan_requires_goal_id, test_replace_range_goal_scoped, test_insert_planned_workouts_only_in_allowed_files, test_check_adj_accepted_mismatch

### `test_db_schema_v41.py` (24줄) — 스키마 v41 (goals.plan_snapshot_json) 테스트.

- functions: test_adds_column_and_idempotent, test_create_tables_reaches_v41

### `test_db_schema_v42.py` (71줄) — 스키마 v42 (신발 관리 v2: user_shoes·activity_shoe·gear.shoe_id) 테스트.

- functions: test_v41_to_v42_idempotent_keeps_gear_rows, test_new_db_ddl_matches_migrated, test_one_active_default_per_kind, test_shoe_delete_sets_gear_null_with_fk, test_check_constraints

### `test_db_schema_v43.py` (69줄) — v43 마이그레이션 — activity_streams.sample_idx (같은 초 샘플 보존).

- functions: test_schema_version, test_migration_preserves_rows_and_is_idempotent, test_fresh_db_has_sample_idx, test_same_second_samples_are_kept, test_extractor_assigns_sample_idx

### `test_db_schema_v49.py` (22줄) — 스키마 v49 — milestones.source_ref 추가(멱등, 기존 행 보존).

- functions: test_adds_source_ref_idempotent, test_no_table_is_noop

### `test_db_schema_v50.py` (31줄) — 스키마 v50 — context_episodes.kind CHECK 에 injury 추가(재생성, 행·id·인덱스 보존, 멱등).

- functions: test_rebuild_preserves_rows_and_indexes, test_fresh_db_has_injury

### `test_db_schema_v52.py` (23줄) — 스키마 v52 — daily_wellness_source(가산·멱등).

- functions: test_additive_and_idempotent, test_fresh_db_has_table

### `test_db_setup.py` (234줄) — db_setup 테스트.

- class **TestPhase1Schema**: setup_db, test_schema_version_is_20, test_pipeline_tables_count, test_app_tables_exist, test_canonical_view_exists, test_activity_summaries_38_columns
- functions: test_get_db_path, test_create_tables, test_planned_workouts_new_columns, test_migrate_db_idempotent, test_activities_unique_index, test_activities_insert, test_migrate_v18_adds_evidence_json, test_canonical_view_untouched_when_definition_unchanged, test_canonical_view_recreated_when_definition_differs, test_canonical_view_survives_concurrent_create_tables

### `test_dedup.py` (189줄) — Dedup 단위 테스트.

- class **TestDedup**: test_same_activity_different_sources, test_different_activities_not_grouped, test_same_source_not_grouped, test_distance_threshold_exceeded, test_three_sources_same_activity, test_no_distance_falls_back_to_time, test_one_sided_zero_distance_not_grouped, test_preserves_existing_groups_on_rerun, test_third_source_joins_existing_group
- class **TestActivityGroupsUpsert**: test_assign_group_id_creates_activity_group, test_auto_group_all_creates_activity_groups, test_primary_source_priority, test_activity_groups_updated_on_rerun

### `test_deep_analysis.py` (98줄) — 심화 분석 서비스·API (V2-AI-CLAUDE-QUEUE E5-d).

- functions: db, test_split_output, test_pick_activity_id_prefers_latest_run, test_generate_stores_and_caches, test_generate_failures, test_background_progress_and_cancel, test_api

### `test_deep_thread.py` (78줄) — deep_thread 테스트 — 'AI 분석'이 코치 스레드의 첫 답변이 된다 (INLINE 모드).

- functions: db_file, test_start_ready_fills_first_message, test_start_failed_and_cancelled, test_stage_emitter_reports_tools, test_post_route_returns_thread

### `test_deploy_card.py` (21줄) — 운영 반영 실패 결정 카드 — 종류별 검토안·추천안 생성.

- functions: test_card_has_review_and_recommendation, test_recommendation_by_kind

### `test_deploy_hold.py` (91줄) — 운영 반영 실패 보류 — 카드 생성·라운드 유지·선택 적용.

- functions: test_hold_keeps_round_and_opens_card, test_release_actions, test_release_fix_unit_queues_once, test_redo_status_keeps_waiting, test_retry_success_advances_failure_reholds, test_step_waits_then_releases_and_run_until_stop_breaks

### `test_di_v2.py` (28줄) — P7-PRED-89: DI v2 — 랩 기반 후반 효율 유지율, 상한 없음.

- functions: test_drift_lowers_di_and_no_cap, test_short_runs_empty

### `test_doc_sync.py` (97줄) — 문서 동기화 검증 테스트.

- class **TestMetricDictionarySync**: setup, test_dictionary_exists, test_calculator_count_matches, test_group_count_matches, test_all_calculators_documented, test_all_groups_documented, test_no_outdated_table_count

### `test_eftp.py` (70줄)

- class **TestEFTP**: test_from_vdot, test_no_vdot, test_confidence

### `test_engine.py` (209줄) — Metrics Engine 통합 테스트.

- class **TestTopologicalSort**: test_trimp_before_hrss, test_pmc_before_acwr, test_acwr_before_cirs, test_all_calculators_included
- class **TestRunActivityMetrics**: test_produces_metrics, test_metrics_in_store
- class **TestRunDailyMetrics**: test_with_trimp, test_ramp_rate_parent_metric_id_links_to_ctl, test_utrs_child_parent_metric_id_links, test_cirs_child_parent_metric_id_links
- class **TestRunForDate**: test_full_pipeline
- class **TestClearRunpulse**: test_clears_only_runpulse

### `test_engine_backfill.py` (45줄) — tests/test_engine_backfill.py — 부하(TRIMP) 누락 보정 백필.

- functions: test_find_missing_only_running_with_hr_and_duration, test_backfill_computes_trimp_and_ctl_then_is_idempotent, test_nothing_to_do_returns_empty

### `test_envelope_handlers.py` (124줄) — tests/test_envelope_handlers.py — register_envelope_handlers (SRV 2.3, ADR-048 1단계).

- functions: client, test_unhandled_exception_is_json_500_without_leaking, test_404_in_view_is_envelope, test_400_keeps_description, test_405_raised_in_view_is_envelope, test_routing_level_404_405_are_outside_blueprint_handlers, test_413_is_envelope, test_unmapped_http_status_uses_name_as_code, test_api_bp_has_the_shared_handlers

### `test_export_archive.py` (94줄) — export_archive — 그룹 선택, 기간 필터, 해제 에피소드, 미마이그레이션 skip, 비밀 차단, 디스크, 부분 파일 정리.

- functions: conn, test_manifest_and_readme, test_sensitive_groups_listed, test_dismissed_episodes_excluded_by_default, test_optional_table_missing_is_skipped, test_required_table_missing_fails_and_cleans_up, test_secret_value_aborts, test_disk_full, test_check_free_space_ok, test_purge_all_runs_per_user

### `test_export_demo_milestones.py` (36줄) — scripts/synth_smoke/export_demo_milestones — /demo 마일스톤 전체 이력 스냅샷(ADR-057).

- functions: test_shift_dates_moves_items_and_cursor, test_build_history_anchors_to_snapshot_day_and_hides_internal, test_main_writes_key_preserving_other_keys

### `test_export_groups.py` (50줄) — export_groups — 허용목록이 실제 스키마를 빠짐없이 덮고, 비밀 컬럼/값을 막는다.

- functions: real_conn, test_every_real_table_is_grouped_or_excluded, test_no_secret_columns_in_exported_tables, test_secret_column_rejected, test_secret_value_detected, test_defaults_and_sensitive

### `test_export_service.py` (160줄) — export_service — 빠른 CSV, 아카이브 zip, 이력/만료, API 라우트.

- functions: conn, test_formatters, test_parse_params, test_activities_groups_and_prefers_garmin, test_wellness_and_load, test_quick_export_bom_and_parseable, test_build_archive, test_archive_excludes_calendar_feed_and_tokens, test_job_view_expiry, test_routes

### `test_extractor_base.py` (76줄) — BaseExtractor와 MetricRecord 단위 테스트.

- class **DummyExtractor**: extract_activity_core, extract_activity_metrics
- class **TestMetricRecord**: test_is_empty_all_none, test_is_not_empty_numeric, test_is_not_empty_text, test_is_not_empty_json
- class **TestBaseExtractorHelpers**: setup_method, test_metric_returns_none_when_all_none, test_metric_returns_record_with_value, test_metric_with_text, test_metric_with_json, test_collect_filters_none, test_default_methods_return_empty

### `test_extractors_cross.py` (303줄) — Cross-extractor 일관성 테스트.

- class **TestGetExtractorFactory**: test_returns_correct_instance, test_case_insensitive, test_unknown_source_raises, test_returns_new_instance_each_call
- class **TestCoreKeysConsistency**: test_required_keys_present, test_all_keys_are_valid_columns, test_no_none_values_in_output
- class **TestMetricNoDuplicateWithCore**: test_no_overlap
- class **TestAllMetricsHaveCategory**: test_category_set, test_no_empty_metrics
- class **TestDistanceUnit**: test_distance_key_is_meters
- class **TestSecondsHelper**: test_already_seconds, test_milliseconds_conversion, test_none_returns_none, test_boundary_86400, test_exactly_86400, test_float_input
- class **TestCrossExtractorConsistency**: test_all_extractors_registered, test_all_have_unique_source, test_source_field_matches_class_source, test_activity_type_is_normalized, test_source_url_contains_source_id, test_all_extractors_inherit_base, test_pace_sec_km_reasonable, test_duration_sec_reasonable

### `test_fatigue.py` (95줄) — tests/test_fatigue.py — src.training.fatigue.readiness_decision 단위 테스트.

- functions: conn, test_no_data_returns_data_pending_headline, test_high_fatigue_overrides_good_tsb_headline, test_low_fatigue_falls_back_to_tsb_headline, test_explicit_tsb_overrides_lookup, test_readiness_decision_freshness_hedge

### `test_fearp_v2.py` (10줄) — P7-PRED-90: fearp v2 — 외기·이슬점 보정, 기기 온도 미사용.

- functions: test_heat_penalty_table

### `test_fixture_loader.py` (17줄)

- functions: test_fixture_root_exists, test_fixture_path_resolves_readme, test_read_text_fixture_reads_readme

### `test_fixtures_layout.py` (21줄)

- functions: test_fixtures_layout_exists

### `test_format_ko.py` (37줄) — format_ko — Coach 규칙 답변 표기 단일 소스.

- functions: test_distance_pace_duration, test_signed_uses_unicode_minus, test_labels, test_sanitize_raw_floats_and_sec_per_km

### `test_garmin_activity_extras.py` (59줄) — garmin_activity_extras — 부가 엔드포인트 조회·저장·재조립.

- functions: test_fetch_stores_and_returns_both, test_failure_continues_with_other_endpoint, test_rate_limit_raises_stop, test_load_roundtrip_unwraps_list_payload, test_load_missing_returns_empty

### `test_garmin_activity_sync.py` (343줄) — DoD #6: Garmin activity sync 흐름 — mock API 기반.

- class **TestGarminActivitySync**: test_sync_empty_list, test_sync_one_activity, test_sync_skip_unchanged, test_sync_with_streams, test_sync_rate_limit_error, test_sync_detail_failure_continues, test_primary_resolution
- class **TestGarminLaps**: test_laps_saved_from_splits, test_splits_payload_stored, test_existing_activity_missing_splits_is_refetched, test_splits_failure_does_not_break_sync
- class **TestGarminStreamBackfill**: test_streams_request_large_maxchart, test_existing_activity_without_streams_is_backfilled, test_existing_activity_with_streams_is_skipped, test_list_window_has_one_day_margin
- class **TestGarminExtras**: test_extras_stored_and_metrics_saved, test_extras_failure_does_not_break_sync, test_existing_activity_missing_extras_backfills_only_extras

### `test_garmin_auth_migration.py` (190줄) — garmin_auth.py garminconnect 0.3.x 마이그레이션 테스트.

- class **TestTokenstorePath**: test_default_path, test_explicit_path, test_user_id_path, test_user_id_email_sanitize, test_explicit_takes_precedence_over_user_id
- class **TestLogin**: test_no_token_file_raises, test_token_file_exists_calls_login, test_token_dump_called_on_success, test_429_propagated, test_auth_error_wraps_to_auth_required, test_generic_exception_wraps_to_auth_required
- class **TestCheckConnection**: test_no_tokenstore_dir, test_dir_exists_no_token_file, test_old_garth_token_detected, test_valid_token_with_access_token, test_valid_token_with_di_access_token, test_corrupted_token_json, test_token_missing_access_key

### `test_garmin_backfill.py` (225줄) — garmin_backfill.py 테스트 — Layer 0 저장 + 라우팅 검증.

- class **TestSaveZipMetrics**: test_routes_metric_fields_to_metric_store, test_skips_none_values
- class **TestBackfillFromZip**: test_insert_new_stores_raw_payload, test_insert_new_no_operationalerror_on_nondll_columns, test_insert_new_routes_metrics, test_update_filters_nondll_columns, test_update_links_raw_payload_to_activity

### `test_garmin_backfill_job.py` (45줄) — Garmin 강제 재수집 백필 잡 — 완료 활동 재처리·이어하기·종목 필터·429 중단.

- functions: test_pending_filters_sport_and_done, test_backfill_refetches_completed_activity_and_resumes, test_backfill_stops_on_rate_limit

### `test_garmin_bg_extensions.py` (70줄) — 웹 bg_sync 확장 동기화 — 호출 구성·최근 N일 제한·429 전파.

- class **_TooMany**: 없음
- class **_Client**: get_training_status, get_heart_rates, get_race_predictions, get_lactate_threshold
- functions: conn, test_window_with_today_calls_snapshots_and_daily, test_old_window_is_skipped_beyond_recent_days, test_window_partly_recent_is_clamped_without_snapshots, test_429_propagates_even_though_inner_sync_swallows

### `test_garmin_cleanup.py` (55줄)

- class **FakeClient**: get_workout_by_id, delete_workout
- functions: test_targets_sorted_and_filtered, test_cleanup_partial_failure_and_retry, test_rejects_undone_and_missing

### `test_garmin_connect_service.py` (253줄) — garmin_connect_service(T2~T4) — 로그인·MFA·토큰 붙여넣기·해제. Garmin 은 전부 가짜(tests/helpers_garmin).

- functions: env, test_token_dir_rules, test_login_success_persists_and_clears_explicit_paths, test_login_needs_mfa_clears_password, test_login_error_mapping_keeps_existing_token, test_login_validation, test_cooldown_blocks_garmin_calls, test_import_error_maps_upstream_503, test_dump_oserror_maps_internal, test_multi_worker_returns_mfa_unavailable, test_mfa_success_persists, test_mfa_wrong_code_keeps_pending_then_expires, test_mfa_rate_limited_keeps_pending, test_mfa_upstream_error_discards, test_mfa_validation_and_other_user, test_parse_token, test_submit_token_verifies_inline_then_saves, test_submit_token_rejected_not_saved, test_disconnect_removes_tokens_and_clears_config, test_connected_token_readable_by_sync_rules, test_data_connect_delegates_garmin, test_mask_email, test_rate_window_remaining_counts_from_latest_hit, test_cooldown_retry_after_is_actual_remaining, test_garmintokens_env_is_dropped_on_import

### `test_garmin_dynamics.py` (60줄) — v44 — Garmin 러닝 다이내믹스(스트림·랩) 컬럼. 키는 운영 계정 실응답(2026-11-17) 기준.

- functions: test_stream_extracts_dynamics, test_lap_extracts_dynamics, test_dynamics_persist_roundtrip, test_ensure_v44_idempotent_on_old_tables

### `test_garmin_extractor.py` (376줄) — Garmin Extractor 단위 테스트.

- class **TestGarminActivityCore**: test_required_fields, test_distance_and_time, test_pace_calculated, test_heart_rate, test_training_effects_in_metrics, test_running_dynamics, test_location, test_no_none_values, test_source_url, test_empty_input_returns_minimal
- class **TestGarminActivityMetrics**: test_basic_metrics, test_no_empty_metrics, test_detail_hr_zones, test_detail_weather, test_indoor_weather_all_null_yields_no_metrics, test_no_core_duplicates
- class **TestGarminLaps**: test_lap_extraction, test_lap_pace_calculated, test_empty_detail
- class **TestGarminDataQualityGuards**: test_doubled_cadence_is_halved, test_normal_cadence_is_kept, test_missing_cadence_stays_none, test_lap_doubled_cadence_is_halved, test_negative_stress_is_ignored
- class **TestGarminWellness**: test_wellness_core, test_resting_hr_prefers_user_summary_over_sleep, test_resting_hr_falls_back_to_sleep_payload, test_missing_sleep_dto_yields_no_sleep_fields, test_body_battery_without_levels_is_skipped, test_wellness_metrics, test_wellness_metric_values, test_fitness
- class **TestGarminExtractorStreams**: test_basic_parsing, test_elapsed_sec_sequence, test_none_values_excluded, test_elapsed_sec_fallback_to_index, test_empty_descriptors_returns_empty, test_non_dict_input_returns_empty, test_temperature_prefers_air
- class **TestGarminTrainingReadinessList**: test_wrapped_list_is_unwrapped_and_prefers_wakeup, test_bare_list_without_wakeup_uses_latest, test_empty_list_yields_nothing
- functions: ext, summary_raw, detail_raw, wellness_raw

### `test_garmin_lap_fields.py` (114줄) — P7-PRED-12: Garmin 랩 확장 필드·스트림 키 선택.

- functions: test_lap_extras_drops_none, test_pick_prefers_first_key_list_and_dict, test_extractor_uses_real_time_axis, test_laps_keep_gap_and_step, test_activity_gap_metric_sec_per_km, test_garmin_lap_extras_preserved, test_garmin_stream_uses_sum_elapsed_and_distance, test_lap_semantics_kind_trigger_index_duration, test_lap_start_localized_by_summary_offset, test_save_laps_replaces_stale_rows_of_same_source, test_ensure_v45_moves_intensity_out_of_trigger

### `test_garmin_local_sync_api.py` (365줄) — POST /api/garmin/local-sync 엔드포인트 테스트.

- class **TestGarminLocalSyncEndpoint**: test_returns_202_on_valid_token, test_missing_token_returns_400, test_empty_token_dict_returns_400, test_days_clamped_to_90, test_di_access_token_accepted, test_token_saved_to_disk, test_combined_token_saved_to_disk, test_combined_token_accepted, test_non_json_body_returns_400
- class **TestSyncKeyValidation**: test_valid_sync_key_returns_202, test_missing_sync_key_returns_401, test_wrong_sync_key_returns_401, test_no_cf_config_dev_allows_any_key, test_no_cf_config_production_returns_500
- class **TestAuthCfBypass**: test_local_sync_path_bypasses_auth, test_other_path_blocked_in_production

### `test_garmin_local_sync_script.py` (248줄) — scripts/garmin_local_sync.py 유닛 테스트.

- class **TestEnsureDeps**: test_skips_install_when_garminconnect_importable, test_installs_when_garminconnect_missing
- class **TestLoadDotenv**: test_loads_from_env_file, test_ignores_comments_and_blank_lines
- class **TestGarminLogin**: test_returns_token_dict_on_success, test_fresh_login_creates_token_file, test_exits_on_too_many_requests
- class **TestUploadToken**: test_posts_json_with_cf_headers, test_exits_on_401
- class **TestTokenOnlyMode**: test_saves_token_locally

### `test_garmin_maxmet_fields.py` (31줄)

- functions: test_normal_list_by_date, test_integer_fallback_when_no_precise, test_skips_missing_generic_and_empty, test_invalid_values_ignored

### `test_garmin_maxmet_sync.py` (58줄)

- class **FakeClient**: get_max_metrics_range
- functions: test_saves_metric_and_raw, test_idempotent, test_error_returns_zero, test_backfill_splits_windows, test_backfill_stops_on_429

### `test_garmin_mfa_store.py` (104줄) — garmin_mfa_store(T1) + worker_count(T9) — TTL·uid 바인딩·사용자당 1개·오답 폐기·이중 제출·워커 감지.

- functions: test_put_get_roundtrip_and_hash_only, test_ttl_expiry_with_injected_clock, test_other_user_ticket_rejected_and_logged, test_wrong_ticket_rejected, test_one_pending_per_user, test_five_failures_discard, test_claim_blocks_double_submit_until_release, test_sweep_and_discard, test_remaining_seconds, test_detect_worker_count, test_check_single_worker_disables_mfa

### `test_garmin_ref_parsers.py` (43줄) — P7-PRED-25: Garmin 참조값 파서.

- functions: test_lt_latest_shape, test_lt_history_list_and_garbage, test_race_predictions_latest_and_history, test_lt_history_dict_shape

### `test_garmin_ref_sync.py` (69줄) — P7-PRED-25: Garmin 참조값 동기화(가짜 클라이언트).

- class **FakeClient**: get_lactate_threshold, get_race_predictions
- class **WindowClient**: get_race_predictions, get_lactate_threshold
- functions: test_snapshots, test_history_and_failure, test_history_is_split_into_windows

### `test_garmin_training_status.py` (72줄) — Garmin training_status 중첩 payload 파서 테스트.

- class **FakeClient**: get_training_status
- functions: test_primary_device_selected, test_falls_back_to_first_and_empty, test_saves_garmin_loads_not_pmc, test_no_data_is_noop, test_user_summary_updates_steps_without_source_column

### `test_garmin_wellness_sync.py` (151줄) — DoD #7: Garmin wellness sync 6 endpoint — mock API 기반.

- class **TestGarminWellnessSync**: test_sync_one_day, test_resync_updates_partial_day_values, test_sync_multi_day, test_sync_skip_unchanged, test_sync_stores_raw_payloads, test_sync_metrics_created, test_sync_partial_endpoint_failure

### `test_garmin_zone_weather.py` (38줄) — garmin_zone_weather 단위 변환·None 처리 테스트.

- functions: test_f_to_c, test_mph_to_ms, test_hr_zone_seconds_real_list, test_hr_zone_seconds_invalid, test_weather_values_converts_units, test_weather_values_indoor_empty

### `test_goal_reported_load.py` (27줄) — v28: 목표 생성 시 사용자 입력 시작 부하(최근 주간 km·최장 롱런 km).

- functions: test_reported_load_roundtrip_and_default_none, test_v28_migration_idempotent_and_missing_column_safe

### `test_goal_rules_version.py` (52줄) — U16e: 목표별 계획 규칙 버전 고정·플래그·마이그레이션.

- functions: test_schema_version_and_default_two, test_new_goal_fills_plan_weeks_and_explicit_v1_allowed, test_explicit_version_and_downgrade, test_migration_adds_column_to_legacy_goals_idempotent, test_get_rules_version_missing_goal_is_one

### `test_goals.py` (116줄) — goals.py 테스트.

- functions: test_add_goal_returns_id, test_get_goal, test_get_goal_not_found, test_list_goals_active_default, test_list_goals_all, test_get_active_goal_returns_latest, test_get_active_goal_none_when_empty, test_update_goal, test_update_goal_invalid_field, test_complete_goal, test_cancel_goal, test_complete_nonexistent_goal, test_cancel_nonexistent_goal, test_list_goals_empty, test_add_goal_minimal

### `test_group_once.py` (62줄) — tests/test_group_once.py — activity 계산 그룹당 1회·그룹 입력 병합(21 design §7.3 C3, DECISIONS D10).

- functions: test_copy_id_is_computed_on_canonical_only, test_stale_copy_rows_pruned, test_group_streams_and_metric_filled_from_sibling

### `test_heat_forecast.py` (62줄) — 예보 기온 → 폭염 보정(E10) 순수 변환.

- functions: test_morning_temps_and_pct, test_forecast_cache_hit_skips_getter, test_forecast_failure_not_cached, test_forecast_morning_temps_cached_and_pct_derived

### `test_heat_model.py` (25줄) — P7-PRED-33: 기온 계수 적합 + 수축.

- functions: test_ols_exact, test_few_points_returns_default, test_shrinkage_toward_truth

### `test_hr_profile.py` (45줄) — P7-PRED-24: HR 프로필 자체 추정 + 참조값.

- functions: test_second_part_hr, test_self_profile_from_race, test_fallback_and_ref

### `test_hr_zone_bpm.py` (36줄) — tests/test_hr_zone_bpm.py — 플랜 심박존 → LTHR 기준 bpm 구간.

- functions: test_no_lthr_returns_none, test_zone_ranges_from_lthr, test_invalid_zone

### `test_import_service.py` (143줄) — import_service — 종류 감지, 사본 미리보기(원본 불변), 실행 결과, API 라우트.

- functions: udb, test_detect_kind, test_preview_does_not_touch_original, test_apply_then_duplicates, test_safe_extract_rejects_traversal, test_routes, test_run_job_records_result, test_reimport_updates_changed_distance

### `test_index_ui_default.py` (46줄) — `/` 진입 분기 — 사용자 ui_default → 전역값 → v2(/v2/today).

- functions: make_client, test_default_goes_to_v2, test_global_v1_still_goes_to_v2, test_global_v2, test_stored_v1_falls_back_to_v2

### `test_injury_adjustment.py` (144줄) — 부상 에피소드 → 조정 단독 트리거·AI 일반화·삭제 연쇄 (ADR-058).

- functions: c, test_active_injury_is_standalone_trigger, test_mild_active_injury_reduces, test_return_window_triggers_reduce_then_ends, test_unconfirmed_or_future_injury_ignored, test_illness_and_pain_unchanged, test_propose_uses_generic_reason, test_injury_always_redacted_for_ai, test_insight_hides_injury_signal, test_delete_injury_withdraws_injury_only_proposal

### `test_insight_evidence.py` (112줄) — 능동 인사이트 다듬기 근거(insight_evidence) + facts 포함 큐 다듬기(ADR-059 2단계).

- functions: queue, test_evidence_facts_non_health_only, test_polish_key_changes_with_facts, test_queue_polish_with_facts_hit_then_invalidated, test_queue_polish_rejects_numbers_outside_facts_and_health, test_no_consent_never_calls_queue, test_consent_revoked_hides_fact_based_polish, test_key_chain_skipped_for_fact_rows

### `test_insight_polish.py` (88줄) — 능동 인사이트 문장 다듬기·Coach 컨텍스트 블록 (V2-REPAIR D4).

- functions: conn, test_validate, test_polish_stores_and_exposes, test_fallback_on_bad_output, test_fallback_on_exception_and_no_provider, test_stale_polish_invalidated_when_rule_text_changes, test_coach_context_block, test_coach_context_empty_has_no_block, test_no_consent_no_polish_and_rule_text

### `test_insight_service.py` (114줄) — 능동 인사이트 규칙·사건 수명주기 (V2-REPAIR D1).

- functions: sig, conn, kinds, test_load_spike_boundaries, test_recovery_low_needs_two_members, test_missing_signal_ignored, test_pain_flag_hides_illness, test_data_gap_boundaries, test_refresh_dedupes_and_updates, test_refresh_resolves_when_cleared, test_dismiss_suppresses_for_seven_days, test_order_and_seen, test_rule_failure_keeps_open_events

### `test_integration_realdb.py` (1024줄) — 실 데이터(pansongit@gmail.com) 기반 통합 테스트.

- class **TestRawActivitySummaries**: test_distance_m_range, test_elapsed_time_range, test_avg_pace_running_only, test_hr_range, test_elevation_nonneg, test_source_valid, test_timestamp_iso, test_no_duplicate_source_ids
- class **TestRawWellness**: test_sleep_score_range, test_sleep_duration_range, test_hrv_range, test_resting_hr_range, test_body_battery_range, test_stress_range, test_weight_range, test_no_duplicate_dates
- class **TestRawMetricStore**: test_ctl_atl_range, test_tsb_range, test_acwr_range, test_vo2max_range, test_training_load_range, test_hr_zone_sec_range, test_is_primary_uniqueness
- class **TestRawActivityStreams**: test_heart_rate_range, test_cadence_range, test_speed_ms_range, test_altitude_range, test_lat_lon_bounds
- class **TestRawCanonicalView**: test_no_source_id_dupes, test_canonical_lte_summaries, test_valid_sources, test_distance_range
- class **TestTrendsRangesReal**: test_weekly_distances_in_km, test_weekly_pace_running, test_fitness_ctl_atl_range, test_fitness_tsb_range, test_nonzero_weeks_count
- class **TestWeeklyScoreRangesReal**: test_score_range, test_grade_valid, test_components_non_negative
- class **TestActivityDeepRangesReal**: recent_run_ids, test_structure_keys, test_pace_format_or_none, test_distance_km_unit, test_hr_in_range
- class **TestEfficiencyRangesReal**: run_with_streams_id, test_calculate_efficiency_structure, test_decoupling_pct_range
- class **TestRecoveryRangesReal**: test_recovery_status_always_dict, test_recovery_score_range, test_recovery_grade_valid, test_recovery_trend_structure
- class **TestZonesRangesReal**: test_analyze_zones_structure, test_zone_pct_sums, test_weekly_zone_trend_length, test_weekly_zone_trend_pct_range
- class **TestDashboardRangesReal**: dashboard, test_required_keys, test_training_phase_valid, test_weekly_summary_non_negative, test_ctl_when_present, test_pmc_chart_sorted, test_pmc_chart_values, test_daily_metric_chart
- class **TestWellnessRangesReal**: test_detail_is_dict, test_hrv_range, test_resting_hr_range, test_sleep_score_range, test_trend_arrays_same_length
- class **TestActivityServiceRangesReal**: test_list_pagination, test_list_distance_km, test_detail_structure, test_filter_sport, test_streams_values
- class **TestDedupIntegrity**: test_group_source_uniqueness, test_canonical_ratio_plausible, test_no_orphan_canonical
- class **TestExportRangesReal**: test_distance_km_from_canonical, test_pace_conversion_plausible
- class **TestAllActivitySummaryColumns**: test_column_range
- class **TestAllWellnessColumns**: test_column_range, test_sleep_start_time_exists
- class **TestAllMetricStoreRanges**: test_metric_range
- class **TestAllLapsRanges**: has_laps, test_laps_table_has_data, test_lap_distance_m_range, test_lap_duration_sec_range, test_lap_avg_hr_range, test_lap_avg_pace_running
- class **TestAllBestEffortsRanges**: has_efforts, test_efforts_table_has_data, test_effort_distance_m_range, test_effort_elapsed_time_range, test_effort_implied_pace_running
- functions: real_conn

### `test_intervals_extractor.py` (88줄) — Intervals.icu Extractor 단위 테스트.

- class **TestIntervalsActivityCore**: test_required_fields, test_distance_time, test_stride_length_converted, test_training_load_in_metrics
- class **TestIntervalsActivityMetrics**: test_training_metrics, test_hr_zones, test_metric_values
- class **TestIntervalsWellness**: test_wellness_core, test_fitness
- functions: ext, activity_raw, wellness_raw

### `test_intervals_sync.py` (157줄) — DoD #9: Intervals.icu activity + wellness sync — mock 기반.

- class **TestIntervalsActivitySync**: test_sync_one_activity, test_sync_empty, test_sync_skip_unchanged, test_sync_no_credentials
- class **TestIntervalsWellnessSync**: test_wellness_sync, test_wellness_skip_unchanged, test_wellness_fitness_stored

### `test_ledger_claim.py` (82줄) — claim_run·heartbeat — 원자적 선점, stale 정리, 동시성.

- functions: db, test_claim_empty_ledger_returns_running_row, test_claim_blocked_by_fresh_running, test_claim_other_service_independent, test_claim_closes_stale_and_takes_slot, test_claim_saves_params, test_concurrent_claims_single_winner, test_heartbeat_updates_and_stops

### `test_llm_budget.py` (164줄) — llm_budget(T7) — 200회째 허용·201회째 quota_user, 전역 합산 거부, usage 추정, KST 자정 경계, 세마포어 busy, 단일 호출 지점.

- functions: test_user_calls_limit_200_then_refuse, test_user_tokens_limit, test_global_sum_refuses_other_user, test_global_warning_once, test_usage_estimate_when_missing, test_claude_usage_fields, test_kst_midnight_boundary, test_resets_at_next_midnight, test_semaphore_three_then_busy, test_per_minute_limit_busy, test_unscoped_measured_not_blocked, test_env_override_and_bad_json, test_ensure_scope_keeps_outer_and_uid_from_db, test_usage_today_and_global_ratio, test_post_meters_through_single_point, test_post_refused_makes_no_http, test_httpx_post_single_call_site

### `test_llm_budget_ux.py` (125줄) — LLM 한도 초과 UX(T8) — Coach 규칙 답변+reason+resets_at, 설정 usage_today, Today reason, 워밍 uid 락·80% 중단.

- functions: test_coach_quota_falls_back_to_rule_with_reason, test_reason_labels_and_engine_view, test_settings_view_has_usage_today, test_connection_test_scoped_and_refused, test_today_narrative_rule_with_reason, test_warm_lock_is_per_user, test_warm_scoped_as_warm, test_warm_stops_at_global_80pct, test_coach_async_scopes_uid_from_db_path

### `test_long_run_rules.py` (92줄) — U16-LR L1: 롱런 하한·상한 순수 규칙 — 설계서 §8.1 경계값 표(#1~#17).

- functions: ctx, test_floor_boundaries, test_floor_uses_long12_basis, test_half_base_low_volume_week_has_no_long, test_cap_boundaries, test_share_ratio_by_days, test_min_viable_week_km, test_floor_never_exceeds_cap, test_prog_cap_only_with_prev_long, test_budget_full_build_moves_mp_into_long, test_budget_relaxes_floor_before_dropping_long, test_budget_floor_matches_recorded_ctx, test_feasible_week_km_monotone_and_full_peak_share

### `test_marathon_rules.py` (43줄) — U16g: R6 MP 규칙(순수 함수).

- functions: test_prescribed_mp_without_goal_and_data, test_prescribed_mp_weekly_progress, test_prescribed_mp_capped_by_12s_and_goal, test_long_run_pace_clamped, test_long_mp_share_by_phase, test_taper_week1_mp_range, test_race_week_session

### `test_marathon_shape.py` (93줄)

- class **TestMarathonShape**: test_with_data, test_no_vdot, test_goal_basis_and_unreachable
- functions: test_tanda_required_roundtrip

### `test_marathon_types_wiring.py` (56줄) — U16h: marathon·long_mp 유형 배선(스키마 CHECK·구조·판정·매처·라벨·푸시).

- functions: test_fresh_schema_accepts_new_types, test_v27_rebuild_keeps_rows_columns_and_indexes, test_marathon_structure_and_outcome_on_target, test_long_mp_structure_is_max_only, test_matcher_and_labels

### `test_match_hooks.py` (34줄) — match_hooks — 신규 활동 0건이면 skip, 예외는 error 로 반환, 신규 있으면 최근 N주 매칭 실행.

- functions: test_skip_when_no_new_activities, test_runs_weeks_when_new, test_error_is_reported_not_raised, test_count_canonical_empty

### `test_matcher_context_crs.py` (59줄) — matcher_context._get_condition_snapshot — 저장된 CRS 가 스냅샷에 채워지는지 (ADJ-22).

- functions: test_snapshot_fills_crs_from_stored_row, test_snapshot_crs_none_without_row_or_other_day, test_snapshot_crs_none_on_invalid_row, test_snapshot_other_fields_unaffected_by_crs, test_skipped_outcome_persists_crs, test_snapshot_tsb_acwr_stale_rule

### `test_mcp_audit.py` (33줄) — mcp_remote.audit — 기록·절단·IP 해시·보존 정리·조회.

- functions: idx, test_record_and_query_with_truncation_and_ip_hash, test_purge_removes_only_old_rows

### `test_mcp_http_routes.py` (182줄) — POST /mcp — 킬 스위치, 토큰 인증(세션 무시), 제한, 감사, auth_cf 예외.

- functions: env, test_disabled_returns_404, test_no_or_bad_token_same_401, test_cookie_only_is_rejected_and_no_set_cookie, test_tools_list_and_audit_record, test_ping_not_audited_and_notification_202, test_disallowed_tool_is_tool_error, test_tool_call_uses_token_user_not_session_or_config, test_mcp_origin_judged_against_allowed_origins_not_host, test_batch_and_bad_json_rejected, test_body_too_large_and_origin_and_version, test_get_and_delete_405, test_call_rate_limit_429, test_auth_failure_ip_block, test_auth_cf_exempts_mcp_exact_only

### `test_mcp_protocol.py` (100줄) — mcp_remote.protocol / safe_conn / policy — 허용 집합, 버전 협상, 일반화 오류, 읽기 전용 보장.

- functions: db_path, test_version_negotiation, test_initialize_echoes_supported_version, test_tools_list_filtered_by_allowed, test_disallowed_tool_looks_unknown_and_never_connects, test_generic_errors_hide_exception_text, test_unknown_method_and_notification, test_safe_conn_allows_select_blocks_writes, test_safe_conn_blocks_attach, test_safe_conn_time_limit, test_every_tool_is_classified

### `test_mcp_server.py` (125줄) — MCP 서버 — DB 결정, 읽기 전용, stdio 프레임, 프로토콜 응답.

- class **TestResolveDbPath**: test_requires_user_id, test_blank_user_id_is_rejected, test_path_traversal_is_rejected, test_unknown_user_raises_and_creates_no_directory, test_env_var_is_used
- class **TestReadOnly**: test_connection_rejects_writes
- class **TestFraming**: test_write_is_single_line_with_no_padding, test_read_skips_blank_lines_and_returns_none_at_eof
- class **TestProtocol**: test_initialize_carries_usage_guide, test_tools_list_matches_declarations, test_notification_gets_no_response, test_ping, test_unknown_method_is_error, test_tool_call_success, test_unknown_tool_flags_is_error, test_missing_arguments_key_is_tolerated, test_missing_db_is_reported_as_tool_error_not_crash
- functions: db_path

### `test_mcp_token_index.py` (119줄) — mcp_remote.token_index / scripts.mcp_token — 해시 저장, 폐기·만료, 상한, 사용자 검증.

- functions: env, test_issue_format_and_plaintext_not_stored, test_lookup_ok_and_malformed, test_revoke_is_immediate_and_user_scoped, test_expiry, test_active_cap_and_revoke_frees_slot, test_unknown_user_and_bad_input_rejected, test_lookup_fails_when_user_db_missing, test_touch_throttled, test_revoke_all, test_cli_issue_list_revoke

### `test_mcp_token_routes.py` (73줄) — 웹 토큰 발급 API — 세션 사용자 한정, 원문 1회 노출, 상한·폐기·감사.

- functions: client, test_issue_shows_plaintext_once_and_list_hides_it, test_label_required_and_bad_days, test_cap_returns_409, test_revoke_is_user_scoped_and_audited

### `test_method_recommend.py` (148줄) — 훈련 방식 AI 추천 — 후보 가드·검증 게이트·폴백·캐시·게이트·요청 스레드 비차단.

- functions: test_validate_ok_completes_ranking, test_validate_rejects, test_fallback_in_candidates, test_hash_stable_and_sensitive, env, test_generate_stores_then_cache_hit, test_input_change_invalidates_cache, test_no_consent_no_call_and_hidden, test_budget_or_queue_off_no_call, test_bad_ai_output_not_stored, test_warm_cooldown, test_build_input_and_view_on_real_db

### `test_metric_action_hint.py` (23줄) — 지표 행동 힌트(규칙) + ACWR 저부하·휴식기 밴드. 정적 힌트의 AI 다듬기(metric_note)는 폐지(ADR-059 2단계).

- functions: test_band_key_acwr_low_and_layoff, test_action_hint_layoff_text_differs_from_overload, test_action_hint_is_rule_only

### `test_metric_bands.py` (76줄) — tests/test_metric_bands.py — 등급 밴드 SSOT(src/metrics/bands.py).

- functions: test_tsb_conventional_bands, test_tsb_race_phase_overrides, test_tsb_band_ranges_expose_race_optimal_window, test_cirs_lower_is_better, test_decoupling_uses_absolute_value, test_unknown_or_missing_returns_none, test_utrs_bands_match_calculator_ranges, test_rri_bands, test_c1_new_bands, test_c1_hints_exist_for_new_bands

### `test_metric_browse_groups.py` (69줄) — tests/test_metric_browse_groups.py — 메트릭 브라우저 8의도 그룹 매핑·정렬 단위 테스트.

- functions: test_every_daily_slug_is_mapped, test_no_mapping_key_outside_daily, test_groups_are_known, test_unknown_slug_goes_to_other_detail, test_baseline_z_null_under_7_days, test_baseline_z_null_when_not_fresh, test_baseline_z_sd_zero_uses_floor, test_fresh_before_stale, test_caution_before_big_z_neutral, test_z_null_goes_last_among_same_status, test_tie_then_tier_then_registry, test_teroi_tpdi_exposed_in_ability_detail

### `test_metric_display.py` (21줄) — metric_display.action_hint — CRS 힌트의 신선도·BOOST hold 처리 (FRS F3).

- functions: test_crs_hint_by_level, test_crs_hint_omitted_when_not_assertive_or_no_level, test_crs_boost_hold_caps_level, test_non_crs_hint_by_status_only

### `test_metric_freshness.py` (196줄) — metric_freshness 단위 테스트 (ADR-050 F1).

- functions: test_missing_row, test_fresh, test_stale_by_age, test_one_day_old_is_still_fresh, test_partial_low_confidence_and_missing_inputs, test_metric_missing_makes_partial, test_rtti_modifier_never_stale_by_age, test_rtti_empty_wellness_used_is_partial, test_old_version_coverage_unknown, test_crs_fresh, test_crs_gate_unknown_when_signal_null, test_crs_upstream_worse_wins, test_assess_many_fixed_query_count, test_boost_hold_fresh_releases, test_boost_hold_missing_crs, test_boost_hold_stale, test_boost_hold_short_hrv_history, test_boost_hold_old_row_without_key_is_hold, test_boost_hold_text, test_spec_shape, test_hedge_evidence

### `test_metric_interpretation.py` (124줄) — 지표 해석 AI 다듬기 표면(metric_interpretation, ADR-059 2단계) — 규칙 기본값·캐시 적중/미스·해시 변경·익명화·폴백.

- functions: upsert_metric, queue, test_facts_connect_trend_other_metrics_race_and_plan, test_rule_text_is_default_without_cache, test_warm_hit_then_hash_change_falls_back, test_warm_rejects_invented_numbers_and_health_terms, test_no_consent_never_calls_queue, test_prompt_redacts_health_and_omits_race_name, test_activity_scope_has_no_interpretation, test_after_sync_hook_swallows_errors

### `test_metric_labels.py` (100줄) — metric_labels SSOT 일관성 + 지표가 이름 때문에 사라지지 않음 검증 (ADR-018).

- functions: test_keys_subset_of_registry, test_all_daily_metrics_registered, test_label_shape, test_no_duplicate_name_ko_within_category, test_core_terms_pinned, test_fallback_strips_parent_and_uses_name_last, test_every_registry_metric_has_displayable_name, test_first_batch_has_description_short, test_texts_within_40_chars, test_action_hint_keys_are_five_level_status, test_action_hint_picks_current_status_only, test_crs_hint_uses_gate_level_not_score_status, test_marathon_shape_label_and_new_texts

### `test_metric_naming.py` (59줄) — 메트릭 이름 충돌 방지 검증 테스트 (보강 #9).

- class **TestMetricNaming**: test_no_calculator_uses_activity_summary_column_name, test_no_duplicate_produces_across_calculators, test_all_produces_are_non_empty, test_all_names_are_unique

### `test_metric_priority.py` (100줄) — metric_priority.py 단위 테스트 — Phase 1 조건 7

- class **TestProviderPriority**: test_user_highest, test_garmin_before_strava, test_runpulse_ml_before_garmin, test_unknown_provider_low_priority
- class **TestResolvePrimary**: test_single_provider, test_multi_provider_garmin_wins, test_user_override_wins, test_resolve_for_scope
- functions: db

### `test_metric_registry.py` (74줄) — metric_registry.py 단위 테스트 — Phase 1 조건 5, 6

- class **TestMetricDefinitions**: test_metric_count_minimum, test_no_alias_collision, test_all_metrics_have_category, test_all_metrics_have_unit, test_categories_non_empty
- class **TestCanonicalize**: test_canonical_name_returns_itself, test_alias_resolves, test_unknown_returns_none_or_input, test_get_metric_returns_metric_def
- functions: test_definitions_split_modules_cover_registry_in_order

### `test_metric_unlock_service.py` (19줄) — 지표 해금 진행도 — 빈 DB 0일, 첫 러닝 기점 일수, 임계 도달 시 unlocked.

- functions: test_empty_db_all_locked, test_span_counts_from_first_run

### `test_metrics_basis_events.py` (43줄)

- functions: test_id_change_gives_one_event, test_no_change_and_missing_key_and_other_slug, test_load_json_tolerates_bad_input

### `test_metrics_browser_service.py` (316줄) — tests/test_metrics_browser_service.py — metrics_browser_service 단위 테스트.

- functions: conn, test_get_metrics_browser_structure, test_get_metrics_browser_no_empty_categories, test_get_metrics_browser_entry_fields, test_get_metrics_browser_auto_date, test_get_metric_trend_returns_data, test_get_metric_trend_unknown_returns_none, test_get_metric_trend_invalid_period_falls_back, test_sparkline_matches_batched_history_over_multiple_days, test_get_metric_trend_peak_and_change_pct, test_confidence_label_thresholds, test_change_and_baseline_helpers, test_browser_entries_have_meta, test_display_meta_dispatch, test_display_name_strips_parent_and_maps_core, test_label_registry_does_not_affect_which_metrics_are_listed, test_wellness_stored_metrics_are_listed, test_metric_without_value_on_base_date_uses_latest_in_window, test_metric_older_than_window_is_dropped, test_trend_reads_wellness_column, test_band_ranges_cover_axis_without_gaps, test_display_meta_min_span, test_race_events_filters_by_window, test_browser_groups_hide_components_and_sort, test_flat_kind_distinguishes_fixed_and_uncomputed, test_load_headline_is_none_on_empty_db, test_display_meta_description_and_action_hint, test_crs_level_reads_gate_level, test_trend_service_reexport_and_fields

### `test_metrics_changelog_events.py` (83줄)

- functions: test_direct_and_propagated_merge_into_one_event, test_propagation_only_reports_via, test_out_of_range_and_unrelated_metric_excluded, test_source_provider_series_excluded, test_new_calculator_has_no_marker, test_data_event_merged_with_changelog_reason, test_provider_switch_event_kept, test_caption_uses_changelog_reason_then_milestone_fallback, test_via_label_is_korean_not_slug, test_silent_version_bump_makes_no_marker_or_caption

### `test_metrics_explain.py` (270줄) — tests/test_metrics_explain.py — get_metric_explain() 분해 v2(explain=1) 테스트.

- class **TestUnsupportedSlug**: test_returns_none_for_slug_without_explainer, test_returns_none_for_no_data
- class **TestTSBExplain**: test_terms_have_ctl_and_atl_with_opposite_signs, test_formula_text_and_bands_present
- class **TestPMCExplain**: test_ctl_terms_have_prev_and_today_load, test_atl_alpha_is_one_seventh
- class **TestUTRSExplain**: test_terms_have_contribution_and_loss, test_contributions_sum_to_score, test_terms_have_trend_drill, test_sources_is_wellness_day
- class **TestCIRSExplain**: test_terms_have_contribution_no_loss, test_higher_is_better_false, test_terms_sorted_by_contribution_desc
- class **TestRRIExplain**: test_terms_use_factor_role_and_ratio, test_higher_is_better_true, test_sources_reference_component_metrics
- class **TestConclusion**: test_utrs_top_loss, test_cirs_top_contribution, test_rri_lowest_ratio, test_none_cases, test_explain_includes_conclusion_for_utrs
- class **TestPersonalText**: test_higher_lower_and_none
- functions: test_activity_scope_trimp_explain, test_activity_scope_unsupported_slug_and_missing_activity, test_prediction_explain_evidence_and_sources, test_prediction_explain_omits_missing_fields

### `test_metrics_explain_whatif.py` (33줄) — what-if(B-5) 순수 함수 테스트.

- functions: test_tsb_one_step_formula, test_utrs_only_tsb_term_changes, test_past_date_omitted

### `test_metrics_service.py` (145줄) — tests/test_metrics_service.py — get_metric_breakdown() 통합 테스트.

- class **TestGetMetricBreakdownNoneCase**: test_returns_none_for_unknown_slug, test_returns_none_for_no_data
- class **TestGetMetricBreakdownChildren**: test_ctl_has_ramp_rate_child, test_children_have_required_fields
- class **TestGetMetricBreakdownInputs**: test_rri_inputs_include_cirs, test_metric_without_calculator_has_empty_inputs
- class **TestGetMetricBreakdownStructure**: test_top_level_keys, test_utrs_children

### `test_metrics_version_events.py` (47줄)

- functions: test_mixed_versions_give_one_event, test_provider_switch_gives_one_event, test_single_version_and_no_data, test_recompute_note_present_and_absent

### `test_milestone_backfill.py` (80줄) — milestone_backfill — 기존 출처에서 마일스톤 재구성(날짜 규칙·멱등·dry-run 롤백) + 스크립트.

- functions: test_backfill_dates_and_idempotent, test_run_backfill_dry_run_rolls_back, test_script_main_dry_run_and_apply, test_replaced_goal_milestone_removed

### `test_milestone_hooks.py` (171줄) — milestone_events·milestone_hooks — 출처별 마일스톤 기록·병합·삭제 (ADR-057).

- functions: today, test_record_event_upsert_by_source_ref, test_record_event_unique_ignored_and_per_day, test_record_and_remove_swallow_errors, test_local_date_of_offset, test_dist_label_and_fmt, test_race_result_finish_dnf_and_remove, test_goal_set_change_merge_and_cancel, test_goal_supersede_keeps_previous, test_goal_with_race_registers_both, test_race_registered_update_cancel_restore, test_linked_race_update_records_goal_changed, test_replan_record_and_undo, test_illness_start_recovery_delete, test_travel_has_no_milestone_and_dismiss_removes, test_prune_orphans

### `test_milestone_query.py` (86줄) — milestone_query + GET /api/v1/library/milestones — 필터·커서·종류 수·상한 (ADR-057).

- functions: test_parse_helpers, test_list_pages_hidden_and_counts, test_diversify_per_type_cap, client, test_route_ok_and_validation, test_route_no_db

### `test_milestone_running.py` (82줄) — milestone_running — 최장거리·연속 훈련 주 탐지(날짜 = 사건일, 멱등, 러닝만).

- functions: test_longest_run_needs_history_min_km_and_margin, test_longest_run_skips_vehicle_pace, test_week_start_sunday, test_streak_tiers, test_streak_weeks_dates_and_reset, test_streak_not_before_week_end, test_no_runs, test_sync_detection_includes_running_and_prunes

### `test_milestone_service.py` (348줄) — tests/test_milestone_service.py — milestone_service 단위 테스트.

- class **TestDistanceThreshold**: test_100km_created_on_crossing, test_multiple_thresholds_crossed, test_no_duplicate_on_second_call
- class **TestPB**: test_pb_created_when_faster, test_pb_found_when_sync_window_missed_race_day, test_no_pb_when_slower, test_no_pb_for_first_race, test_pb_no_duplicate, test_pb_race_keyword_detection
- class **TestMetricRecompute**: test_recompute_milestone_created_on_version_change, test_no_recompute_below_threshold, test_no_recompute_for_non_allowlist_metric
- class **TestGetRecentMilestones**: test_returns_empty_when_no_milestones, test_returns_ordered_by_date_desc, test_limit_respected, test_date_range_filters, test_no_date_range_returns_all
- functions: test_recompute_kinds_are_stored_but_never_shown, test_v22_reclassifies_old_version_change_rows

### `test_mock_calcs.py` (127줄) — MockCalcContext를 활용한 calculator 단위 테스트 (보강 #5).

- class **TestTRIMPMock**: test_basic, test_no_hr, test_short_duration
- class **TestHRSSMock**: test_with_trimp, test_no_trimp
- class **TestEFMock**: test_basic, test_no_hr
- class **TestVDOTMock**: test_10k, test_non_running
- class **TestConfidenceBuilder**: test_all_available, test_partial_available, test_estimated_penalty, test_empty, test_mixed

### `test_mp_now_prediction.py` (44줄) — MP_now 출처 — r3 마라톤 예측 우선, 없으면 VDOT M (PLAN-ENGINE E4/X3).

- functions: test_falls_back_to_vdot_when_no_prediction, test_uses_latest_prediction_not_after_as_of, test_run_days_default_uses_median_when_no_rest_mask, test_finalize_rows_clears_rest_and_adds_mp_segment

### `test_narrative_cache.py` (165줄) — tests/test_narrative_cache.py — get_today_narrative() ai_cache 연동 테스트.

- class **TestNarrativeCacheHelpers**: test_cache_miss_returns_none, test_set_then_get_roundtrip, test_different_keys_do_not_collide, test_set_cache_failure_is_swallowed
- class **TestGetTodayNarrativeCache**: test_rule_fallback_not_cached, test_ai_result_is_cached, test_cache_hit_skips_ai_call, test_cache_hit_returns_cached_text, test_past_month_uses_correct_cache_key, test_stale_cache_on_new_activity_triggers_ai, test_cache_save_failure_does_not_raise
- class **TestFingerprintRecompute**: test_fingerprint_changes_on_ctl_recompute, test_fingerprint_ignores_other_metrics

### `test_narrative_warm.py` (47줄) — tests/test_narrative_warm.py — 내러티브 워밍 가드·반환값 검증.

- functions: test_no_consent_skips_llm, test_warmed_and_counts_call, test_rule_fallback_is_failed, test_exception_is_failed_and_no_cache_row, test_capped_after_daily_limit, test_fresh_cache_skips

### `test_new_user_db_autocreate.py` (34줄) — 신규 가입자: 인증된 /api/v1 요청에서 빈 DB 자동 생성, 그 외 경로·미인증은 생성 안 함.

- functions: client, test_api_request_creates_empty_db, test_non_api_path_does_not_create_db

### `test_ops_activity.py` (92줄) — 활동 신호(T2) — 10분 스로틀, 캘린더 피드 0 write, 복귀 시 poke, before_request 훅.

- class **Mono**: 없음
- functions: test_throttle_two_in_ten_minutes_one_write, test_empty_uid_ignored, test_return_after_week_pokes, test_store_failure_does_not_raise, test_should_record_excludes_calendar_feed, test_before_request_hook_records_and_skips_feed, test_module_touch_uses_default_store

### `test_ops_report.py` (42줄) — scripts/ops_report.py(T9) — 빈 DB·샘플 DB 리포트, 읽기 전용.

- functions: test_empty_report_when_no_db, test_sample_report, test_main_json

### `test_ops_store.py` (78줄) — OpsStore(T1) — 멱등 DDL, UPSERT, 14/90일 보존 경계, 사용자 삭제.

- functions: store, test_ddl_idempotent, test_ops_db_path_env, test_touch_activity_returns_previous, test_state_upsert_roundtrip, test_add_run_and_runs_since, test_usage_accumulates_user_and_global, test_purge_boundaries, test_delete_user_removes_all_rows

### `test_orchestrator.py` (115줄) — DoD #11: orchestrator.full_sync + sync_jobs 기록.

- class **TestFullSync**: test_no_clients_all_skipped, test_garmin_sync_records_job, test_multi_source_sync, test_dedup_runs_after_sync, test_sync_jobs_have_dates

### `test_outcome_store.py` (38줄) — P7-PRED-43: 매칭 → 세그먼트 이행률 저장.

- functions: test_structured_plan_gets_compliance, test_unstructured_plan_keeps_legacy_label

### `test_outcome_v2.py` (45줄) — P7-PRED-42: 계획↔실행 세그먼트 비교.

- functions: test_expand, test_full_on_target, test_five_of_six_sets, test_slow_and_short, test_fast, test_skipped_and_note

### `test_pace.py` (74줄) — pace 유틸리티 테스트.

- class **TestSecondsToPace**: test_even_minutes, test_with_seconds, test_single_digit_seconds, test_fast_pace
- class **TestPaceToSeconds**: test_even_minutes, test_with_seconds, test_roundtrip
- class **TestKmhToPace**: test_12kmh, test_10kmh, test_zero_raises
- class **TestPaceToKmh**: test_300sec, test_360sec, test_zero_raises
- class **TestFormatDuration**: test_under_hour, test_over_hour, test_zero, test_exact_hour

### `test_periodization.py` (130줄) — 목표 대회 역산 주기화.

- functions: test_last_week_is_race_week_and_taper_comes_last, test_ramp_is_capped_and_peak_week_is_not_recovery, test_long_run_progresses_then_tapers_off, test_taper_volume_falls_below_peak, test_short_or_invalid_inputs, test_v2_full_taper_is_two_weeks_with_d14_long, test_v2_three_week_taper_only_for_long_high_volume_plans, test_v1_unchanged_by_rules_version, test_v2_low_volume_ramp_never_exceeds_ten_percent, test_v2_long_progresses_from_capped_value, test_v2_d14_long_respects_shared_cap, test_schedule_for_goal_uses_goal_rules_version, test_build_schedule_max_week_km_caps_volume

### `test_personalize.py` (37줄)

- functions: test_is_comeback_boundaries, test_comeback_ceiling, test_next_level_ramp, test_start_long_km, test_schedule_comeback_ramps_faster_and_v1_unchanged

### `test_phase1_schema.py` (756줄) — Phase 1 스키마 & 기반 인프라 테스트.

- class **TestSchemaCreation**: test_all_pipeline_tables_exist, test_all_app_tables_exist, test_canonical_view_exists, test_schema_version, test_activity_summaries_column_count, test_distance_is_meters_not_km, test_metric_store_columns, test_daily_wellness_no_source_column
- class **TestConstraints**: test_activity_summaries_unique, test_metric_store_unique, test_metric_store_same_name_different_provider, test_daily_wellness_unique_date
- class **TestCanonicalView**: test_canonical_returns_one_per_group, test_canonical_prefers_garmin, test_canonical_intervals_second_priority
- class **TestMetricRegistry**: test_registry_size, test_canonicalize_garmin_alias, test_canonicalize_intervals_trimp, test_canonicalize_direct_name, test_canonicalize_unmapped, test_get_metric_exists, test_get_metric_not_exists, test_list_by_category, test_list_by_scope, test_all_categories_documented
- class **TestMetricPriority**: test_user_highest_priority, test_runpulse_ml_higher_than_formula, test_runpulse_higher_than_garmin, test_garmin_higher_than_strava, test_unknown_provider, test_resolve_primary_basic, test_user_override, test_resolve_for_scope
- class **TestDbHelpers**: test_upsert_payload_new, test_upsert_payload_unchanged, test_upsert_payload_changed, test_get_payload, test_upsert_activity, test_upsert_activity_update, test_upsert_metric_and_get_primary, test_upsert_metrics_batch, test_get_all_providers, test_get_metrics_by_category, test_upsert_daily_wellness_merge, test_get_db_status, test_get_activity_list
- class **TestMigration**: test_migrate_idempotent, test_create_tables_idempotent
- class **TestPerformance**: test_activity_list_under_200ms, test_metric_store_bulk_insert
- class **TestRealDbDefault**: test_existing_tables, test_migrate_creates_new_tables, test_existing_data_preserved, test_schema_version_updated
- class **TestRealDbUser**: test_has_real_data, test_migrate_preserves_data, test_migrate_adds_metric_store, test_source_payloads_exist, test_source_distribution, test_canonical_view_after_migrate, test_daily_wellness_has_data, test_db_summary

### `test_phase4_dod.py` (326줄) — Phase 4 DoD (Definition of Done) 검증 테스트 — 설계서 4-8 기준.

- class **TestDoD1**: test_19_calculators, test_calculator_names
- class **TestDoD2**: test_full_chain
- class **TestDoD3**: test_recompute_recent_no_error
- class **TestDoD4**: test_runpulse_provider_exists
- class **TestDoD5**: test_min_3_metrics_per_activity
- class **TestDoD6**: test_min_4_daily_metrics
- class **TestDoD7**: test_idempotent_recompute
- class **TestDoD8**: test_source_metrics_preserved
- class **TestDoD9**: test_utrs_confidence, test_cirs_confidence, test_fearp_confidence
- class **TestDoD10**: test_workout_type_json, test_rmr_json, test_tids_json

### `test_phase4_spec.py` (271줄) — Phase 4-6 설계서 테스트 계획 – 누락 케이스 구현

- class **TestTRIMPMissingDuration**: test_zero_duration_returns_empty, test_null_duration_returns_empty
- class **TestPMCBehavior**: test_ctl_increases_with_training, test_tsb_negative_after_hard_training, test_tsb_positive_after_rest
- class **TestUTRSPartialInputs**: test_partial_inputs_confidence_below_1
- class **TestCIRSScenarios**: test_high_acwr_produces_high_cirs, test_optimal_acwr_produces_low_cirs
- class **TestCircularDependency**: test_circular_dependency_does_not_crash

### `test_plan_adjustment_rows.py` (49줄) — plan_adjustment_rows: AUTO_SOURCES 가 v37 live 인덱스 CASE 식과 일치, to_dict signals, live_auto.

- functions: test_auto_sources_match_index_case_expression, test_two_live_auto_sources_conflict_and_manual_coexists, test_live_auto_and_to_dict_signals

### `test_plan_adjustment_service.py` (178줄) — plan_adjustment_service: 제안 upsert 멱등, 수락/되돌리기 전이, rev 충돌, stale.

- functions: test_ensure_proposal_idempotent_and_rev_bump, test_no_proposal_when_not_adjusted_or_future, test_accept_revert_flow, test_decline_state_and_no_new_proposal, test_conflicts, test_expired_and_list, test_create_user_adjustment_reduce_rest_and_replace, test_create_user_adjustment_errors, test_reduce_rules_cap_floor_quality, test_user_action_replaces_accepted_crs_and_uses_effective_plan, test_reduce_interval_reps_writes_structure, test_reduce_tempo_long_and_easy_replace

### `test_plan_advisory.py` (80줄) — plan_advisory — A1~A6 경고 계산·주 1회 발급·통증 제외.

- functions: conn, test_empty_db_returns_nothing, test_rest_streak_after_three_rest_days, test_pain_rows_are_not_counted, test_week_drop_and_acwr_low, test_q_dropped_twice, test_issue_once_per_week_and_skips_pain

### `test_plan_anchor.py` (61줄) — plan_anchor — anchor 이전 주 불변, 이후 주 새 시작 부하, 주 index 유지, 쓰기 없음(ADR-035 부록 R).

- functions: test_no_anchor_is_identical, test_applied_anchor_replaces_only_later_weeks, test_unapplied_and_out_of_range_ignored, test_extra_anchor_preview_writes_nothing

### `test_plan_backtest.py` (104줄)

- functions: test_rest_mask_leaves_requested_days, test_grid_size, test_cold_grid_scenario_passes_gates, test_v1_full_plan_fails_marathon_gates, test_deterministic, test_summarize_counts, test_history_scenarios_from_seeded_db, test_v1_output_snapshot_protects_existing_goals, test_v1_output_snapshot_full_and_cold, test_seed_grid_history_matches_start_load, test_engine_v2_grid_passes_gates

### `test_plan_backtest_replan.py` (15줄) — 재계획 백테스트(E7) — v1 계획 중간 anchor 에서 v2 로 전환한 꼬리가 하드 게이트를 통과한다.

- functions: test_replan_grid_skips_cold_and_short_tails, test_replan_tail_passes_hard_gates_sample

### `test_plan_constraints_tool.py` (36줄) — get_plan_constraints 도구 — 선호·게이트 한계값 반환.

- functions: test_registered_and_classified, test_no_goal_defaults, test_rows_to_weekplan_public

### `test_plan_create_atomic.py` (56줄) — POST /coach/plan 생성 — 단일 트랜잭션·이전 목표 미래 행 정리 (ADR-035 부록 R T6).

- functions: test_create_cancels_old_goal_and_clears_its_future_rows, test_failure_rolls_back_goal_and_plan, test_commit_false_defers_to_caller

### `test_plan_creation.py` (69줄) — 목표 대회 역산 계획 생성 — 시작·기간·볼륨 진행.

- functions: test_plan_start_monday, test_recent_load_reads_history, test_created_plan_follows_periodization_and_ends_on_race, test_shorter_plan_starts_in_future_and_week_index_is_zero_before_start

### `test_plan_draft.py` (138줄) — AI 플랜 초안 — 검증 게이트·캐시·적용 (V2-AI-CLAUDE-QUEUE E5-c).

- functions: test_validate_gates, test_validate_merges_and_keeps_fixed_fields, test_validate_bad_format, conn, test_generate_ready_then_cached, test_generate_failure_records_reason, test_generate_retries_with_reason, test_apply_draft_passes_override, test_apply_without_draft, test_check_week_ignores_baseline_violations, test_method_long_cap_gate, test_method_info_and_input_hash

### `test_plan_gates.py` (145줄)

- functions: wk, test_g1, test_g2a_boundary_uses_recorded_ctx, test_g2a_flags_ctx_mismatch, test_g2b_envelope_boundary, test_g9_floor_boundary, test_g9_no_long_week_and_taper_exempt, test_f6_long_step, test_g3, test_g4, test_g5, test_g6_boundary, test_g6_week1_cold_exception, test_g7, test_g8, test_soft_gates

### `test_plan_ingest.py` (127줄) — 외부 계획 인제스트(P7-PRED-44) — Garmin 실측 응답 형태(2026-09-26) 기반 파서·저장·이행률.

- class **FakeClient**: get_workout_by_id
- functions: test_parse_garmin_workout_structure_and_unknown_step_skipped, test_parse_adaptive_task_and_rest_day, test_parse_intervals_event_real_shapes, test_ingest_intervals_links_paired_activity, test_store_planned_upsert_keeps_runpulse_rows, test_ingest_garmin_executed_links_by_workout_id_and_skips_deleted

### `test_plan_ladder.py` (66줄) — 품질 사다리 연결(E8) — 단계→처방 구조, 라벨 이력→단계(멱등), 거리에 안 맞으면 v1 유지.

- functions: test_interval_step_changes_structure, test_too_short_row_keeps_v1, test_tempo_reps_and_continuous, test_long_mp_ladder_caps_phase_value, test_recompute_up_and_idempotent_and_down

### `test_plan_load.py` (63줄) — plan_load: 세션 부하, 이지 u 중앙값, load_delta (주 부하 변화율·ACWR).

- functions: test_session_load_and_u, test_load_delta_rest_lowers_week_and_acwr, test_load_delta_none_without_history_or_other_week

### `test_plan_match_rules.py` (223줄) — A1/A2: 대회일 기준 계획 기간·단계, 매칭 배타·호환 규칙, 결과 라벨, 연속 러닝 이행률.

- functions: test_plan_weeks_until_race_counts_both_ends, test_weeks_to_race_is_relative_to_as_of, test_phase_differs_by_week_and_race_week_is_built, test_apply_race_week_rests_after_race, test_create_plan_is_clamped_to_race_week, test_templates_are_capped_by_race_date, test_pick_activity_skips_claimed_and_incompatible, test_classify_outcome_prioritises_distance, test_matcher_does_not_steal_activity_claimed_by_external_plan, test_matcher_partial_run_is_linked_but_not_completed, test_continuous_plan_outcome_uses_duration, test_continuous_garmin_plan_is_not_marked_skipped_when_executed, test_rematch_resets_wrong_completion_and_replan_trims_after_race, test_taper_wins_over_recovery_week, test_plan_structure_for_each_workout_type, test_easy_run_too_fast_is_modified_not_on_target, test_matcher_rejects_hard_session_for_easy_plan_and_uses_set_analysis, test_adjustment_skips_day_already_executed, test_matcher_uses_accepted_adjustment_for_rest_and_distance_gate

### `test_plan_methods_draft.py` (59줄) — 생성 화면 훈련 방식 — 목표 없는 후보·추천(/coach/plan/methods/draft)과 plan_method 생성 반영.

- functions: db, test_draft_candidates_by_distance_and_days, test_draft_requires_distance, test_create_plan_sets_method_and_guards

### `test_plan_methods_external.py` (93줄) — 외부 방식 7종 adjust — 후보 가드·요일 역할·총량·롱런 상한·테이퍼 무변경·finalize 불변식.

- functions: test_candidate_guards, test_invariants, test_taper_unchanged_except_first_run3, test_total_kept_for_slot_methods, test_higdon_all_easy_and_long_cap, test_hansons_long_cap_and_three_sos, test_first_run3_three_runs_only, test_marathon_specific_mp_long_in_peak, test_threshold_base_phase_single_quality

### `test_plan_methods_gundalf.py` (115줄) — 건달프 서브3 방식 adjust — 요일 역할·주간 총량·롱런 상한·테이너 무변경.

- functions: test_registered_full_only_and_run_day_guard, test_weekday_roles_and_total_kept, test_saturday_alternates_by_week_parity, test_saturday_capped_at_half_of_week_when_low_volume, test_taper_unchanged_and_missing_run_day_dropped, test_10k_registered_and_guard, test_targets_initial_and_independent_success_failure, test_10k_never_faster_than_5k_plus_gap, test_10k_week_layout_and_long_cap

### `test_plan_methods_registry.py` (118줄) — 훈련 방식 레지스트리 + 스키마 v51 마이그레이션.

- functions: test_v51_adds_columns_idempotent_and_backfills_default, test_v51_no_tables_is_noop, test_get_method_fallback, test_effective_method_reads_goal_and_tolerates_missing_column, test_candidates_guard_never_empty, alt_method, test_balanced_unchanged_and_hook_applies, test_replan_method_change_keeps_past_and_undo, test_replan_rejects_unknown_method_and_state

### `test_plan_move.py` (101줄) — plan_move: M1~M10 검증, 오버레이(이동·맞교환), 쌍 되돌리기, 이동 후 줄이기.

- functions: test_move_to_empty_day_and_overlay, test_swap_with_easy_and_pair_revert_from_either_row, test_reduce_after_move_uses_overlay_date, test_validation_codes, test_cross_week_taper_and_done, test_already_moved_and_not_found

### `test_plan_overlay.py` (46줄) — plan_overlay: accepted 조정만 읽기 시점에 적용, 원본 불변, 지문 불일치는 stale.

- functions: test_only_accepted_listed, test_apply_overrides_and_keeps_original, test_fingerprint_mismatch_is_stale, test_move_applies_and_unadjusted_untouched

### `test_plan_overview.py` (73줄) — R3 — 플랜 주간 개요(PLN-1/5/7) 서비스·API.

- functions: conn, test_unknown_goal_returns_none, test_totals_equal_planned_workouts_aggregate, test_partial_first_week_carries_start_date, test_future_weeks_have_no_actuals, test_cumulative_basis_labels, test_rematch_goal_matches_past_activity, test_rematch_goal_swallows_errors

### `test_plan_pain.py` (56줄) — plan_pain — 단계별 op 강제, 직전 2일 제안 우선, 반복 통증 알림.

- functions: conn, test_resolve_levels, test_proposal_priority_within_two_days, test_mild_has_no_proposal_and_repeat

### `test_plan_r2.py` (171줄) — R2 — 활성 플랜 교체 확인(409)·스냅샷 복원·adj_accepted 동기화·부분 주·goal 소유 조회.

- functions: conn, test_check_active_expectation, test_create_requires_confirm_then_replaces, test_restore_swaps_active_and_rows, test_restore_rejects_active_and_missing, test_sync_adj_flag, test_goal_filter_excludes_other_planner_rows, test_trim_first_week_wednesday, test_trim_first_week_sunday_single_day, test_trim_full_week_untouched, test_trim_avoids_same_type_already_run, test_classes_run_between_empty, test_planner_insert_guard, test_default_read_excludes_inactive_goal_planner_rows

### `test_plan_readiness.py` (69줄) — 준비 볼륨·경고(DESIGN-U16-LONGRUN §5.2-5)와 콜드 피크 목표(§5.2 L5 후속).

- functions: test_ready_and_cold_peak_km_by_distance, test_readiness_warning_ramp_message, test_readiness_warning_none_when_reached_or_empty, test_readiness_warning_days_cap_message, test_cold_v2_peak_aims_at_ready_volume_with_ramp_kept, test_plan_warnings_cold_full_short_plan, test_plan_warnings_uses_reported_load

### `test_plan_replace.py` (70줄) — plan_replace.replace_range — 보호 행 보존·proposed 조정 정리·외부 항목 보고.

- functions: conn, test_replaces_unprotected_and_keeps_outside_range, test_protected_rows_survive_and_block_same_date, test_proposed_adjustment_removed_with_row_and_external_reported, test_manual_rows_untouched_and_no_commit

### `test_plan_replan_service.py` (169줄) — plan_replan_service — preview 쓰기 없음, apply 보호 행 보존, undo 조건(ADR-035 부록 R).

- functions: c, test_preview_writes_nothing, test_apply_conflict_and_errors, test_apply_protects_history_and_keeps_past, test_undo_restores_and_locks, test_undo_locked_after_start_or_new_history, test_last_undoable, future, test_replan_anchor_is_plan_start_when_plan_not_started, test_preview_future_plan_does_not_add_pre_plan_week, test_apply_future_plan_rejects_next_monday_anchor, test_preview_holds_write_lock_so_concurrent_commit_cannot_break_it

### `test_plan_replan_start.py` (157줄) — 재계획 시작점 근거 — 상태 A/B/C/D 출처·basis, 롱런 미입력 시 이력값 저장 (DESIGN-PLAN-A6-REPLAN-UI §11).

- functions: c, test_state_a_low_input_is_honored, test_state_b_floor, test_state_c_gap_uses_avg16_or_user, test_state_d_new_user_default, test_blank_long_stores_history_long_and_real_source, test_real_source_stored_and_loaded, test_history_anchor_tail_not_raised_by_cold_peak, test_weekly_km_has_long_km, test_pending_blocks_second_replan_until_undone, test_history_on_new_rows_hides_undo_and_allows_replan, test_entry_state_rules, test_upgrade_gate_and_version_stored, test_structure_diff_counts

### `test_plan_service.py` (214줄) — tests/test_plan_service.py — plan_service 단위 테스트.

- functions: conn, test_get_active_plan_no_goal_returns_none, test_get_active_plan_returns_structure, test_get_active_plan_by_goal_id, test_get_active_plan_by_invalid_goal_id_returns_none, test_compliance_pct_with_mixed_workouts, test_compliance_pct_ignores_prior_goal_leftovers, test_week_index_ignores_prior_goal_leftovers, test_get_todays_adjustment_no_plan_returns_none, test_get_todays_adjustment_with_plan, test_get_session_detail_existing_date, test_get_session_detail_missing_date_returns_none, test_get_session_detail_invalid_goal_id_returns_none, test_get_session_note_empty, test_save_session_note_and_retrieve, test_save_session_note_upsert, test_active_plan_next_session_skips_done_and_superseded

### `test_plan_snapshot_restore.py` (57줄) — PLN-43 — 교체 시 스냅샷 저장, 복원 시 write_planner_rows 로 goal_id 와 함께 재삽입, 복원 후보 목록.

- functions: test_replace_stores_snapshot_and_restore_reinserts_with_goal_id, test_list_restorable_skips_empty_and_bad_json

### `test_plan_template_service.py` (168줄) — tests/test_plan_template_service.py — get_static_plan_templates + create_plan_from_template 단위 테스트.

- functions: conn, test_templates_with_target_time_sec, test_templates_completion_with_vdot, test_templates_completion_no_vdot, test_templates_dedup_weeks, test_templates_risk_level_mapping, test_create_plan_inserts_goal, test_create_plan_fills_planned_workouts, test_create_plan_no_race_date, test_create_plan_custom_name, test_create_plan_respects_weeks_not_race_date, test_create_plan_keeps_existing_training_prefs, test_ensure_prefs_creates_default_row_once

### `test_planner_as_of.py` (20줄)

- functions: test_as_of_passthrough_and_default

### `test_planner_config_as_of.py` (37줄) — planner_config 조회 헬퍼의 as_of 시점 고정(U16a).

- functions: test_default_reads_latest, test_as_of_cuts_future_values, test_as_of_before_data_is_empty

### `test_planner_insert_guard.py` (26줄) — planned_workouts INSERT 는 planner_store·replan undo 등 허용 모듈에서만 한다(goal_id 필수 불변식, S4-17/18).

- functions: test_planned_workouts_inserts_only_in_allowed_modules

### `test_planner_schedule_cold.py` (79줄) — v2 콜드스타트 시작 부하(DESIGN-U16-LONGRUN §5.2).

- functions: test_cold_start_km_sources, test_cold_start_km_week1_limited_by_history, test_recent_avg_km, test_start_load_cold_only_for_v2, test_schedule_for_goal_cold_v2_not_empty_v1_empty, test_start_load_uses_reported_load_only_when_cold, test_week_cap_km_v2_only, test_long_pace_uses_profile_threshold_without_vdot, test_cold_start_km_user_below_prev4_is_honored

### `test_planner_v2.py` (126줄) — planner_v2 후처리 단위 테스트(순수 함수).

- functions: test_rebalance_trims_easy_then_long, test_rebalance_grow_never_drops_km, test_rebalance_grows_easy, test_shakeout_sets_eve_row, test_shakeout_fits_low_volume_race_week, test_note_cold_start_adds_source_to_rationale, test_mp_session_retypes_longest_quality, test_race_week_adds_mp_session, test_apply_v2_full_build_has_mp_and_no_input_mutation, test_apply_v2_half_has_no_mp, test_apply_v2_low_volume_week_has_no_long, test_apply_v2_full_build_low_budget_mp_inside_long, test_apply_v2_preserves_weekly_total, test_apply_for_goal_without_target_returns_rows

### `test_pmc.py` (82줄) — PMC (Performance Management Chart) 단위 테스트 — 설계서 4-6.

- class **TestPMC**: test_produces_four_metrics, test_ctl_increases_with_training, test_tsb_negative_after_hard_training, test_no_data, test_ramp_rate_has_parent_metric_name_ctl

### `test_pmc_intraday.py` (90줄) — PMC 오늘 부분일 처리 + 오늘 메트릭 지연 갱신 테스트.

- functions: test_elapsed_day_fraction, test_today_rest_decay_is_prorated, test_today_actual_load_counts_fully, test_refresh_today_if_stale

### `test_pmc_trimp_v2.py` (62줄) — tests/test_pmc_trimp_v2.py — 부하 모델 재기준화(DECISIONS [P7-UX-REVIEW-0928] D1·D2) 회귀 테스트.

- functions: test_rest_day_decays_ctl_by_one_over_tau, test_long_window_reaches_steady_state, test_no_load_returns_empty, test_trimp_banister_coefficients

### `test_pred_backtest.py` (19줄) — P7-PRED-62: 수용 백테스트 스크립트 — 대회 없음이면 n=0.

- functions: test_no_races

### `test_pred_schema_v20.py` (46줄) — P7-PRED-11: 스키마 v20 컬럼·race_results·session_outcomes 유일 제약.

- functions: test_v20_columns_exist_after_create, test_ensure_v20_idempotent, test_migrate_from_19_adds_columns, test_session_outcomes_unique_planned_id

### `test_prediction_compare.py` (77줄) — P7-PRED-71: 3경로 비교 서비스.

- functions: test_three_rows_and_notes, test_fresh_garmin_keeps_gap_note, test_missing_paths, test_race_hub_includes_compare, test_profile_reads_latest, test_shadow_candidates_only_when_present

### `test_prediction_core.py` (72줄)

- functions: test_vdot_roundtrip, test_temp, test_anchor_decay, test_best_block, test_combine, test_k_personal, test_convert_equals_daniels_at_k0, test_marathon, test_confidence_and_range, test_hr_profile, test_weather

### `test_prediction_core_r4.py` (84줄) — P7-PRED-20·22: Daniels 공식·강도 역산, 칼만 결합, 예측 코어(r4).

- functions: test_daniels_formula_and_zones, test_set_zone_and_equivalent_minutes, test_temp, test_k_personal_disjoint_pairs, test_distance_extrapolation, test_quality_multiplier, test_kalman_weights_and_add, test_summary_and_marathon, test_hr_profile_and_weather_helpers, test_kalman_low_mult_weakens_low_observations

### `test_prediction_facts.py` (68줄) — 레이스 예측 설명 근거(prediction_facts, ADR-059 D18) — 지표 해석 표면 facts 보강·검증·익명화.

- functions: test_prediction_facts_range_confidence_limiting_gap, test_prediction_wording_validates_against_evidence, test_non_prediction_slug_has_no_prediction_facts, test_confidence_label_matches_frontend, test_prediction_rule_fallback_when_no_other_rule

### `test_prediction_signals.py` (36줄) — P7-PRED-22: 예측 신호(순수).

- functions: test_allout_rules, test_tanda_inputs, test_spread_pct

### `test_prediction_signals_r4.py` (55줄) — P7-PRED-22: 예측 관측 생성(순수, r4).

- functions: test_allout_rules, test_set_observation_device_free, test_observations_and_inputs

### `test_prediction_snapshot.py` (64줄) — P7-PRED-63: 예측 스냅샷 기록·중복 억제·대회 전향 평가·요약.

- functions: test_record_only_today_and_dedupe, test_garmin_uses_recent_value_only, test_evaluate_on_confirm, test_not_allout_not_evaluated

### `test_profile_service.py` (177줄) — profile_service — 자체 추정/기기/직접 입력 병합과 사용값 결정, PATCH 검증.

- functions: conn, test_rows_merge_self_and_device, test_manual_override_wins_and_choice_respected, test_choice_without_value_falls_back, test_legacy_keys_read_as_manual, test_validate_changes, test_apply_changes_sets_and_clears, test_profile_api_roundtrip, test_preview_zones_and_affected, test_before_after_status, test_job_routes, test_planner_paces_use_profile_threshold, test_vdot_slug_reads_race_pred_vdot, test_vdot_group_has_no_deprecated_vdot_adj

### `test_progression.py` (37줄) — U16l: 품질 사다리 순수 함수·v29 테이블·저장 서비스.

- functions: test_next_step_up_hold_down_and_clamp, test_prescription_shapes, test_service_persists_and_migration_idempotent

### `test_provider_claude_queue.py` (131줄) — claude_queue 어댑터·배치 다듬기·내러티브 큐 경로 (V2-AI-CLAUDE-QUEUE E2).

- functions: test_db_path_and_uid, test_available_false_on_error, test_complete_maps_failures, test_complete_ok_and_unavailable, conn, test_parse_batch, test_polish_batch_validates_each, test_polish_batch_falls_back_when_queue_fails, test_polish_skips_queue_when_unavailable, test_polish_in_background, test_validate_narrative, test_narrative_via_queue, test_warm_allows_queue_but_request_path_does_not

### `test_provider_common.py` (152줄) — provider 오류 구조화(30-coach-chat design §6.2) — HTTP 상태→reason 매핑, 모델 ID 설정화, 타임아웃.

- class **_Resp**: json
- functions: test_status_maps_to_reason, test_429_is_rate_limit_error, test_timeout_maps_to_timeout, test_no_key_and_empty_response, test_success_uses_config_model_only, test_deadline_exhausted_raises_timeout, test_legacy_call_keeps_string_contract, test_tool_loop_executes_tool_then_answers, test_complete_counts_tool_calls_in_stats, test_tool_calls_capped_per_request, test_tool_names_recorded_for_evidence, test_engine_info_exposes_unique_tools_of_answering_provider

### `test_provider_comparison_service.py` (301줄) — tests/test_provider_comparison_service.py — provider_comparison_service 단위 테스트.

- functions: two_source_conn, solo_conn, test_unknown_activity_returns_none, test_solo_activity_returns_single_provider, test_two_source_returns_loaded, test_avg_hr_raw_metric_present, test_avg_hr_no_discrepancy, test_discrepancy_warning_triggered, test_preferred_provider_uses_primary_source, test_runpulse_only_metric_gets_runpulse_always, test_semantic_training_load_flattened_to_one_row, test_missing_provider_cell_available_false, test_all_none_raw_column_skipped, test_runpulse_value_only_from_canonical_row, test_related_group_has_no_discrepancy, test_training_load_row_marked_scale_and_includes_intervals

### `test_provider_diff.py` (30줄) — tests/test_provider_diff.py — 소스 비교 항목별 임계·정규화(UX 리뷰 20 F-DATA-03).

- functions: test_small_elevation_gap_is_not_significant, test_temperature_uses_absolute_threshold, test_duration_one_percent, test_single_leg_cadence_normalized, test_different_quantities_not_compared

### `test_provider_matrix_service.py` (146줄) — tests/test_provider_matrix_service.py — S6 소스 비교 매트릭스/쌍 서비스 단위 테스트.

- functions: test_empty_db_no_data, test_scale_row_has_ratio_and_no_warning, test_fewer_than_three_pairs_insufficient, test_non_running_excluded, test_summarize_same_threshold, test_cell_summary_stale, test_pairs_outlier_and_unknown_group, test_row_definitions_sane

### `test_provider_status.py` (154줄) — provider_status_service.get_provider_status() 단위 테스트.

- functions: test_empty_db_returns_four_providers, test_empty_db_has_data_false, test_garmin_activity_sets_has_data, test_activity_count_aggregates_correctly, test_last_new_data_at_from_source_payloads, test_last_new_data_at_none_when_no_payload, test_provider_order_fixed, test_unknown_source_not_in_result, test_payload_only_provider_has_data, api_client, test_api_providers_status_returns_four, test_api_providers_status_counts_activity

### `test_provider_status_service.py` (112줄) — tests/test_provider_status_service.py — get_provider_coverage 단위 테스트.

- functions: coverage_conn, test_months_range, test_garmin_counts, test_strava_counts, test_intervals_runalyze_all_zero, test_providers_length_always_four, test_months_first, test_empty_db_returns_all_zeros, test_enabled_sources_default_and_filter, test_coverage_marks_disabled_sources, test_start_basic_sync_skips_disabled, test_set_sync_source_toggles_and_keeps_order

### `test_prune_stale_crs.py` (36줄) — scripts/prune_stale_crs: 첫 활동일 이전 구버전 crs 행만 삭제.

- functions: test_dry_run_keeps_rows, test_apply_deletes_only_stale, test_no_activities_deletes_nothing

### `test_query_indexes.py` (17줄) — S4-88 — 실계정 응답시간 병목 쿼리가 인덱스를 타는지(동기화 상태·프로필 최신 값).

- functions: test_sync_state_payload_max_uses_covering_index, test_profile_latest_metric_uses_name_scope_index

### `test_race_calendar_service.py` (205줄) — RC-a: race_calendar 서비스·상태 전이·목표 동기화.

- functions: test_add_defaults_and_duplicate, test_add_second_a_conflicts, test_past_date_allowed, test_lazy_done_and_zones, test_needs_review_zone, test_update_applied_goes_stale_and_editable_whitelist, test_update_not_found, test_cancel_saves_prev_and_blocks_goal_race, test_restore_future_restores_prev_values, test_restore_past_needs_confirm, test_restore_non_cancelled_409, test_restore_a_conflict_demote, test_restore_over_goal_race_requires_goal_link, test_restore_goal_link_wrong_target, test_restore_reapply_unavailable_becomes_stale, test_reopen, test_create_goal_with_race_demotes_old_a_and_syncs_cache, test_add_goal_compat_creates_linked_race, test_add_goal_without_date_has_no_race_then_attach, test_update_goal_delegates_to_race, test_push_cache_rc21_exception_keeps_null_date, test_demote_a_blocked_for_goal_race, test_check_invariants_detects_drift

### `test_race_effort.py` (39줄) — P7-PRED-22(r4 보강): 거리·지속시간별 전력 판정 — 이 러너 대회 값으로 검증(REVIEW-09 §10).

- functions: test_runner_races, test_expected_ratio_monotone_and_t0, test_point_in_time_hrmax_and_proxy

### `test_race_hub_service.py` (294줄) — tests/test_race_hub_service.py — race_hub_service 단위 테스트.

- functions: conn, test_bucket_marathon, test_bucket_marathon_near, test_bucket_half, test_bucket_half_near, test_bucket_10k, test_bucket_5k, test_bucket_none_out_of_range, test_bucket_none_input, test_no_goal_all_none, test_past_goal_only_returns_none, test_nearest_future_goal_selected, test_days_left_and_weeks_left, test_prediction_value_and_gap, test_prediction_history_ascending, test_prediction_history_90d_window, test_no_bucket_no_prediction, test_no_target_gap_is_none, test_form_with_ctl_tsb, test_form_no_metrics_both_none, test_hub_includes_projection_key, test_form_band_boundaries, test_race_briefing_none_without_goal_or_tsb, test_race_briefing_phases, test_today_briefing_uses_race_context, test_race_briefing_freshness_hedge

### `test_race_plan_link.py` (98줄) — race_plan_link (RC-b) — 배치 적용·되돌리기·재적용·보호 행·신호 창.

- functions: test_windows_distance_based_and_bc_rounded_up, test_apply_and_undo_roundtrip, test_protected_rows_untouched, test_no_plan_gives_zero_rows, test_cancel_undoes_applied, test_restore_reapplies_batch, test_live_proposed_auto_is_replaced_accepted_is_skipped, test_needs_review_excluded_from_signal

### `test_race_projection_service.py` (81줄) — tests/test_race_projection_service.py — 레이스 아침 폼 예측.

- functions: test_taper_factor_bands, test_none_without_ctl_atl, test_none_when_race_past_today_or_too_far, test_taper_gives_higher_tsb_than_keep, test_zero_load_decays_toward_positive_tsb, test_scenarios_have_ctl_change_pct

### `test_race_result_service.py` (48줄) — P7-PRED-53: 대회 확인 서비스.

- functions: test_confirm_update_remove, test_validation, test_candidates, test_candidates_why_and_distance_mismatch

### `test_rate_limiter.py` (52줄) — RateLimiter 단위 테스트.

- class **TestRateLimitPolicy**: test_four_sources_defined, test_garmin_conservative, test_strava_window
- class **TestRateLimiter**: test_call_count, test_handle_rate_limit_retry, test_429_reset_on_success, test_should_stop_daily, test_unknown_source_default

### `test_raw_payload.py` (209줄) — source_payloads 저장/병합 유틸리티 테스트 (v0.3 스키마).

- class **TestStoreRawPayload**: test_insert_new, test_second_call_replaces_payload, test_update_replaces_when_changed, test_activity_id_set_on_insert, test_activity_id_coalesce_on_update, test_activity_id_updated_when_provided, test_empty_payload_skipped, test_none_payload_skipped, test_different_sources_same_entity_id, test_graceful_on_missing_table, test_fetched_at_present_after_update
- class **TestFillNullColumns**: test_fills_null_hr, test_does_not_overwrite_existing_value, test_multiple_columns, test_none_values_skipped, test_returns_activity_id, test_returns_none_if_not_found, test_partial_override
- functions: conn

### `test_raw_store.py` (48줄) — raw_store 단위 테스트.

- class **TestUpsertRawPayload**: test_new_payload_returns_true, test_same_payload_returns_false, test_changed_payload_returns_true, test_row_count
- class **TestUpdateRawActivityId**: test_sets_activity_id

### `test_readiness.py` (254줄) — src/training/readiness.py 단위 테스트.

- class **TestVdotFormulas**: test_vdot_from_5k_known, test_vdot_from_marathon_known, test_vdot_from_race_invalid, test_vdot_to_time_roundtrip, test_vdot_to_time_invalid, test_vdot_to_time_higher_vdot_faster
- class **TestDistanceRules**: test_taper_5k, test_taper_10k, test_taper_half, test_taper_full, test_recommended_5k, test_recommended_full, test_recommended_half
- class **TestPhaseForWeek**: test_last_week_is_taper, test_second_to_last_is_taper_too, test_first_week_is_base, test_mid_week_is_build, test_late_week_is_peak
- class **TestRecommendWeeklyKm**: test_base_lower_than_build, test_taper_lowest, test_recovery_week_lower, test_higher_vdot_higher_km, test_returns_positive
- class **TestAnalyzeReadiness**: test_no_vdot_returns_zero_pct, test_easy_goal_high_pct, test_hard_goal_lower_pct, test_moderate_goal_reasonable_pct, test_below_min_weeks_capped, test_recommended_weeks_structure, test_projected_times_make_sense, test_status_summary_not_empty, test_weekly_vdot_gain_positive
- functions: empty_conn, populated_conn

### `test_rec.py` (94줄)

- class **TestREC**: test_with_data, test_no_ef, test_category
- class **TestRECPercentile**: test_recent_best_is_high

### `test_recompute_all_range.py` (38줄) — P7-PRED-87: recompute_all 이 재계산 범위 밖 이력을 지우지 않는다.

- functions: test_clear_range_keeps_history, test_recompute_all_default_spans_all_history, test_recompute_all_commits_results

### `test_reextract.py` (70줄) — P7-PRED-13: 제자리 재추출 — id 유지, 랩 GAP·스트림 경과시간 채움.

- functions: test_reextract_keeps_ids_and_fills_fields, test_activity_metrics_reextracted, test_dry_run_writes_nothing, test_orphan_guard_blocks_destructive_reprocess

### `test_reference_day.py` (47줄) — reference_today: 최근 활동 오프셋 기반 '오늘' 판정 (TZ T5).

- functions: test_activity_tz_crosses_date, test_falls_back_to_older_activity, test_strava_csv_offset, test_server_local_fallback

### `test_relative_effort.py` (116줄)

- class **TestRelativeEffort**: test_from_avg_hr, test_high_intensity, test_low_intensity, test_no_hr, test_confidence_from_avg_hr, test_category
- class **TestRelativeEffortMock**: test_basic_mock, test_no_hr_mock

### `test_reprocess.py` (307줄) — DoD #4 (reprocess): Layer 0 → Layer 1/2 재구축 테스트.

- class **TestReprocessActivity**: test_rebuilds_from_raw, test_metrics_rebuilt, test_primary_resolved, test_preserves_raw, test_clears_derived_only, test_no_clear_accumulates
- class **TestReprocessWellness**: test_wellness_rebuilt, test_sleep_columns_rebuilt, test_garmin_reprocess_corrects_stale_partial_day_row, test_wellness_metrics_rebuilt
- class **TestReprocessSourceFilter**: test_source_filter
- class **TestReprocessDedup**: test_dedup_runs
- class **TestReprocessKeepsUserRefs**: test_feedback_and_shoe_follow_new_activity_id

### `test_request_guard.py` (349줄) — tests/test_request_guard.py — Origin 관문·봉투 403·쿠키 속성 (SRV 2.1, ADR-048 4단계).

- functions: env, enforce, client, test_same_origin_accepts_public_base, test_origin_case_and_default_port_forms, test_forged_origin_rejected, test_null_origin_rejected, test_lookalike_origin_rejected, test_referer_fallback_when_origin_absent, test_origin_wins_over_referer, test_both_missing_rejected, test_garbage_referer_rejected, test_get_is_never_checked, test_all_state_changing_methods_checked, test_dev_origins_only_outside_production, test_default_port_and_case_normalized_accepted, test_malformed_or_deceptive_origins_rejected, test_empty_origin_does_not_fall_back_to_referer, test_public_base_url_with_path_and_default_port_is_normalized, test_invalid_public_base_url_warns_and_rejects, test_base_url_fallback_is_request_root, test_exempt_paths_pass_without_origin, test_context_episodes_is_not_exempt, test_exempt_matching_is_boundary_safe, test_envelope_paths_get_json_403, test_other_paths_get_text_403, test_observe_is_default_and_passes_through_with_log, test_log_strips_referer_query_and_fragment_and_limits_length, test_log_limits_origin_length, test_observe_logs_missing_origin_and_referer, test_no_log_for_valid_exempt_or_get, test_enforce_also_logs, test_mode_parsing_falls_back_to_observe, test_unknown_mode_is_logged, test_production_without_public_base_url_warns, test_session_cookie_config_per_app_env, test_create_app_default_mode_is_observe, test_set_cookie_header_attributes, test_create_app_registers_guard_and_enforces, test_context_episodes_forged_origin_gets_envelope_403

### `test_response_policy.py` (263줄) — response_policy — 공통 보안 헤더·표면별 CSP (S3 8단계, E-01, ADR-049).

- functions: test_classify_surface, test_no_v1_surface, test_csp_api_and_feed_strictest, test_csp_v2_has_hash_and_required_directives, test_csp_default_surface_ignores_hashes, test_csp_v2_without_hashes_has_plain_self, test_csp_drops_non_hash_tokens, test_csp_unknown_surface_raises, test_common_headers_content, test_common_headers_returns_copy, test_mode_default_and_values, test_mode_unknown_falls_back_to_report_only, test_csp_header_for, app, client, test_all_surfaces_get_common_headers, test_404_and_errors_also_covered, test_v2_report_only_with_hash_from_index, test_v2_enforce_switches_header, test_default_surface_follows_mode_and_has_no_hash, test_api_feed_always_enforced_strict, test_route_headers_preserved, test_route_set_csp_and_xfo_not_overwritten, test_missing_index_html_gives_plain_self, test_apply_policy_direct, test_real_app_surfaces, test_real_app_v2_asset_keeps_cache_control

### `test_rmr.py` (48줄) — RMR Calculator 단위 테스트 — 신뢰도(ADR-050 F2).

- functions: test_all_inputs_confidence_one, test_tsb_only_confidence_quarter, test_no_inputs_no_row

### `test_round2.py` (193줄) — 라운드 2 테스트: ComputeResult, compute_for_activities/dates, recompute_single_metric.

- class **TestComputeResult**: test_summary, test_defaults
- class **TestComputeForActivities**: test_basic, test_empty_list
- class **TestComputeForDates**: test_basic, test_empty_dates
- class **TestRecomputeSingleMetric**: test_trimp, test_invalid_metric
- class **TestComputeForDatesRunsActivityMetrics**: test_trimp_is_computed, test_trimp_is_marked_primary, test_ctl_reflects_trimp_from_same_call, test_no_activities_still_runs_daily
- class **TestRecomputeAll**: test_ctl_recomputed_after_clear, test_on_progress_callback

### `test_round4.py` (88줄) — 라운드 4 테스트: 메타데이터, semantic grouping, CLI.

- class **TestCalculatorMetadata**: test_all_have_display_name, test_all_have_description, test_format_types_valid, test_ranges_are_dict_or_none, test_groups_have_members, test_get_group_for_metric, test_get_group_members, test_get_group_members_nonexistent
- class **TestCLI**: test_status_empty, test_status_with_data, test_cli_no_command

### `test_routes_race_calendar.py` (164줄) — RC-c: /api/v1/race-calendar* — CRUD·영향·플랜 반영·복원·되돌리기 + 봉투 오류.

- functions: ctx, test_create_list_get_patch, test_validation_envelope, test_cancel_goal_linked_needs_confirm, test_cancel_plain_via_query, test_impact_and_plan_actions, test_restore_and_conflicts, test_restore_a_conflict_and_reopen, test_reopen_needs_review, test_list_marks_past_planned_done

### `test_routes_shoes.py` (108줄) — /api/v1/shoes* + 활동 신발 PUT/DELETE — 봉투·Origin 관문·검증·비러닝·409·200건 제한.

- functions: ctx, test_crud_envelope, test_write_without_origin_403, test_validation_400, test_activity_shoe_put_delete, test_gear_link_conflict_409, test_bulk_assign_limit_and_import, test_activity_detail_has_shoe_field

### `test_rri.py` (108줄)

- class **TestRRI**: test_with_all_inputs, test_high_cirs_lowers_rri, test_no_vdot, test_category
- class **TestRRIMock**: test_with_all_inputs_mock, test_no_vdot_mock

### `test_rtti.py` (120줄)

- class **TestRTTI**: test_optimal, test_overload, test_no_data, test_category
- class **TestRTTIMock**: test_optimal_mock, test_no_data_mock
- class **TestRTTIConfidence**: test_full_inputs_confidence_one, test_no_wellness_lowers_confidence

### `test_run_history.py` (29줄) — run_history 캐시: 집계 동일성·쓰기 후 무효화.

- functions: test_aggregates_and_invalidation

### `test_run_totals.py` (49줄) — run_totals / other_totals / other_line 테스트 (NRA N2).

- functions: test_run_totals_ignores_non_running, test_run_totals_empty, test_other_totals_and_line, test_week_digest_and_story_stats_running_only

### `test_run_types_ssot.py` (25줄) — 러닝 타입 SSOT(NRA-8) — HIIT 는 러닝이 아니고, 모든 러닝 판정 사본이 activity_types 하나를 본다.

- functions: test_hiit_excluded_and_core_types_included, test_run_sql_filters_rows, test_copies_are_ssot

### `test_runalyze_extractor.py` (58줄) — Runalyze Extractor 단위 테스트.

- class **TestRunalyzeActivityCore**: test_required_fields, test_distance_time, test_pace_calculated
- class **TestRunalyzeActivityMetrics**: test_fitness_metrics, test_race_predictions, test_trimp
- functions: ext, activity_raw

### `test_runalyze_sync.py` (106줄) — DoD #10: Runalyze basic sync — mock 기반.

- class **TestRunalyzeSync**: test_sync_one_activity, test_sync_empty, test_sync_skip_unchanged, test_sync_no_token, test_sync_dict_response, test_metrics_stored

### `test_sapi.py` (114줄)

- class **TestSAPI**: test_with_fearp_data, test_no_fearp, test_category

### `test_scheduler.py` (209줄) — MultiUserScheduler(T5) — tick() 직접 호출: 동시 상한, in-flight 중복 0, 예외 격리, busy/gated, 연체순, 휴면.

- class **Clock**: 없음
- class **DeferredExecutor**: submit, run_all
- functions: make, ok, test_max_two_concurrent, test_inflight_not_duplicated, test_exception_isolated, test_busy_defers_15min, test_gated_uses_retry_after, test_slot_skip_keeps_due_and_no_run_row, test_overdue_order, test_not_due_not_dispatched, test_dormant_skipped_and_poke_reinit, test_pinned_ignores_dormancy, test_ok_next_due_interval_plus_jitter_and_run_row, test_fail_backoff_grows, test_auth_three_times_suspends_source, test_thread_local_released, test_loop_start_stop, test_tick_log_throttled

### `test_scheduler_policy.py` (86줄) — scheduler_policy(T3) — 휴면 경계·백오프·지터·인증 중지·정렬 표 기반 검사.

- functions: test_activity_tier_boundaries, test_tier_no_record_and_pinned_are_active, test_backoff_interval, test_backoff_daily_interval_stays_24h, test_effective_interval_slow, test_jitter_bounds_and_seeded, test_initial_due_matches_legacy, test_next_due_slow_uses_24h, test_classify, test_auth_streak_suspends_at_three_and_resets_on_success, test_next_fail_streak, test_order_candidates_overdue_first, test_pinned_uids_and_auto_cfg

### `test_scheduler_synth20.py` (188줄) — MultiUserScheduler 합성 20명 검증(DoD 4): 동시≤2, garmin≤1, 연체<interval, 격리.

- class **Clock**: advance
- class **DeferredExec**: submit
- functions: test_synth20_concurrent_limit, test_synth20_garmin_concurrency, test_synth20_failure_isolation

### `test_scheduler_wiring.py` (249줄) — 스케줄러 연결(T6) — legacy 무회귀, multi 골든(사용자 1명 due·trigger 인자 = legacy), patch_auto→poke, run_user.

- functions: test_mode_default_is_legacy, test_legacy_start_uses_single_thread_not_scheduler, test_legacy_patch_auto_restarts, test_multi_patch_auto_pokes_not_restart, test_multi_start_boots_scheduler, test_poke_without_instance_is_false, test_golden_due_matches_legacy, test_golden_trigger_args_match_legacy, test_run_user_ok, test_run_user_disabled_and_no_source, test_run_user_gated_sources_excluded, test_run_user_busy, test_run_user_slot_taken, test_run_user_timeout_releases_tokens, test_run_user_auth, test_default_users_drop_default, test_default_users_registry, test_suspend_source_blocks_gate, test_release_user_clears_thread_local, test_config_interval_and_last_run, test_start_multi_singleton, test_auto_settings_state

### `test_schema_v23.py` (43줄) — 스키마 v23 — chat_messages 엔진 컬럼·coach_consent (30-coach-chat design §4.3·§6.2).

- functions: test_create_tables_has_v23_columns_and_consent, test_ensure_v23_idempotent, test_migrate_from_22, test_consent_single_row_only

### `test_schema_v24.py` (46줄) — 스키마 v24 — chat_messages.client_msg_id·chat_threads 컬럼 (30-coach-chat design §6.2).

- functions: test_create_tables_has_v24_columns, test_ensure_v24_idempotent, test_migrate_from_23, test_client_msg_id_unique_per_thread

### `test_segments.py` (106줄) — P7-PRED-21: 세그먼트 분해 r4 — 구조 기반 세트 구간·세션 유형(기기 불필요).

- functions: B, test_interval_6x1000_jog_rest, test_float_rest_is_not_rest, test_stride_tail_merged_into_work, test_continuous_tempo_auto_laps_no_itype, test_slow_block_is_not_quality, test_repetition_and_sprint, test_easy_long_race, test_set_drop, test_stream_blocks_detect_alternation, test_time_axis_repair, test_time_axis_repair_basis

### `test_shoe_assignment.py` (134줄) — shoe_assignment — 그룹 단위 해석(manual > source > rule > none)·충돌·날짜 제약·집계.

- functions: c, act, shoe, gear, test_kind_of, test_gear_lookup_sources, test_priority_manual_source_rule_none, test_manual_null_means_no_shoe, test_manual_survives_canonical_change, test_non_running_excluded, test_date_window, test_default_since_blocks_past, test_conflict_flag_uses_garmin_priority, test_rule_history_rows, test_aggregate_and_resolve_one

### `test_shoe_service.py` (164줄) — shoe_service/shoe_query — CRUD·기본 신발 교체(이력 고정)·merge·import-gear·배정·조회.

- functions: c, test_create_update_delete, test_default_switch_freezes_history, test_retire_releases_default_and_unretire, test_merge_moves_links_and_assignments, test_import_gear_groups_names_and_is_idempotent, test_manual_assign_group_and_clear, test_bulk_assign_and_unassigned, test_link_unlink_gear, test_today_alert_and_race_note, test_gear_label_falls_back_to_source_and_id, test_nameless_gear_get_distinct_suggestion_and_shoe_names

### `test_shoe_status.py` (46줄) — shoe_status — 임계값·상태 경계·문구·대회 보조 문구·정렬.

- functions: test_boundaries_79_9_80_99_9_100, test_retire_km_overrides_category_default, test_messages, test_retired_excluded, test_race_prep_note, test_sort_and_headline

### `test_shoe_sync.py` (77줄) — V2-SHOES T3 — sync 보강: Strava gear 종류·Garmin gear 배선(실패해도 계속)·Strava CSV 신발·Intervals gear id.

- functions: test_strava_gear_type_bike_prefix, test_intervals_gear_object_key, test_garmin_gear_saved_and_linked, test_garmin_gear_failure_retries_once_and_sync_continues, test_strava_export_shoes_import_idempotent, test_csv_activity_gear_link_only_when_empty

### `test_spa_static.py` (183줄) — spa_static — `/v2/` 정적 서빙 분기·캐시 규칙·인라인 해시 (S3 7단계, E-04).

- functions: build, client, test_resolve_existing_file_is_asset, test_resolve_missing_asset, test_resolve_client_routes_are_spa, test_resolve_never_serves_outside_build, test_cache_control_rules, test_missing_immutable_asset_is_404_not_html, test_deeplinks_return_index_html, test_immutable_asset_cached_one_year, test_version_json_not_immutable, test_favicon_200_when_present_404_when_absent, test_no_build_dir_clientroute_404, test_hashes_inline_only_deduped_in_order, test_hashes_skip_external_and_json, test_hashes_missing_file, test_hashes_cached_by_mtime, test_hashes_returns_copy, test_real_app_serve_v2_delegates

### `test_startup_empty_db_migration.py` (21줄) — 빈 사용자 DB(가입 직후)에 create_tables → migrate_db 순서로 적용하면 실패하지 않는다.

- functions: test_migrate_alone_fails_on_empty_db, test_create_tables_then_migrate_on_empty_db

### `test_story_service.py` (166줄) — story_service — 기간 파싱, 월/주 Story 조회, 강도 분포 부족 처리, API 라우트.

- functions: conn, test_parse_period, test_date_ranges, test_month_story, test_empty_month_does_not_raise, test_intensity_insufficient_without_zones, test_block_without_active_plan_raises, test_block_dates_follow_phase_weeks, test_route, test_week_story_does_not_raise, test_week_neighbors_cross_iso_year, test_week_story_year_boundary_and_future_next, test_month_milestones_capped_per_type, test_chips_carry_link_targets, test_compare_range_and_zone_basis

### `test_strava_403_ledger.py` (48줄) — Strava 403(구독 필요)이 원장에 subscription_required로 남는지.

- functions: test_wrapper_raises_subscription_required, test_sync_source_records_failed_ledger_row, test_classify_403_code

### `test_strava_extractor.py` (109줄) — Strava Extractor 단위 테스트.

- class **TestStravaActivityCore**: test_required_fields, test_distance_time, test_suffer_score_in_metrics, test_latlng, test_source_url, test_no_none_values
- class **TestStravaActivityMetrics**: test_basic_metrics, test_splits_as_json
- class **TestStravaBestEfforts**: test_extraction
- class **TestStravaStreams**: test_stream_extraction, test_empty_streams
- class **TestStartTimeWallclock**: test_fake_z_removed_from_local, test_only_utc_uses_offset
- functions: ext, activity_raw

### `test_strava_oauth_routes.py` (83줄) — views_strava_oauth — v1 화면 없이 결과를 return_to 또는 v2 Strava 화면으로 돌려보내는지 (S4-91).

- functions: client, test_oauth_start_redirects_to_strava_with_state, test_oauth_start_without_client_id_goes_to_v2, test_callback_error_with_state_returns_to_caller, test_callback_without_code_goes_to_v2, test_callback_success_saves_tokens, test_fail_helper_strips_query

### `test_strava_sync.py` (140줄) — DoD #8: Strava sync — OAuth + detail + streams mock 기반.

- class **TestStravaActivitySync**: test_sync_one_activity, test_sync_with_best_efforts, test_sync_empty_list, test_sync_skip_unchanged, test_sync_no_token

### `test_stream_meta_backfill.py` (37줄) — U18e: 스트림 meta 백필.

- functions: test_backfill_garmin_writes_measured_meta, test_backfill_dry_run_writes_nothing_and_unknown_for_other_sources

### `test_stream_meta_store.py` (63줄) — U18b — 스트림 meta 저장 경로(stream_meta_store) 테스트.

- functions: conn, test_ensure_v30_idempotent, test_upsert_overwrites, test_stored_count_reflects_duplicate_seconds, test_scaled_uses_summary_time, test_scaled_without_summary_skips, test_plain_list_and_missing_table_fall_back

### `test_stream_time.py` (71줄) — U18a — 스트림 시간축 결정(stream_time) + 추출기 연결 테스트.

- functions: test_sum_elapsed_preferred, test_direct_elapsed_fallback, test_timestamp_only_is_derived, test_no_key_scaled_times_none, test_partial_none_interpolated_small_ratio_keeps_basis, test_many_none_lowers_basis, test_non_monotonic_lowers_without_sorting, test_garmin_extractor_meta_and_no_index_fallback, test_strava_time_is_measured, test_stream_meta_empty

### `test_switch_user.py` (249줄) — tests/test_switch_user.py — 개발용 사용자 전환 v2 (V1-8, SRV 2.5, ADR-048 5단계).

- functions: root, app, client, test_service_list_users_sorted_and_skips_invalid, test_service_list_users_empty_falls_back_to_default, test_service_switch_creates_db_and_sets_session, test_service_rejects_invalid_uid_without_touching_session_or_disk, test_service_accepts_valid_uids, test_service_session_unchanged_when_init_db_fails, test_service_dev_switch_enabled_by_app_env, test_service_dev_switch_enabled_when_unset, test_get_users_lists_current_and_users, test_post_switch_changes_session_user, test_switch_overrides_cf_header_on_following_requests, test_post_invalid_uid_400_with_details_and_no_dir, test_post_missing_uid_400, test_post_non_string_uid_400, test_post_non_json_415_and_broken_json_400, test_post_uid_is_stripped_like_other_str_fields, test_post_rejects_forged_origin_and_missing_origin, prod_client, test_production_404_envelope_for_both_endpoints, test_production_404_is_independent_of_origin_and_body, test_production_other_api_still_works, test_dev_toggle_is_evaluated_per_request, test_v1_switch_user_route_removed, test_no_dev_route_registered_outside_api_v1, test_invalid_uid_attempt_is_not_logged_with_raw_value, test_post_invalid_uid_response_never_echoes_input, test_post_too_long_uid_400_by_field_length_and_no_dir

### `test_sync_errors.py` (61줄) — sync_errors 분류·SyncResult 전파 테스트.

- functions: test_classify_http, test_classify_non_http, test_messages_cover_all_codes, test_from_result_only_for_total_failure, test_merge_and_job_dict_carry_error_code, test_strava_wrapper_raises_on_403

### `test_sync_gates.py` (59줄) — sync_gates — 게이트 읽기/쓰기/백오프/사용자 분리.

- functions: ledger, test_no_gate_is_none, test_first_backoff_900_then_doubles_to_cap, test_active_gate_wait_sec, test_expired_gate_is_none_and_restarts_at_900, test_block_and_clear, test_job_id_recorded, test_users_are_separate

### `test_sync_jobs_schema.py` (77줄) — 원장 스키마(ensure_ledger) 멱등성·구버전 업그레이드 테스트.

- functions: test_ensure_ledger_idempotent, test_old_15_column_db_upgraded, test_syncjob_has_24_fields, test_cleanup_all_users_closes_only_stale, test_update_job_stamps_started_and_finished

### `test_sync_ledger_paths.py` (26줄) — 원장 기록 4경로(manual·bg·auto·cli) 테스트.

- functions: test_cli_run_completed, test_manual_failed_with_code, test_auto_and_bg_source_path_persist

### `test_sync_ledger_query.py` (79줄) — sync_ledger_query — 읽기 전용 질의.

- functions: db, test_busy_fresh_running, test_busy_ignores_stale_and_does_not_write, test_busy_excludes_paused_and_rate_limited, test_last_success_prefers_finished_at, test_last_success_falls_back_to_updated_at_and_ignores_failures, test_last_auto_run_only_auto, test_legacy_card_states_shape

### `test_sync_range.py` (119줄) — 기간 동기화 — parse_range·estimate·trigger_range·POST/GET API.

- functions: test_parse_range_errors, test_estimate_counts_and_limits, test_trigger_range_skips_and_starts, test_trigger_range_too_large_and_running, client, test_api_range_validation, test_api_range_202_and_too_large, test_api_estimate, test_auto_sync_connected_sources_respects_enabled

### `test_sync_result.py` (39줄) — SyncResult 단위 테스트.

- class **TestSyncResult**: test_defaults, test_rate_limited, test_merge, test_merge_failed_becomes_partial, test_to_sync_job_dict

### `test_sync_state_service.py` (107줄) — tests/test_sync_state_service.py — SyncState 계약(작업 원장 기준 동기화 상태).

- functions: conn, test_ok_when_recent_success, test_restart_stopped_job_is_not_an_error, test_auth_error_and_caveat, test_stale_when_success_older_than_12h, test_payload_time_converted_from_utc, test_error_code_takes_priority_and_state_groups, test_legacy_row_403_maps_to_subscription_required, test_upstream_codes_group_to_error_upstream, test_cancelled_job_is_not_an_error

### `test_sync_trigger_service.py` (99줄) — sync_trigger_service — 판정 순서·시작 실패 격리·days_since_last_sync.

- functions: test_plan_skip_codes, test_plan_cooldown_then_rate_limited, test_plan_from_date_default_seven_days, test_days_since_last_sync, test_trigger_isolates_start_failure, test_trigger_existing_job_becomes_running_skip, test_skip_reason_to_dict_omits_none

### `test_synth_smoke.py` (55줄) — scripts/synth_smoke 합성 DB 시드 테스트 — 시드가 기능 기대치(서비스 입력)와 어긋나면 UI 스모크가 헛돈다.

- functions: test_seed_creates_expected_rows, test_seed_feeds_provider_status_and_adaptation, test_seed_empty_has_schema_but_no_rows, test_seed_overwrites_existing_file_and_writes_only_there

### `test_template_helpers.py` (194줄) — tests/test_template_helpers.py — Phase 5-E 헬퍼 함수 테스트.

- functions: test_format_distance_km, test_format_distance_decimals, test_format_distance_zero, test_format_distance_none, test_format_pace_normal, test_format_pace_exact, test_format_pace_zero, test_format_pace_none, test_format_duration_under_hour, test_format_duration_over_hour, test_format_duration_zero, test_format_duration_none, test_format_speed, test_format_speed_none, test_format_time_prediction, test_format_time_prediction_none, test_interpret_utrs_good, test_interpret_utrs_great, test_interpret_cirs_low, test_interpret_unknown_metric, test_interpret_none_value, test_metric_level_color_green, test_metric_level_color_yellow, test_metric_level_color_low_higher_is_better, test_metric_level_color_low_lower_is_better, test_confidence_badge_high, test_confidence_badge_medium, test_confidence_badge_low, test_confidence_badge_none, test_provider_badge_runpulse, test_provider_badge_garmin, test_provider_badge_unknown, test_provider_badge_none, test_metric_display_name_known, test_metric_display_name_unknown, test_metric_unit_known, test_metric_unit_unknown

### `test_teroi.py` (85줄)

- class **TestTEROI**: test_with_data, test_no_trimp, test_category

### `test_tids_time.py` (25줄) — P7-PRED-88: TIDS 시간 기준.

- functions: test_time_based_distribution_and_patterns, test_pattern_zero_zone1_has_no_polarization_index

### `test_timefmt.py` (37줄) — timefmt — instant 직렬화·활동 현지 벽시계 변환.

- functions: test_instant_naive_is_utc, test_instant_respects_suffix, test_instant_none_and_garbage, test_local_wins_and_fake_z_removed, test_utc_plus_offset, test_unknown_offset_falls_back_to_kst, test_nothing_usable

### `test_today_hero.py` (169줄) — tests/test_today_hero.py — Today 히어로 state 판정·주간 스트립·게이지(10-today design §2.4·§7.3).

- functions: conn, test_no_goal_is_no_plan, test_planned_session_not_run_is_pre, test_run_on_planned_day_is_done_with_ratio, test_run_on_rest_day_is_extra, test_rest_day_without_run, test_race_week_and_race_day_take_precedence, test_race_week_carries_todays_session_and_result, test_week_summary_km_and_key_sessions, test_readiness_delta_and_missing, test_race_summary_none_without_goal, test_race_summary_without_prediction, test_race_summary_uses_self_row_range, test_extras_include_race_summary, test_rest_by_adjustment_keeps_reason

### `test_today_narrative.py` (89줄) — today_narrative 테스트 — 위임 경로, 비러닝 별도 한 줄(ADR-051), 규칙 fallback.

- functions: test_service_delegates_to_narrative_module, test_highlights_other_carries_non_running, test_prompt_includes_other_line, test_rule_fallback_source_and_no_other, test_cache_key_has_r3_suffix, test_empty_month_skips_ai_and_is_neutral, test_empty_month_with_other_data_names_period, test_chain_output_validated_like_queue

### `test_today_readiness.py` (35줄) — tests/test_today_readiness.py — 오늘 준비도 게이지 응답 계약(값·전일 대비·provider).

- functions: test_missing_metrics_are_none, test_gauge_carries_provider_and_delta

### `test_today_readiness_gaps.py` (27줄) — tests/test_today_readiness_gaps.py — 빈 게이지의 부족 입력 사유(build_readiness_gaps).

- functions: test_empty_db_names_missing_inputs_per_gauge, test_present_gauge_has_no_gap, test_wellness_partial_lists_only_missing

### `test_today_service.py` (445줄) — today_service 테스트 — Phase 7a D5 + Phase 7b L2 내러티브.

- class **TestGetTodayStatus**: test_empty_data_returns_none_metrics, test_with_metrics, test_providers_surfaced_for_metric_cell
- class **TestGetRecentActivities**: test_empty, test_respects_limit_and_order, test_sport_family_label_attached, test_route_is_list_when_stream_exists, test_latest_activity_has_hr_zone_from_avg_hr, test_hr_zone_none_without_hr_data, test_route_is_none_when_no_stream
- class **TestGetTodayBriefing**: test_no_data_fallback, test_low_tsb_recommends_rest, test_balanced_tsb
- class **TestGetTodaysCheckin**: test_no_checkin_returns_none, test_returns_saved_checkin, test_defaults_to_today_date
- class **TestGetTodayMilestones**: test_empty, test_returns_milestones
- class **TestGetTodayNarrative**: test_no_data_rule_fallback, test_rule_fallback_no_data_text, test_with_ctl_and_distance, test_ctl_increase_in_rule_text, test_ai_success_source_is_ai, test_ai_failure_falls_back_to_rule, test_evidence_excludes_none_metrics, test_milestones_in_response
- class **TestGetTodayNarrativeYearMonth**: test_highlights_field_present, test_highlights_no_data_zeros, test_highlights_with_activities, test_past_month_uses_last_day, test_year_month_label_in_evidence, test_peak_ctl_in_highlights, test_past_month_ctl_now_reflects_that_month_not_today, test_rule_fallback_uses_period_label_not_this_month, test_milestones_scoped_to_queried_month
- class **TestAttachDrill**: test_briefing_tsb_drill_when_metric_store_row_exists, test_briefing_tsb_drill_none_when_no_metric_store_row, test_narrative_ctl_drill_when_row_exists, test_narrative_ctl_drill_none_when_no_row, test_monthly_distance_always_drill_none
- class **TestSaveCheckin**: test_save_and_return, test_upsert_same_day, test_defaults_to_today_date
- functions: test_productive_load_tsb_is_not_rest

### `test_tool_exec_series.py` (101줄) — 시계열·인사이트·체크인·예측 조회 도구 (V2-AI-CLAUDE-QUEUE E4).

- functions: conn, test_registered_and_classified, test_wellness_series_kinds_and_values, test_wellness_series_caps_range, test_activity_stream_resample_and_cap, test_activity_stream_errors, test_insights_order_and_state, test_checkins_redact_without_consent, test_checkins_with_consent, test_predictions_sections

### `test_tool_metric_names.py` (43줄) — get_metrics / get_metrics_trend 메트릭 이름 대소문자 무시 + 빈 결과 안내.

- functions: conn, test_get_metrics_uppercase_names, test_get_metrics_empty_has_note, test_trend_uppercase_name, test_trend_empty_has_note, test_llm_followups_excludes_current_chip

### `test_tpdi.py` (117줄)

- class **TestTPDI**: test_with_indoor_outdoor, test_json_has_counts, test_no_indoor

### `test_training_balance_axes.py` (94줄) — training_balance_axes: score clamp·band 경계·target 우선순위·A6 부분 결측·state (balance-radar §3·§8 T2).

- functions: test_score_clamp_and_missing, test_status_band_edges_inclusive, test_build_axis_reason_cleared_when_scored_and_stale, test_volume_target_priority_plan_then_peak, test_goal_long_run_table, test_long_run_target_priority, test_recovery_ratio_partial_items_and_inverse_stress, test_recovery_ratio_insufficient_days, test_recovery_ignores_future_dates, test_overall_state

### `test_training_balance_service.py` (141줄) — training_balance_service + T1 조회 함수(metrics_service as-of·plan_load 계획 km) — 빈 DB·정상·누수 (§8 T1·T2).

- functions: conn, test_t1_empty_db_returns_empty, test_t1_as_of_never_reads_future, test_t1_weekly_planned_km_and_longest, test_empty_db_is_collecting_not_error, test_full_data_ready_and_expected_scores, test_plan_target_beats_peak_and_goal, test_partial_state_with_four_axes, test_compare_does_not_leak_future, test_past_goal_ignored, test_finished_plan_long_run_not_used

### `test_training_export_routes.py` (15줄) — v1 훈련 내보내기 블루프린트 — ICS 만 남고 push-garmin/push-caldav 는 제거됐다 (S4-70).

- functions: test_only_ics_route_remains

### `test_training_response.py` (35줄) — P7-PRED-41: 훈련 반응 r4(세트 기반, 기기 불필요).

- functions: test_weekly_zone_minutes_and_summary, test_set_trend_needs_4, test_long_mp_km

### `test_trimp_calc.py` (89줄) — TRIMP + HRSS calculator 테스트 — 설계서 4-2 기준.

- class **TestTRIMPCalculator**: test_compute, test_no_hr, test_uses_wellness_rest_hr, test_confidence_without_measured_max
- class **TestHRSSCalculator**: test_compute, test_no_trimp

### `test_trimp_est.py` (97줄) — TRIMP 추정 Calculator 테스트 — 심박 결측 러닝의 페이스 기반 부하 추정.

- functions: test_fit_recovers_line, test_fit_rejects_flat_or_negative, test_estimates_missing_hr_with_low_confidence, test_faster_pace_gives_higher_estimate, test_skips_when_hr_measured, test_empty_when_not_enough_history, test_measured_provider_outranks_estimate, test_store_primary_prefers_measured

### `test_tz_backfill.py` (58줄) — tz_backfill 단위 테스트 — dry-run 무변경, 적용, 되돌리기, 그룹 재평가 (TZ T4).

- class **_Lookup**: 없음
- functions: test_dry_run_changes_nothing, test_apply_then_revert, test_limit_and_confirmed_skipped

### `test_tz_peers.py` (174줄) — tz_peers / strava_tz / strava_tz_apply 단위 테스트 (TZ T2/T3).

- functions: test_distance_matches, test_rank_and_overwrite, test_peer_direct_offset, test_peer_outside_tolerance_or_distance, test_peer_irregular_offset_discarded, test_derived_only_when_unique, test_direct_conflict_uses_source_priority, test_chain_order, test_neighbor_then_fallback, test_lookup_no_network_on_init, test_tz_context_summary_and_borrow, test_tz_payload_fields, test_apply_to_existing_rank_rules, test_apply_to_existing_protects_manual_and_pinned, test_csv_import_uses_peer_and_reimport_protects

### `test_user_context.py` (109줄) — user_context — user_id 해석 우선순위.

- functions: test_argument_wins, test_thread_local_fallback_is_per_thread, test_default_without_context, test_validate_uid_accepts_existing_forms, test_validate_uid_rejects, test_invalid_uid_error_does_not_carry_raw_value, test_get_db_path_rejects_and_creates_no_directory, test_get_db_path_rejects_symlink_escape, test_get_config_path_validates_uid, test_list_user_ids_skips_invalid_dirs_and_logs_masked

### `test_user_inputs.py` (130줄) — D3 — user_inputs / ai_feedback / chat_threads 테이블 스키마 테스트.

- class **TestUserInputs**: test_save_checkin, test_checkin_unique_per_day, test_checkin_raw_insert_conflict_without_upsert_raises, test_activity_id_no_fk_enforcement
- class **TestAiFeedback**: test_insert_feedback, test_unique_per_thread_message
- class **TestChatThreads**: test_chat_messages_thread_id_column_exists, test_thread_groups_messages

### `test_user_settings_service.py` (88줄) — 사용자 설정 서비스·API 테스트.

- functions: conn, test_whitelist_and_invalid_value, test_resolve_priority, test_set_overwrites, test_invalid_global_falls_back, client, test_api_get_patch, test_api_patch_invalid_400, test_api_state_persists, test_api_onboarding_patch, test_entry_path

### `test_utrs.py` (114줄) — UTRS (Unified Training Readiness Score) 단위 테스트 — 설계서 4-6.

- class **TestUTRS**: test_full_inputs_confidence_1, test_partial_inputs_lower_confidence, test_three_inputs_confidence, test_score_range, test_json_has_components, test_no_inputs, test_child_metrics_have_parent_and_correct_names

### `test_v1_retired_routes.py` (96줄) — S4-91 (AUDIT-SERVICE-LAYER 2단계, ADR-056) — 퇴역 v1 URL 은 GET 302→v2, POST 410,

- functions: app, client, test_retired_get_redirects_to_v2, test_retired_post_is_gone, test_retired_post_without_origin_still_blocked, test_gone_response_shape, test_kept_routes_registered, test_no_duplicate_rules, test_garmin_local_sync_stays_origin_exempt, test_smoke_root_v2_and_kept_screens

### `test_v2_static_assets.py` (149줄) — frontend/static 의 favicon·manifest·apple-touch-icon 자산 정합성 (S3 9단계, SEC-7/D7).

- functions: manifest, client, png_size, test_manifest_basics, test_manifest_colors_match_dark_s1_token, test_manifest_icons_exist_and_sizes_match, test_maskable_glyph_inside_safe_zone, test_icons_are_opaque_not_fake_checkerboard, test_apple_touch_icon_180, test_favicon_is_real_ico_with_small_sizes, test_app_html_links_and_theme_color, test_served_200_with_revalidation, test_unknown_icon_still_404, test_hooks_client_wiring_present

### `test_validator.py` (376줄) — DataValidator 테스트.

- class **TestRowCounts**: test_pass, test_fail_empty_db
- class **TestSourceDistribution**: test_pass, test_fail_missing_source
- class **TestUnmappedMetricRatio**: test_pass, test_fail_all_null
- class **TestMetricDensity**: test_pass, test_fail_sparse
- class **TestPrimaryUniqueness**: test_pass, test_fail_duplicate_primary
- class **TestProviderDistribution**: test_pass, test_fail_no_runpulse
- class **TestDedupConsistency**: test_pass, test_fail_same_source_in_group
- class **TestDataQuality**: test_pass, test_fail_negative_distance
- class **TestWellnessCoverage**: test_pass, test_fail_no_wellness
- class **TestFitnessContinuity**: test_pass, test_fail_large_gap
- class **TestReferentialIntegrity**: test_pass, test_fail_orphan_lap
- class **TestEngineCoverage**: test_fail_empty_metric_store, test_pass_all_produces_present
- class **TestRunAll**: test_returns_12_results, test_all_have_valid_status, test_check_result_fields
- functions: empty_conn, populated_conn

### `test_vdot_guard.py` (19줄) — P7-PRED-84: runpulse_vdot moving_time 붕괴 가드.

- functions: test_normal_value, test_collapsed_moving_time_rejected

### `test_vo2max_source.py` (49줄) — vo2max_source — 정밀값/활동값 선택 규칙.

- functions: test_empty, test_activity_only, test_precise_newer_wins, test_activity_newer_wins_and_tie_prefers_precise, test_asof_and_between_bounds

### `test_weather_ingest.py` (57줄) — P7-PRED-32: 활동 기상 인제스트·캐시·폴백·충돌.

- class **FakeGet**: 없음
- functions: test_ingest_open_meteo_then_cache_hit, test_offline_falls_back_to_device_and_retries_later, test_no_coords_no_device, test_conflict_flag

### `test_weather_provider.py` (25줄) — P7-PRED-86: Open-Meteo 단일 클라이언트(provider.py) — 요청 파라미터·보간·WBGT.

- functions: test_request_params_archive_vs_forecast, test_at_time_interpolates_and_wbgt

### `test_week_compliance.py` (145줄) — tests/test_week_compliance.py — 날짜별 유효 계획·이행 수치(31-coach-plan design R1·R2·R3·R5).

- functions: conn, test_superseded_planner_row_not_in_denominator, test_volume_labels, test_easy_run_too_fast_is_intensity_off, test_missed_and_unplanned_run, test_before_effective_start_is_pre_plan, test_future_day_is_upcoming_and_not_counted, test_accepted_rest_adjustment_leaves_denominator_and_run_is_unplanned, test_accepted_easy_adjustment_changes_quality_count, test_user_skip_counts_as_missed_in_denominator

### `test_week_compliance_cross.py` (25줄) — 교차훈련으로 대체한 날은 이행률 분모에서 제외(E10).

- functions: test_cross_day_excluded_from_denominator

### `test_week_compliance_reason.py` (51줄) — R3 — 준수 사유(reason/reasons)·actual_km/actual_pace·유효 행 우선순위(PLN-10).

- functions: test_volume_over_is_representative_and_pace_fast_secondary, test_volume_under, test_no_activity_reason_on_past_unmatched, test_on_target_has_no_reason, test_matched_planner_beats_unmatched_external, test_accepted_adjustment_beats_unmatched_external

### `test_week_digest.py` (52줄) — week_digest / 월간 프롬프트 W 블록 테스트 (U17g).

- functions: test_weeks_overlapping_monday_start, test_empty_week_has_none_values, test_week_with_run_and_plan, test_in_progress_week_is_partial, test_prompt_contains_week_block, test_prompt_lines_empty_week

### `test_week_structure.py` (87줄) — U16f: R7 주간 구조(순수 함수).

- functions: test_default_run_days_median_and_clamp, test_long_ratio_branches, test_long_cap_design_example, test_long_cap_by_time, test_short_session_merged_to_rest_and_redistributed_to_easy, test_shakeout_before_race_kept, test_long_run_capped_and_excess_to_easy, test_total_preserved_when_pool_left_over, test_feasible_week_km_grows_with_days, test_run_days_surplus_trims_smallest_easy, test_min_pass_by_minutes

### `test_weekly_adapt.py` (61줄) — 주간 적응 규칙(§3.4) — 표의 행마다 1건 + 경계값, 행 조정, 서비스 가드.

- functions: test_decide_table_rows, test_decide_boundaries_and_gates, test_taper_start_not_pushed_by_repeat, test_apply_to_rows_scales_and_limits_quality, test_adapt_plan_noop_for_v1_or_no_goal

### `test_weekly_adapt_job.py` (84줄) — 주간 적응 잡(E9) — 멱등, 완료·수동 행 보존, v1 목표 무변경.

- functions: test_idempotent_and_applies, test_completed_and_manual_rows_kept, test_v1_goal_untouched, test_heat_forecast_slows_pace_only_and_idempotent, test_heat_forecast_failure_changes_nothing

### `test_wellness_day.py` (105줄) — tests/test_wellness_day.py — 웰니스 /:date 일 상세(헤드라인·기준선·nav·week)와 trend band.

- functions: conn, test_percentile_band_requires_min_n, test_headline_reasons_by_abs_z_and_status, test_headline_without_reasons_when_usual, test_baselines_exclude_current_day_and_omit_small_n, test_no_record_day_has_week_and_nav, test_as_of_only_for_today, test_detail_keeps_legacy_fields, test_trend_end_and_band, test_readiness_returns_inputs_and_algo_version, test_readiness_inputs_empty_without_json

### `test_wellness_facts.py` (73줄) — 웰니스 원값 근거(wellness_facts, ADR-059 D18) — 지표 해석·회복 인사이트 facts 포함, 건강 일반화 유지.

- functions: test_day_values_and_own_averages, test_missing_day_or_short_history, test_metric_interp_recovery_slugs_include_wellness, test_wellness_numbers_pass_validation_and_health_terms_still_rejected, test_recovery_insight_facts_include_wellness_but_pain_flag_none

### `test_wellness_provider_contract.py` (40줄) — tests/test_wellness_provider_contract.py — 웰니스 응답의 provider(출처) 계약.

- functions: test_every_metric_entry_carries_provider, test_non_primary_provider_not_exposed

### `test_wellness_series.py` (95줄) — wellness_series: Garmin 실제 payload 구조 파싱·저장·파생 요약 (REVIEW-10 A6).

- functions: conn, kinds, test_parsers_extract_real_structures, test_parsers_tolerate_empty_and_garbage, test_derive_summary, test_ingest_day_saves_series_and_summary_idempotently, test_resave_replaces_stale_rows_of_same_kind, test_retention_drops_old_days, test_ingest_hr_day

### `test_wellness_series_backfill.py` (31줄)

- functions: test_backfill_fills_series_and_skips_old_and_bad

### `test_wellness_service.py` (153줄) — tests/test_wellness_service.py — Phase 5-C 서비스 레이어 테스트.

- functions: conn, test_get_wellness_detail_full, test_get_wellness_detail_core, test_get_wellness_detail_metrics_by_category, test_get_wellness_detail_sleep_category, test_get_wellness_detail_hr_category, test_get_wellness_detail_body_category, test_get_wellness_detail_stress_category, test_get_wellness_detail_readiness_summary, test_get_wellness_detail_no_data, test_get_wellness_detail_default_date, test_get_wellness_trend_full, test_get_wellness_trend_includes_utrs, test_get_wellness_trend_with_gaps, test_get_wellness_trend_empty

### `test_wellness_source.py` (87줄) — 웰니스 값 출처 기록 — 실제로 쓴 값만, 쓰기 경로별(ADR-073).

- functions: test_fill_only_keeps_existing_source, test_overwrite_changes_source_only_on_write, test_write_without_provider_clears_stale_source, test_intervals_live_sync_records_non_null_only, test_user_summary_steps_fill_records_only_when_filled, test_weigh_in_is_saved, test_api_and_gauge_inputs_expose_source, test_reprocess_clear_removes_sources, test_unmigrated_db_is_noop

### `test_wellness_source_backfill.py` (59줄) — 출처 백필 — 값을 가진 서비스가 하나뿐일 때만, 기본 dry-run(ADR-073).

- functions: test_single_source_only, test_dry_run_writes_nothing_and_keeps_existing, test_unparsable_service_skips_the_day, test_cli_apply_makes_backup

### `test_wellness_source_guard.py` (23줄) — 가드 — daily_wellness 를 직접 쓰는 곳은 출처를 함께 기록해야 한다(ADR-073).

- functions: test_direct_writes_are_known

### `test_wlei.py` (105줄)

- class **TestWLEI**: test_basic, test_hot_weather, test_cold_weather, test_no_trimp, test_json_value, test_confidence

### `test_workout_weekdays.py` (103줄) — 운동 요일 필수화(PLN-11/12) · 주간 정합화(PLN-4) 단위 테스트.

- functions: test_set_workout_weekdays_stores_mask, test_set_workout_weekdays_rejects_invalid, test_resolve_requires_mask, test_generate_without_mask_raises, test_generate_respects_specified_weekdays, test_week_violations_detects_each_kind, test_finalize_week_fixes_weekday_and_rest_distance, test_finalize_week_skips_race_rows, test_plan_weeks_counts_inclusive_and_rejects_past, test_backtest_scenario_without_mask_raises, test_auto_paths_skip_without_mask

### `test_zones.py` (64줄) — zones 유틸리티 테스트.

- class **TestHrZones**: test_returns_5_zones, test_zone_boundaries, test_zones_ascending
- class **TestGetHrZone**: test_zone1, test_zone3, test_zone5, test_zero_hr, test_above_max
- class **TestPaceZones**: test_returns_5_zones, test_zone1_slowest
- class **TestGetPaceZone**: test_easy_pace, test_threshold_pace, test_vo2max_pace, test_zero_pace

## `scripts/`

### `adjuster_backtest.py` (67줄) — 조정기 v2 vs v3 백테스트 — DB 사본에서 최근 N일(기본 90)의 일별 제안 건수를 비교한다 (ADJ §3.13).

- functions: run, main

### `auth_backfill.py` (35줄) — 기존 data/users 디렉터리를 계정 레지스트리(data/auth.db)에 active 로 등록한다. 기본은 dry-run.

- functions: main

### `auth_invite.py` (33줄) — 초대코드 발급·조회 CLI — `python3 scripts/auth_invite.py issue [--uses N] [--days D] [--note ..]` / `list`.

- functions: main

### `backfill_activity_groups.py` (89줄) — activity_groups 마스터 테이블 백필 스크립트 (D2).

- functions: backfill, main

### `backfill_garmin_activities.py` (28줄) — Garmin 활동 강제 재수집(V2-REPAIR-BACKFILL). 컨테이너에서 실행(자격증명 복호화).

- (public API 없음)

### `backfill_garmin_vo2max.py` (34줄) — Garmin VO2max 정밀값 과거 백필(GARMIN-VO2MAX-PRECISE T8). 기본은 dry-run(조회만, DB 미수정).

- (public API 없음)

### `backfill_milestones.py` (45줄) — 마일스톤 1회 백필(ADR-057). 사용: PYTHONPATH=. python3 scripts/backfill_milestones.py (--db <path> | --all-users) [--apply]

- functions: main

### `backfill_stream_meta.py` (17줄) — activity_stream_meta 백필(U18e). 사용: PYTHONPATH=. python3 scripts/backfill_stream_meta.py --db <path> [--dry-run]

- (public API 없음)

### `backfill_wellness_series.py` (24줄) — Garmin raw payload → wellness_series 과거분 백필 CLI (Garmin 호출 없음).

- functions: main

### `backfill_wellness_source.py` (132줄) — 과거 daily_wellness 값의 출처 백필 (ADR-073) — 기본 dry-run, --apply 로만 쓴다(적용 전 DB 백업).

- functions: run_backfill, main

### `check_data_consistency.py` (222줄) — RunPulse 데이터 정합성 검증 v1.5

- functions: check_all, main

### `check_docs.py` (93줄) — 문서 정합성 검증 스크립트 (v0.3 Phase 6 확장판).

- functions: main

### `check_docs_consistency.py` (253줄) — check_docs 검사 8~13 — 테스트 파일 수·outdated 표현·스키마 DDL·카테고리 삼중·db_helpers 의존.

- functions: check_test_file_count, check_outdated, check_phase_summary_files, check_schema_columns, check_category_triple, check_db_helpers_functions

### `check_docs_core.py` (75줄) — check_docs 공용 상태·헬퍼 — 검사 등록 데코레이터, error/warn/ok 카운터, DDL·docstring 파서.

- functions: check, section, error, warn, ok

### `check_docs_general.py` (235줄) — check_docs 검사 1~7 — BACKLOG·files_index·줄수·pytest 수집·metric_dictionary·calculator/semantic 수.

- functions: check_backlog, check_files_index, check_line_count, check_pytest_collect, check_metric_dictionary, check_calculator_count, check_semantic_groups

### `check_docs_phase_a.py` (215줄) — check_docs 검사 14~17 — 설계서 숫자·docstring 누락·Phase 2 Extractor·Phase 3 Sync.

- functions: check_doc_numbers, check_docstrings, check_phase2_extractors, check_phase3_sync

### `check_docs_phase_b.py` (255줄) — check_docs 검사 18~22 — Phase 4 Metrics·Phase 5 서비스·Phase 6 적재·감사 인벤토리·결정-상태 불변식.

- functions: check_phase4_metrics, check_phase5_services, check_phase6_load_validate, check_audit_inventory, check_decision_stage_consistency

### `check_race_invariants.py` (32줄) — 대회 캘린더 불변식 3·4 검사 (check_data_consistency 에서 호출) — 3: 활성 목표의 대회는 A·planned|done, 4: 목표 캐시 = 대회 값.

- functions: check_race_invariants

### `check_user_dirs.py` (61줄) — 운영 점검 — `data/users/` 의 디렉터리가 uid 허용 규칙(SRV-13)에 맞는지 읽기 전용으로 확인한다 (S3-1).

- functions: check, main

### `consistency_code_checks.py` (165줄) — Extractor·wellness entity_type·Calculator·DataValidator 구조 검사 — check_data_consistency 에서 분리.

- functions: check_extractors, check_wellness_types, check_calculators, check_validator

### `consistency_parsers.py` (126줄) — 정합성 검증용 파서(DDL·DB 스키마·설계문서)와 DB 기반 검사 — check_data_consistency 에서 분리.

- functions: parse_ddl_tables, parse_db_schema, parse_arch_categories

### `encrypt_existing_configs.py` (153줄) — 기존 config.json 파일의 자격증명을 Fernet으로 암호화하는 마이그레이션 스크립트.

- functions: main

### `garmin_local_sync.py` (348줄) — Garmin 로컬 토큰 발급 + VPS 동기화 트리거 스크립트.

- functions: main

### `gen_data_master.py` (276줄) — 데이터 마스터 시트 자동 생성 v3.

- functions: parse_db_setup, cross_validate, generate

### `gen_files_index.py` (138줄) — files_index.md 자동 생성.

- functions: get_docstring, get_docstring_first_line, get_public_api, main

### `gen_metric_dictionary.py` (256줄) — 메트릭 사전 (metric_dictionary.md) 자동 생성.

- functions: generate, get_structural_fingerprint

### `mcp_token.py` (69줄) — 원격 MCP 토큰 관리 CLI — 컨테이너 안에서 실행: docker compose exec runpulse python scripts/mcp_token.py ...

- functions: main

### `normalize_start_time.py` (61줄) — Strava 시작 시각 시간대 백필·되돌리기 CLI (TZ T4). 기본은 dry-run, --apply 일 때만 DB 를 바꾼다.

- functions: main

### `ops_report.py` (113줄) — 운영 리포트 — ops.db 읽기 전용: 최근 24h 스케줄러 성공률·p95·연체·휴면, 오늘 LLM 상위 10·전역 사용률 (AUTH-MULTIUSER-SYNC §5).

- functions: build_report, open_readonly, main

### `plan_backtest.py` (50줄) — 계획 엔진 백테스트 CLI — 실DB 사본(읽기 전용)의 역사 시나리오와 합성 격자를 돌려 게이트 결과를 JSON 으로 낸다.

- functions: main

### `plan_load_backtest.py` (43줄) — plan_load 모델 백테스트 — 완료된 주마다 계획 기반 추정 부하와 실제 TRIMP 합을 비교한다 (목표: 계획≈실제 km 주의 중앙 절대오차 ≤10%).

- functions: main

### `pred_backtest.py` (102줄) — 예측 v2 수용 백테스트(P7-PRED-62) — 실DB 를 읽기 전용으로 열어 메모리에 복제한 뒤, 전력 대회마다 D-0/D-28 시점

- functions: backtest, backtest_all, main

### `prune_stale_crs.py` (38줄) — 첫 활동일 이전의 crs 구버전(1.0) 행 정리. 사용: PYTHONPATH=. python3 scripts/prune_stale_crs.py --db <path> [--apply]

- functions: stale_crs_where, prune_stale_crs

### `race_backfill_dry_run.py` (32줄) — v39 백필 드라이런 — DB 사본에 ensure_v39를 적용하고 보고서를 출력(원본 쓰기 없음).

- functions: run

---
총 998개 파일

## docstring 누락

- `tests/__init__.py`
- `tests/test_audit_agents.py`
- `tests/test_audit_docs_ctx.py`
- `tests/test_audit_orchestrator.py`
- `tests/test_audit_pacing.py`
- `tests/test_audit_planner.py`
- `tests/test_audit_progress.py`
- `tests/test_audit_release_plan.py`
- `tests/test_audit_roles.py`
- `tests/test_audit_steward.py`
- `tests/test_audit_versioning.py`
- `tests/test_autopilot_card_review.py`
- `tests/test_autopilot_size_followup.py`
- `tests/test_autopilot_split_migrate.py`
- `tests/test_autopilot_trailers.py`
- `tests/test_chat_engine_cq.py`
- `tests/test_coach_cq_context.py`
- `tests/test_constraints.py`
- `tests/test_critical_power.py`
- `tests/test_crs.py`
- `tests/test_db_schema_v36.py`
- `tests/test_eftp.py`
- `tests/test_fixture_loader.py`
- `tests/test_fixtures_layout.py`
- `tests/test_garmin_cleanup.py`
- `tests/test_garmin_maxmet_fields.py`
- `tests/test_garmin_maxmet_sync.py`
- `tests/test_marathon_shape.py`
- `tests/test_metrics_basis_events.py`
- `tests/test_metrics_changelog_events.py`
- `tests/test_metrics_version_events.py`
- `tests/test_personalize.py`
- `tests/test_plan_backtest.py`
- `tests/test_plan_gates.py`
- `tests/test_planner_as_of.py`
- `tests/test_prediction_core.py`
- `tests/test_rec.py`
- `tests/test_relative_effort.py`
- `tests/test_rri.py`
- `tests/test_rtti.py`
- `tests/test_sapi.py`
- `tests/test_teroi.py`
- `tests/test_tpdi.py`
- `tests/test_wellness_series_backfill.py`
- `tests/test_wlei.py`