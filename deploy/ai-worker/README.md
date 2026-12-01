# AI 코치 엔진 컨테이너 (ADR-083)

`docker-compose.yml` 의 `ai-engine`(코치 엔진 `src.ai_worker` + 그것이 띄우는 MCP 서버)과 `ai-proxy`.
명령은 앱 폴더에서 실행한다.

| 파일 | 내용 |
|---|---|
| `Dockerfile` | 두 이미지(engine, proxy). Claude Code 버전은 `CLAUDE_VERSION` |
| `proxy.py` | `api.anthropic.com:443` 만 통과시키는 CONNECT 프록시 |
| `runpulse-ai-engine.apparmor` | 접근 규칙 — 앱 폴더에서는 `src`(읽기)·`running.db`(읽기)·`coach.db`(쓰기)만 |

## 설치
1. 접근 규칙(관리자 권한, 한 번 + 파일을 고칠 때마다)

       sudo install -m 644 deploy/ai-worker/runpulse-ai-engine.apparmor /etc/apparmor.d/runpulse-ai-engine
       sudo apparmor_parser -r /etc/apparmor.d/runpulse-ai-engine

2. 토큰 — `claude setup-token` 으로 발급해 **토큰 한 줄만** `~/.config/runpulse-ai/claude-token` 에 저장(폴더 700, 파일 600).
3. 대상 사용자 — git 밖 `docker-compose.override.yml` 의 `services:` 아래에 추가(`<uid>` 는 `data/users/` 의 폴더 이름, 한 명).

       ai-engine:
         environment:
           CQ_UIDS: "<uid>"
         volumes:
           - type: bind
             source: ./data/users/<uid>
             target: /app/data/users/<uid>
             bind: {create_host_path: false}

4. 시작

       docker compose config -q
       docker compose build ai-engine ai-proxy
       docker compose up -d --no-build ai-proxy ai-engine

## 운영
- 상태·로그: `docker compose ps`, `docker logs --since 10m runpulse-ai-engine-1`, 접속 기록 `docker logs runpulse-ai-proxy-1`
- 코드 반영: `docker restart runpulse-ai-engine-1` (앱 웹과 달리 저장만으로 반영되지 않는다)
- 토큰 교체: 파일을 바꾼 뒤 `docker compose up -d --no-build --force-recreate ai-engine`
- Claude Code 올리기: `CLAUDE_VERSION` 변경 → `build ai-engine` → `up -d --no-build ai-engine`
- 시작하지 않을 때: 로그의 `preflight failed:` 사유. `apparmor` 오류면 설치 1 을 확인한다.
  `coach_db_not_ready` 면 앱(웹)이 대화 저장소 이전을 아직 못 끝낸 것이다(앱 로그의 `마이그레이션 실패`).

## DB (ADR-085)
- `running.db` — 코치 엔진·MCP 서버는 읽기만 한다.
- `coach.db` — 대화·전송 동의·AI 작업 기록. 앱(웹)과 코치 엔진이 쓴다. 백업은 두 파일을 함께 한다.
- 앱(웹)이 판 53 으로 올릴 때 7개 표를 옮기고 `running.db` 에는 `<표>_pre_coach` 로 남긴다. **옮기는 동안 코치 엔진은 꺼 둔다.**
- 대화 저장소 분리 전 코드로 되돌리기: 앱(웹)·코치 엔진을 끄고 `scripts/coach_db_rollback.py`, 코드를 되돌린 뒤 옛 접근 규칙을 다시 설치한다.

## 대화 세션의 MCP
앱 폴더의 대화형 Claude 세션도 컨테이너에서 MCP 서버를 띄운다. 설정은 홈(local 범위)에 저장돼 앱 컨테이너가 바꿀 수 없다.
`APP` 은 앱 폴더의 절대 경로, `U` 는 사용자 폴더 이름. 앱 폴더에서 한 번 실행한다.

    claude mcp add --scope local runpulse -- docker run --rm -i --init --network none --read-only --tmpfs /tmp \
      --cap-drop ALL --security-opt no-new-privileges --security-opt apparmor=runpulse-ai-engine \
      --memory 512m --pids-limit 64 \
      --mount type=bind,source=$APP/src,target=/app/src,readonly \
      --mount type=bind,source=$APP/data/users/$U,target=/app/data/users/$U \
      --env RUNPULSE_USER_ID=$U runpulse-ai-engine python3 -m src.mcp_server

저장소의 `.mcp.json` 은 두지 않고, `.claude/settings.local.json` 의 `enabledMcpjsonServers` 를 비운다(이름만으로 자동 승인되지 않게).

## 되돌리기 (호스트 실행)
    docker compose stop ai-engine ai-proxy
    systemctl --user enable --now runpulse-ai-worker     # 유닛 원본 deploy/runpulse-ai-worker.service

코드는 호스트 실행에서도 동작한다(토큰 파일 설정이 없으면 서버의 Claude 로그인을 쓴다).
