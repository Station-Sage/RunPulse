"""정합성 검증용 파서(DDL·DB 스키마·설계문서)와 DB 기반 검사 — check_data_consistency 에서 분리."""
import re
import sqlite3
from pathlib import Path

from src.utils.metric_registry import METRIC_CATEGORIES

ROOT = Path(__file__).resolve().parent.parent


# ─────────────────────────────────────────────
# 1. DDL 파싱
# ─────────────────────────────────────────────

def parse_ddl_tables() -> dict[str, list[str]]:
    """db_setup.py에서 테이블명 → 컬럼명 리스트."""
    path = ROOT / "src" / "db_setup.py"
    text = path.read_text(encoding="utf-8")
    tables = {}
    pattern = re.compile(
        r'CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+(\w+)\s*\((.*?)\);',
        re.DOTALL | re.IGNORECASE
    )
    for m in pattern.finditer(text):
        tname = m.group(1)
        cols = []
        for line in m.group(2).split('\n'):
            line = line.strip()
            if not line or line.startswith('--'):
                continue
            if re.match(r'^(UNIQUE|FOREIGN|CHECK|CONSTRAINT|PRIMARY KEY)\b', line, re.IGNORECASE):
                continue
            col_match = re.match(r'^(\w+)\s+(INTEGER|TEXT|REAL|BLOB|BOOLEAN)', line, re.IGNORECASE)
            if col_match:
                cols.append(col_match.group(1))
        tables[tname] = cols
    return tables


# ─────────────────────────────────────────────
# 2. 실제 DB 스키마
# ─────────────────────────────────────────────

def parse_db_schema(db_path: str) -> dict[str, list[str]] | None:
    """SQLite DB에서 테이블명 → 컬럼명 리스트."""
    p = Path(db_path)
    if not p.exists():
        return None
    conn = sqlite3.connect(str(p))
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = {}
    for (tname,) in cursor.fetchall():
        cursor.execute(f"PRAGMA table_info({tname})")
        tables[tname] = [row[1] for row in cursor.fetchall()]
    conn.close()
    return tables


# ─────────────────────────────────────────────
# 3. 설계문서 카테고리 파싱
# ─────────────────────────────────────────────

def parse_arch_categories() -> dict[str, str]:
    """architecture.md에서 카테고리 목록 추출."""
    path = ROOT / "v0.3" / "data" / "architecture.md"
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    cats = {}
    # "카테고리": "설명" 또는 | `카테고리` | 설명 | 패턴
    for m in re.finditer(r'["|`](\w+)["|`]\s*[:│|]\s*["|]?([^"|,\n]+)', text):
        key = m.group(1).strip()
        val = m.group(2).strip()
        if key in METRIC_CATEGORIES or key.startswith("rp_"):
            cats[key] = val
    return cats


def _check_adj_accepted(db_path: str) -> list[tuple[str, str]]:
    """Check 20: planned_workouts.adj_accepted ⇔ accepted plan_adjustments 존재(v40 불변식) 불일치 0."""
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    except sqlite3.Error:
        return []
    try:
        if not any(r[1] == "adj_accepted" for r in conn.execute("PRAGMA table_info(planned_workouts)")):
            return []
        n = conn.execute(
            "SELECT COUNT(*) FROM planned_workouts w WHERE w.adj_accepted <> "
            "(EXISTS (SELECT 1 FROM plan_adjustments a WHERE a.workout_id = w.id AND a.decision='accepted'))"
        ).fetchone()[0]
    except sqlite3.Error as e:
        return [("🟠", f"adj_accepted 검사 실패: {e}")]
    finally:
        conn.close()
    if n:
        return [("🔴", f"adj_accepted 불일치 {n}건 (accepted plan_adjustments 와 어긋남)")]
    return [("✅", "adj_accepted: accepted plan_adjustments 와 일치")]


def _check_group_once(db_path: str) -> list[tuple[str, str]]:
    import sqlite3
    from src.utils.metric_groups import SEMANTIC_GROUPS
    out: list[tuple[str, str]] = []
    conn = sqlite3.connect(db_path)
    try:
        stray = conn.execute(
            "SELECT COUNT(DISTINCT scope_id) FROM metric_store WHERE scope_type='activity'"
            " AND provider LIKE 'runpulse%'"
            " AND CAST(scope_id AS INTEGER) NOT IN (SELECT id FROM v_canonical_activities)").fetchone()[0]
        if stray:
            out.append(("🟠", f"RunPulse activity 행이 캐노니컬이 아닌 사본 {stray}개에 있음 — engine.prune_noncanonical_runpulse"))
        else:
            out.append(("✅", "RunPulse activity 계산: 그룹당 1개(캐노니컬만)"))
        present = {(m, p) for m, p in conn.execute(
            "SELECT DISTINCT metric_name, provider FROM metric_store")}
        missing = sorted(f"{g}:{m}@{p}" for g, d in SEMANTIC_GROUPS.items() for m, p in d["members"]
                         if (m, p) not in present)
        if missing:
            out.append(("🟡", f"SEMANTIC_GROUPS 멤버가 metric_store에 없음 {len(missing)}개 — {', '.join(missing[:12])}"))
        else:
            out.append(("✅", "SEMANTIC_GROUPS 멤버 전부 metric_store에 실재"))
    finally:
        conn.close()
    return out
