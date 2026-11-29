# RunPulse

Garmin·Strava·Intervals.icu·Runalyze 의 러닝·건강 데이터를 통합해 분석하고 훈련을 돕는 개인용 웹앱.

## 기능
- 4개 소스 동기화와 활동 중복 묶기, 소스별 값 비교
- 자체 지표: 훈련 부하, 준비도, 부상 위험, 레이스 예측 등
- 훈련 계획 생성·조정, AI 코치
- SvelteKit 화면(`/v2/`)과 Flask API

## 구성
    src/        Flask 앱: api, services, sync, metrics, training, ai
    frontend/   SvelteKit 화면
    scripts/    운영 도구, 문서 검사, 관제 콘솔
    tests/      pytest
    v0.3/data/  설계 문서와 결정 기록

## 실행 (Docker)
    cp config.json.example config.json      # 값 채우기
    # .env 파일 준비 (docker-compose.yml 의 env_file)
    docker compose up -d --build
    cd frontend && npm ci && npm run build

포트와 마운트는 `docker-compose.yml` 을 참고한다.

## 개발
    python3 -m venv <venv> && <venv>/bin/pip install -r requirements.txt pytest
    <venv>/bin/python -m pytest tests/<대상>
    cd frontend && npm run check && npm run test:unit

## 문서
- 설치 `docs/install-guide.md`, API 연동 `docs/setup-apis.md`, 사용법 `docs/usage.md`
- 설계 결정 `v0.3/data/decisions.md`, 구조 `v0.3/data/architecture.md`, 지표 `v0.3/data/metric_dictionary.md`
- 개발 규칙 `CLAUDE.md`
