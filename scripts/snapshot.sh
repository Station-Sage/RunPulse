#!/usr/bin/env bash
# RunPulse DB 스냅샷 — VACUUM 후 gzip 백업.
#
# 사용법:
#   ./scripts/snapshot.sh
#   ./scripts/snapshot.sh --db-path /path/to/custom.db
#
# 출력: data/backups/runpulse_initial_YYYYMMDD.db.gz
#       같은 폴더에 coach.db(대화·AI 작업 기록)가 있으면 runpulse_initial_coach_YYYYMMDD.db.gz 도 만든다.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

DB_PATH=""
BACKUP_DIR="$PROJECT_ROOT/data/backups"

# 인자 파싱
while [[ $# -gt 0 ]]; do
  case "$1" in
    --db-path)
      DB_PATH="$2"
      shift 2
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 1
      ;;
  esac
done

# 기본 DB 경로 결정
if [[ -z "$DB_PATH" ]]; then
  DB_PATH="$PROJECT_ROOT/data/users/default/running.db"
fi

if [[ ! -f "$DB_PATH" ]]; then
  echo "ERROR: DB not found: $DB_PATH" >&2
  exit 1
fi

# 백업 디렉토리 생성
mkdir -p "$BACKUP_DIR"

DATE_STR=$(date +%Y%m%d)
BACKUP_FILE="$BACKUP_DIR/runpulse_initial_${DATE_STR}.db.gz"

echo "Snapshot: $DB_PATH → $BACKUP_FILE"

TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT

# snapshot <원본 DB> <출력 gz> — 임시 파일에 VACUUM 후 압축
snapshot() {
  echo "  VACUUM... $1"
  sqlite3 "$1" "VACUUM INTO '$TMP_DIR/$(basename "$2" .gz)';"
  gzip -c "$TMP_DIR/$(basename "$2" .gz)" > "$2"
  echo "  Done: $2 ($(du -sh "$2" | cut -f1))"
}

snapshot "$DB_PATH" "$BACKUP_FILE"

COACH_DB="$(dirname "$DB_PATH")/coach.db"
if [[ "$(basename "$DB_PATH")" == "running.db" && -f "$COACH_DB" ]]; then
  snapshot "$COACH_DB" "$BACKUP_DIR/runpulse_initial_coach_${DATE_STR}.db.gz"
fi
