# AGENTS.md - RunPulse

Genspark 등 Claude Code 외의 AI 도구용 안내. 공통 규칙의 원본은 `CLAUDE.md` 와 `.claude/rules/` 이다. 먼저 `CLAUDE.md` 를 읽고, 작업 경로가 규칙 파일 머리의 `paths` 에 해당하면 그 파일도 읽는다. 사람과 대화하며 작업하면 `.claude/session-rules.md`(승인 절차·폴더·운영 주의)도 따른다.

## 지킬 것
- `renew/data-architecture`(운영 소스)에 직접 push 하지 않는다. 작업 브랜치에 push 하고, 병합·운영 반영은 사용자가 지시한다.
- 커밋 메시지에 공동저자·AI 서명 줄을 넣지 않는다.
- `.env`, `config.json`, `data/` 의 비밀·실데이터를 커밋하거나 외부로 보내지 않는다.
- `v0.3/data/phase-7-ui-renewal/` 의 `BACKLOG.md`·`DECISIONS.md` 는 갱신이 끝난 기록이다. 고치지 않는다.
- 전체 테스트는 요청받았을 때만 실행한다.

## 검수만 맡은 경우
코드를 고치지 않고 리포트만 쓴다. `BACKLOG.md` 의 해당 항목을 기준으로 기능 누락, 보안, 테스트를 확인한다.
