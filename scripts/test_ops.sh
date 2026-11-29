#!/usr/bin/env bash
# 관제 콘솔·감사 서비스·오토파일럿 테스트만 실행 (전체 스위트는 커밋·병합 직전에만). 인자는 pytest 로 전달.
cd "$(dirname "$0")/.." || exit 1
# 운영 앱 폴더(RunPulse)에는 호스트 .venv 가 없다 — 콘솔 배포 게이트는 OPS_PYTHON 으로 인터프리터를 넘긴다.
py="${OPS_PYTHON:-.venv/bin/python}"
files=$(grep -rlE "scripts[./](audit|autopilot|console)" tests --include='test_*.py' | sort)
exec "$py" -m pytest $files -q "$@"
