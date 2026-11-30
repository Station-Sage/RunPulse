"""pytest 공통 fixture — v0.3 스키마.

테스트는 실데이터를 쓰지 않는다 (ADR-082): 데이터·설정 경로는 세션 임시 루트이고, 저장소의 data/·config.json·.env·
.mcp.json 에 닿으면 실패한다(`tests/data_guard.py`). DB 는 db_conn(인메모리)이나 tmp_path 를 쓴다.
"""

import sqlite3

import pytest

from tests import data_guard

# 테스트 모듈이 import 되기 전에: 가드를 걸고 경로를 임시 루트로 돌린다.
data_guard.install()
data_guard.isolate()

from src.db_setup import create_tables, migrate_db  # noqa: E402

# Origin 관문(SRV 2.1)은 운영 기본이 observe 지만 테스트는 enforce 최종 상태로 돌린다 —
# 쓰기 요청을 보내는 test_client 호출은 `Origin: http://localhost`(test_client 의 url_root)를 붙여야 한다.

@pytest.fixture
def isolated_users_root(tmp_path, monkeypatch):
    """테스트마다 비어 있는 `data/users` — 경로를 조립·생성하는 3곳(db_setup·config·user_context)을 모두 돌린다.

    세션 임시 루트는 테스트끼리 공유한다. 사용자 폴더의 유무를 따지는 테스트(CF 헤더 사용자로 create_app 요청 등)는
    이걸 쓴다. 반환은 tmp 의 `data/users`.
    """
    import src.db_setup as dbs
    import src.utils.config as cfg
    import src.utils.user_context as uc
    monkeypatch.setattr(dbs, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(cfg, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(uc, "project_root", lambda: tmp_path)
    users = tmp_path / "data" / "users"
    users.mkdir(parents=True)
    return users


@pytest.fixture(autouse=True)
def _no_real_data():
    """코드가 DataAccessError 를 삼켜도 그 테스트를 실패시킨다."""
    seen = len(data_guard.violations)
    yield
    new = data_guard.violations[seen:]
    if new:
        pytest.fail("실데이터 접근: " + "; ".join(new[:5]), pytrace=False)


def pytest_sessionfinish(session, exitstatus):
    """수집 중의 접근처럼 어느 테스트에도 속하지 않은 것까지 세션을 실패시킨다."""
    if data_guard.violations and session.exitstatus == 0:
        session.exitstatus = 1


def pytest_terminal_summary(terminalreporter):
    if data_guard.violations:
        terminalreporter.section("실데이터 접근 (ADR-082)")
        for line in data_guard.violations[:20]:
            terminalreporter.line(line)


@pytest.fixture(autouse=True)
def _origin_guard_enforce(monkeypatch):
    monkeypatch.setenv("ORIGIN_GUARD_MODE", "enforce")
    monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)


# ─────────────────────────────────────────────────────────────────────────────
# 1. 인메모리 (순수 단위 테스트)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def db_conn():
    """인메모리 SQLite DB에 v0.3 테이블 생성 후 연결 반환."""
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys=ON")
    create_tables(conn)
    migrate_db(conn)
    yield conn
    conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# 2. 공통 설정
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_config():
    """테스트용 설정 딕셔너리."""
    return {
        "garmin": {"email": "test@test.com", "password": "testpass"},
        "strava": {
            "client_id": "12345",
            "client_secret": "secret",
            "refresh_token": "rt_test",
            "access_token": "at_test",
            "expires_at": 9999999999,
        },
        "intervals": {"athlete_id": "i12345", "api_key": "apikey_test"},
        "runalyze": {"token": "token_test"},
        "user": {
            "max_hr": 190,
            "threshold_pace_sec_km": 300,
            "rest_hr": 50,
            "weight_kg": 70,
        },
    }


@pytest.fixture(autouse=True)
def _isolated_sync_ledger(tmp_path, monkeypatch):
    """원장(sync_jobs.db)을 테스트별 임시 경로로 격리 — 실 DB 오염 방지."""
    import src.utils.sync_jobs as sj
    monkeypatch.setattr(sj, "_jobs_db_path", lambda uid=None: str(tmp_path / "sync_jobs.db"))
    yield


@pytest.fixture(autouse=True)
def _isolated_ops_db(tmp_path, monkeypatch):
    """전역 ops.db(스케줄러·활동 신호·LLM 사용량)를 테스트별 임시 경로로 격리 + 메모리 상태 초기화."""
    monkeypatch.setenv("OPS_DB_PATH", str(tmp_path / "ops.db"))
    monkeypatch.delenv("SYNC_SCHEDULER", raising=False)
    monkeypatch.delenv("LLM_LIMITS_JSON", raising=False)
    from src.ai import llm_budget
    from src.ops import activity
    activity.recorder.reset()
    llm_budget.reset_for_tests()
    from src.services import heat_forecast
    heat_forecast.clear_cache()
    yield


@pytest.fixture(autouse=True)
def _restore_db_setup_get_db_path():
    """serve_synth.make_app 이 src.db_setup.get_db_path 를 직접 덮어쓰므로 테스트마다 원복한다."""
    import src.db_setup as dbs
    orig = dbs.get_db_path
    yield
    dbs.get_db_path = orig
