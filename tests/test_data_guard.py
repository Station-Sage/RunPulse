"""ADR-082 — 테스트는 실데이터에 닿지 않는다: 경로 격리와 접근 차단."""
import os
import shutil
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests import data_guard

REPO = Path(data_guard.REPO_ROOT)


@pytest.fixture
def blocked():
    """차단된 기록을 돌려주고, 끝나면 지운다(남으면 conftest 가 이 테스트를 실패시킨다)."""
    seen = len(data_guard.violations)
    yield lambda: data_guard.violations[seen:]
    del data_guard.violations[seen:]


def test_data_and_config_paths_point_outside_the_repository():
    from src.db_setup import get_db_path
    from src.utils.config import get_config_path
    from src.utils.user_context import users_root

    for path in (get_db_path("someone"), get_config_path(), get_config_path("someone"), users_root()):
        assert not str(path).startswith(str(REPO) + os.sep), path


# 읽기로만 확인한다 — 가드가 고장 나도 아무것도 만들거나 바꾸지 않는다.
@pytest.mark.parametrize("name", ["data", "data/guard-probe", "config.json", ".env", ".mcp.json"])
def test_opening_protected_paths_is_blocked(name, blocked):
    with pytest.raises(data_guard.DataAccessError):
        open(REPO / name, "rb")
    assert len(blocked()) == 1 and name in blocked()[0]


def test_listing_and_sqlite_connections_are_blocked(blocked):
    with pytest.raises(data_guard.DataAccessError):
        os.listdir(REPO / "data")
    with pytest.raises(data_guard.DataAccessError):
        sqlite3.connect(f"file:{REPO}/data/guard-probe.db?mode=ro", uri=True)
    assert len(blocked()) == 2


def test_relative_path_from_the_repository_root_is_blocked(monkeypatch, blocked):
    monkeypatch.chdir(REPO)
    with pytest.raises(data_guard.DataAccessError):
        open("data/guard-probe", "rb")
    assert blocked()


def test_temporary_folders_named_data_are_allowed(tmp_path, monkeypatch):
    (tmp_path / "tree" / "data" / "users").mkdir(parents=True)
    (tmp_path / "config.json").write_text("{}")
    monkeypatch.chdir(REPO)
    seen = len(data_guard.violations)
    shutil.rmtree(tmp_path / "tree")  # 안에서 `data` 를 폴더 핸들 기준의 이름으로 연다
    assert (tmp_path / "config.json").read_text() == "{}"
    assert data_guard.protected(REPO / "src" / "serve.py") is None
    assert data_guard.violations[seen:] == []


def test_blocked_access_fails_the_session_even_if_swallowed(blocked):
    try:
        os.listdir(REPO / "data")
    except Exception:  # noqa: BLE001 — 앱 코드가 삼키는 경우
        pass
    session = SimpleNamespace(exitstatus=0)
    sys.modules["tests.conftest"].pytest_sessionfinish(session, 0)
    assert blocked() and session.exitstatus == 1
