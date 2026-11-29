# BACKLOG

열린 항목만 둔다. 항목당 한두 줄이며, 끝나면 지우고 `DONE.md` 에 한 줄 남긴다.
`P7/` = `v0.3/data/phase-7-ui-renewal/`

## NOW

## BUGS

- **[CHECKIN-TODAY]** (판단 필요) 중요: 당일 체크인의 통증·피로가 Today 판정·오늘 세션에 반영되지 않음(기본 조정기 v2. Coach 규칙 답변은 반영). 코드 읽기로 확인, 재현·운영 설정값 미확인. 판정 규칙 변경은 사용자 결정 (오토파일럿 큐 `AUD-7d1e0b`)
- **[DEMO-RELOAD]** `/demo` 전체 새로고침 때 실서버 응답이 섞일 수 있음 (`+layout.ts` installDemo 와 페이지 load 경합)
- **[CRS-OLD]** 2023-09-23~10-28 crs 36건이 같은 값(60.0)으로 남고 재계산에도 갱신 안 됨, 원인 미확인
- **[CWV-MOBILE]** 모바일 LCP 2.5s 초과, metrics 화면 CLS 0.108 → `P7/design-2026-10/cwv-measurement-2026-11.md`

## NEXT

- **[AUTH-MULTIUSER-SYNC]** 가입 개방 전 필수: 운영 24h 관찰, multi 전환 후 스모크, 계정 삭제에 `OpsStore.delete_user` 연결 → `P7/design-2026-11-features/multiuser-sync.md`
- **[PHASE-7-REMAINING]** COROS/Polar 커넥터(미배정), LLM 에이전트 연동(승인 대기), Coach 컨텍스트 패널(미구현, 이 연동에 종속해 보류)
- **[FRS-CIRS-TSB]** (판단 필요) cirs·tsb 신선도 규칙 추가 여부 미결, 지금은 두 항목의 `freshness` 가 비어 있음 → `P7/design-2026-10/decisions-table.md` S4-7 ③
- **[MILESTONE-BACKFILL]** `scripts/backfill_milestones.py` 운영 실행 (`--all-users` dry-run 확인 후 `--apply`)
- **[SHOES-V2]** 운영 DB 반영 확인(코드는 병합됨), Intervals 신발 이름 수집(실계정 API 필요, 지금은 "Intervals 신발 #번호") → `P7/design-2026-11-features/shoes.md`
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
