# AI 코치 엔진 이미지 (ADR-083). target: engine(claude_queue 워커), proxy(api.anthropic.com 만 통과).
# 앱 코드는 이미지에 넣지 않는다 — compose 가 src/ 를 읽기 전용으로 연결한다. 워커와 MCP 서버는 표준 라이브러리만 쓴다.
ARG PYTHON_IMAGE=python:3.12-slim-bookworm
ARG NODE_VERSION=24.21.0
# Claude Code 를 올릴 때는 이 값을 바꾸고 다시 빌드한다(컨테이너 안에서 자동 업데이트하지 않는다).
ARG CLAUDE_VERSION=2.1.332

FROM node:${NODE_VERSION}-bookworm-slim AS cli
ARG CLAUDE_VERSION
# 설치 스크립트가 네이티브 실행 파일을 연결하므로 이 패키지만 스크립트를 허용한다(버전 고정).
RUN npm install -g --no-audit --no-fund --allow-scripts=@anthropic-ai/claude-code \
    "@anthropic-ai/claude-code@${CLAUDE_VERSION}"

FROM ${PYTHON_IMAGE} AS proxy
COPY proxy.py /opt/ai/proxy.py
USER 10002:10002
CMD ["python3", "-I", "/opt/ai/proxy.py"]

FROM ${PYTHON_IMAGE} AS engine
COPY --from=cli /usr/local/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe /usr/local/bin/claude
# 앱 컨테이너·호스트와 같은 uid — DB 와 WAL 의 소유권이 어긋나지 않게 한다.
RUN useradd --uid 1001 --user-group --create-home --shell /usr/sbin/nologin engine && claude --version
ENV PYTHONPATH=/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/home/engine
WORKDIR /app
USER 1001:1001
CMD ["python3", "-m", "src.ai_worker.main"]
