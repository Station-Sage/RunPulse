# LATER — 장기 아이디어 풀

## Garmin 동기화 개선
- **GARMIN-C**: 공식 Garmin Developer API 적용 — Push/webhook 기반, IP 차단 무관, 멀티유저 지원 가능. Enterprise 신청 필요. (현 A안의 근본 해결책)
- **GARMIN-LOCAL-REUSE**: `garmin_local_sync.py` — tokenstore에 만료되지 않은 OAuth2 토큰(`expires_at > now+300`)이 있으면 로그인 생략하고 바로 VPS 업로드. tokenstore 경로 결정 로직을 `_garmin_login()` → `main()`으로 이동 필요.
- **GARMIN-B**: SSH 역방향 터널 방식 — 로컬 SOCKS5 데몬 + `ssh -R` + `HTTPS_PROXY`. 전체기간 sync, 백그라운드 sync 가능. 상세: `v0.3/data/garmin-ip-block-research.md`

## v0.4+
- **Phase 7**: UI 재설계 (views_activities_table.py → activity_service 전환 포함)
- **[METRIC] shape_10k / shape_half**: 거리별 Race Shape 메트릭 신규 추가. `MarathonShapeCalculator` 방식과 동일하게 daily-scope Calculator 구현 (10K: Midgley 가중치, Half: Schmid 가중치). `render_race_shape_trio` 3거리 카드 복원.
- [ ] React Native 모바일 앱
- [ ] CalDAV 캘린더 연동 + Garmin workout sync
- [ ] ML 기반 TQI/PLTD 메트릭
- [ ] Genspark AI 연동 (manual B-mode + automated A-mode)
- **AI-MCP-SERVER**: RunPulse MCP 서버 구현 — Claude Desktop 등 외부 앱에서 러닝 데이터 조회
- **AI-TOOL-EXPAND**: tool 추가 후보 — get_training_recommendation, get_injury_risk_detail, get_shoe_stats
- **AI-STREAMING**: AI 응답 스트리밍 (SSE) — 체감 응답 속도 개선
- **AI-CONTEXT-SUMMARY**: 장기 대화 요약 저장 — 최근 6개 이력 제한 극복

## 언젠가
- [ ] 다국어 지원
- [ ] 다중 사용자
- [ ] Strava segment 분석

## 콜드 스타트 구현 시 재설계 (2026-10-08 사용자 결정)
Phase 4-5에서 보류한 항목은 현재 설계를 확장하지 않고, 콜드 스타트(첫 사용자 온보딩·신규 계정) 구현 때 다시 설계해서 진행한다.
- **DATA-DISCONNECT-DELETE**: 데이터 삭제 해제(`keep_data:false`) — cascade 인지 소스별 삭제 헬퍼 필요(활동·파생 지표·source_payloads·FK)
- **DATA-GARMIN-CONNECT-V2**: Garmin v2 연결(이메일/비밀번호·토큰 저장·2단계 인증 인증 흐름 재작성). 현재는 기존 `/connect/garmin` 링크
- 관련: ADR-026(v0.3/data/decisions.md), IMPL-PROGRESS Phase 4-5/4-6

## 조정 제안 트리거 재검토 (2026-10-11 사용자 결정)
- **ADJ-READINESS-VOTE**: 하향 트리거 AND 합의(CRS·ACWR·체크인 피로 2개)에 기존 준비도(readiness) 하향을 '1표'로 셀지는 지금 결정하지 않고(현행: readiness 는 단독 경로 유지), 데이터 분석 또는 ML/백테스트로 효과를 확인한 뒤 결정한다. 참고: `v0.3/data/phase-7-ui-renewal/design-2026-10/bundles/adjustment-signals.md` §3.8, ADJ-13.

## 데이터 내보내기 전체 import (2026-10-11 EXP-6 결정)
- 내보낸 zip(format_version 포함)을 다시 가져오는 전체 import 기능은 이번 범위 밖, 로드맵 등록. 참고: `v0.3/data/phase-7-ui-renewal/design-2026-10/bundles/data-export.md`.

## 주 트리거 순서 재검토 (2026-10-11 ADJ-17 결정)
- 조정 제안 주 트리거 고정 순서(pain > illness > checkin > race > crs > acwr > readiness)는 현재 안전 우선 규칙으로 정했다. 추후 데이터 백테스트·ML 로 순서와 race 위치를 재검토한다(ADJ-READINESS-VOTE 와 함께 분석). 참고: `design-2026-10/bundles/adjustment-signals.md` §3.8.

## 개발용 계정 전환 운영 빌드 분리 (2026-10-14 S3-6 ⑤ 결정)
- 현재는 서버 응답(`/api/v1/dev/users` 404 이면 숨김)으로 판정하며 운영에서 메뉴를 열 때 404 1회가 발생한다. 추후 운영 빌드에서 `DevUserSwitch` 를 제외하는 빌드 분리로 전환. 참고: `design-2026-10/decisions-table.md` S3-6.

## v2 를 메인 URL 로 승격 (2026-10-14 S3-8 답변)
- 추후 v2 를 메인 URL 로 변경(현재 `/v2/` 하위). 변경 시 `spa_static` 의 경로 규칙·manifest `scope`·`start_url`·CSP 표면 분류(`/v2` 접두)를 함께 재검토. 참고: S3-8, S3-10.

## 훈련 방식 원전 확인 (2026-11-29 사용자 결정)
- Hansons 스트렝스 페이스, Higdon 주중 거리표, Pfitzinger 거리표, Daniels T·I 상한과 HR Z2 규칙은 2차 자료·기억 기반(`[?]`)이다. 원전을 확인하면 반영한다. `v0.3/data/phase-7-ui-renewal/DESIGN-PLAN-METHODS.md` §9
