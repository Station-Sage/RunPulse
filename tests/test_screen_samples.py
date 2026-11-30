"""scripts/synth_smoke/screen_samples — 화면 점검이 여는 주소의 샘플 값. 스키마·화면이 바뀌면 여기서 깨진다."""
import re
import sqlite3
from pathlib import Path

from scripts.synth_smoke.screen_samples import DEFAULTS, SQL
from scripts.synth_smoke.seed_synth import seed

ROUTES = Path(__file__).resolve().parents[1] / "frontend" / "src" / "routes"


def _screens():
    return ["/" + page.parent.relative_to(ROUTES).as_posix() for page in ROUTES.rglob("+page.svelte")]


def test_every_sample_query_runs_on_synth_db(tmp_path):
    db = tmp_path / "synth.db"
    seed(db)
    conn = sqlite3.connect(db)
    try:
        for sql in SQL.values():
            conn.execute(sql).fetchone()  # 테이블·컬럼이 없으면 OperationalError
    finally:
        conn.close()


def test_every_dynamic_segment_has_a_default():
    names = {name for screen in _screens() for name in re.findall(r"\[(\w+)\]", screen)}
    assert names and names <= set(DEFAULTS)


def test_every_query_points_at_an_existing_screen():
    screens = _screens()
    for prefix, name in SQL:
        assert any(s.startswith(prefix) and f"[{name}]" in s for s in screens), (prefix, name)
