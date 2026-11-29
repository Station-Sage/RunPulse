# BACKLOG

열린 항목만 둔다. 항목당 한두 줄이며, 끝나면 지우고 `DONE.md` 에 한 줄 남긴다.
`P7/` = `v0.3/data/phase-7-ui-renewal/`

## NOW

- [ ] **[V2-IMPL]** v2 점검 구현: S6(오버레이·오류·접근성·내보내기)까지 기록됨, S7 이후 상태 확인 필요 → `P7/design-2026-10/README.md`, `decisions-table.md`
- [ ] **[V2-AUDIT-INDIV]** v2 개별 버그·개선 161건, 수정은 사용자 지시 시 → `P7/ux-review-2026-10/OPEN-ITEMS.md`

## BUGS

- **[DEMO-RELOAD]** `/demo` 전체 새로고침 때 실서버 응답이 섞일 수 있음 (`+layout.ts` installDemo 와 페이지 load 경합)
- **[CRS-OLD]** 2023-09-23~10-28 crs 36건이 같은 값(60.0)으로 남고 재계산에도 갱신 안 됨, 원인 미확인
- **[CWV-MOBILE]** 모바일 LCP 2.5s 초과, metrics 화면 CLS 0.108 → `P7/design-2026-10/cwv-measurement-2026-11.md`

## NEXT

- **[AUTH-MULTIUSER-SYNC]** 가입 개방 전 필수: 운영 24h 관찰, multi 전환 후 스모크, 계정 삭제에 `OpsStore.delete_user` 연결 → `P7/design-2026-11-features/multiuser-sync.md`
- **[PHASE-7-REMAINING]** COROS/Polar 커넥터(미배정), Coach 컨텍스트 패널, AUDIT-SERVICE-LAYER 1단계·LLM 에이전트 연동(승인 대기)
- **[MILESTONE-BACKFILL]** `scripts/backfill_milestones.py` 운영 실행 (`--all-users` dry-run 확인 후 `--apply`)
- **[ADJUSTER-V2-RETIRE]** 조정기 v2 제거: 보류(추천), v3 제안 이력이 쌓인 뒤 재판단

## 사용자 조치

- **[USER-AUTH-CUTOVER]** 신규가입·다중 인증 공개 전환 → `P7/design-2026-11-auth/README.md` §F
- **[USER-MCP-ENABLE]** 원격 MCP 켜기: CF Access `/mcp` 정책·WAF, `mcp_remote.enabled`, 토큰 발급 후 Claude·Genspark 스모크 (ADR-034)
- **[USER-GARMIN-LIVE]** 운영 실계정 Garmin 연결(MFA 포함) 1회 확인 → `P7/design-2026-11-features/garmin-connect.md`
- **[USER-STRAVA-OAUTH]** v1 제거 후 Strava OAuth 왕복 확인(무료 계정 API 제한으로 미검증)
- **[USER-CALDAV-LIVE]** CalDAV 실계정 연결 테스트(네이버·iCloud, ADR-036)
- **[USER-CAL-FEED]** CF Access 에 `/feeds/cal/*` Bypass 추가 후 구글 캘린더 구독 확인
- **[USER-PUBLIC-SITE]** 랜딩·데모 공개 호스팅과 초대 메일 주소 확인
- **[USER-REPARSE]** 과거 `training_status_day` 재파싱 (운영 DB 쓰기: 승인·백업 후)

## 확인 필요

- 사용자 확인이 남았다고 적혔던 것: v2 S3-10 아이콘·문구, S4·S5 확인 항목, `hrv_weekly_avg` 의미
- 신발(v2): 운영 DB 반영, Intervals 신발 이름 수집, 접근성 기준선
- 훈련 방식: 원전 미확인 수치 `[?]` → `P7/DESIGN-PLAN-METHODS.md`
- 메뉴 드로어 C안(Data 주 탭) 여부
- AI 문구: 활동 상세 첫 열람마다 haiku 1회 호출 비용을 받아들일지
