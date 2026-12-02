"""GET /ops/status — 로컬 전용 관문, 인증 미들웨어 예외(legacy·registry), 실제 앱 조립 (ADR-086)."""
from __future__ import annotations

import pytest
from flask import Flask, g

from src.auth import cf_jwt, identify
from src.auth.public_paths import is_public
from src.web import auth_cf as auth_cf_module
from src.web.app import create_app
from src.web.ops_status import STATUS_PATH, is_local_request, ops_status_bp
from src.utils.user_context import get_current_user_id, users_root

LOCAL = {"REMOTE_ADDR": "127.0.0.1"}


def bare_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = "x"
    app.config["TESTING"] = True
    app.register_blueprint(ops_status_bp)
    return app


@pytest.fixture
def client():
    with bare_app().test_client() as c:
        yield c


# ── 관문 ─────────────────────────────────────────────────────────────────────

def test_a_local_call_gets_the_status_as_uncached_json(client):
    r = client.get(STATUS_PATH, environ_overrides=LOCAL)
    assert r.status_code == 200 and r.headers["Cache-Control"] == "no-store"
    body = r.get_json()
    assert body["ok"] is True and set(body) >= {"commit", "head", "schema_version", "db_versions", "busy", "threads"}


@pytest.mark.parametrize("addr", ["127.0.0.1", "127.9.9.9", "::1", "172.17.0.1", "172.31.255.254", "10.1.2.3",
                                  "192.168.0.9", "fd00::1", "::ffff:172.17.0.1", "::ffff:127.0.0.1"])
def test_loopback_and_private_addresses_are_allowed(client, addr):
    assert client.get(STATUS_PATH, environ_overrides={"REMOTE_ADDR": addr}).status_code == 200


@pytest.mark.parametrize("addr", [
    "203.0.113.5", "192.0.2.1", "198.51.100.1",  # 문서용 대역(파이썬 is_private 는 사설로 본다)
    "8.8.8.8", "100.64.0.1", "172.32.0.1", "172.15.255.255", "169.254.1.1", "0.0.0.0", "240.0.0.1", "2001:db8::1",
    "::ffff:8.8.8.8", "not-an-ip", ""])
def test_other_addresses_get_a_404(client, addr):
    assert client.get(STATUS_PATH, environ_overrides={"REMOTE_ADDR": addr}).status_code == 404


@pytest.mark.parametrize("header", [
    "Cf-Ray", "CF-Connecting-IP", "Cf-Access-Jwt-Assertion", "Cf-Access-Authenticated-User-Email", "Cf-Visitor",
    "cf-ipcountry", "X-Forwarded-For", "X-Forwarded-Host", "X-Real-Ip", "Forwarded", "True-Client-IP"])
def test_a_cloudflare_or_proxy_header_makes_it_not_local_even_from_a_private_address(client, header):
    r = client.get(STATUS_PATH, headers={header: "x"}, environ_overrides=LOCAL)
    assert r.status_code == 404


def test_the_refusal_looks_like_any_unknown_path(client):
    refused = client.get(STATUS_PATH, headers={"Cf-Ray": "1"}, environ_overrides=LOCAL)
    unknown = client.get("/ops/nothing-here", headers={"Cf-Ray": "1"}, environ_overrides=LOCAL)
    assert (refused.status_code, refused.data) == (unknown.status_code, unknown.data)


def test_only_get_is_served_and_the_guard_function_needs_a_request():
    with bare_app().test_request_context(STATUS_PATH, environ_overrides=LOCAL):
        assert is_local_request() is True
    with bare_app().test_client() as c:
        assert c.post(STATUS_PATH, environ_overrides=LOCAL).status_code == 405


# ── 인증 미들웨어 예외 ───────────────────────────────────────────────────────

def test_the_public_path_list_has_exactly_this_path_and_no_prefix_match():
    assert is_public("GET", "/ops/status")
    assert not is_public("GET", "/ops/status/") and not is_public("GET", "/ops/other") and not is_public(
        "GET", "/ops/statusx")


@pytest.fixture
def legacy_prod(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setattr(auth_cf_module, "_IS_PRODUCTION", True)
    app = bare_app()
    auth_cf_module.init_cf_auth(app)

    @app.get("/data")
    def data():
        return {"ok": True}

    with app.test_client() as c:
        yield c


def test_legacy_mode_serves_the_status_without_identity_but_everything_else_still_needs_it(legacy_prod):
    assert legacy_prod.get(STATUS_PATH, environ_overrides=LOCAL).status_code == 200
    assert legacy_prod.get("/data", environ_overrides=LOCAL).status_code == 401
    through_cloudflare = {"CF-Access-Authenticated-User-Email": "alice@example.com"}
    assert legacy_prod.get("/data", headers=through_cloudflare, environ_overrides=LOCAL).status_code == 200
    # 로그인한 사용자라도 Cloudflare 를 거쳤으면 이 주소는 404
    assert legacy_prod.get(STATUS_PATH, headers=through_cloudflare, environ_overrides=LOCAL).status_code == 404


@pytest.fixture
def registry_prod(isolated_users_root, monkeypatch):
    monkeypatch.setenv("AUTH_MODE", "registry")
    monkeypatch.setattr(identify, "_IS_PRODUCTION", True)
    monkeypatch.setattr(cf_jwt, "verify", lambda t: {"sub": "s1", "email": "alice@example.com"} if t == "tok"
                        else (_ for _ in ()).throw(cf_jwt.CfJwtError("bad")))
    app = bare_app()
    identify.init_registry_auth(app)

    @app.get("/data")
    def data():
        return {"state": g.auth_state, "uid": get_current_user_id()}

    with app.test_client() as c:
        yield c


def test_registry_mode_serves_the_status_anonymously_and_keeps_401_elsewhere(registry_prod):
    assert registry_prod.get(STATUS_PATH, environ_overrides=LOCAL).status_code == 200
    assert registry_prod.get("/data", environ_overrides=LOCAL).status_code == 401
    assert registry_prod.get(STATUS_PATH, headers={"Cf-Access-Jwt-Assertion": "tok"},
                             environ_overrides=LOCAL).status_code == 404


# ── 실제 앱 조립 ─────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def real_app():
    a = create_app()
    a.config["TESTING"] = True
    return a


def test_the_real_app_registers_it_as_a_get_only_route(real_app):
    rules = [(r.rule, sorted(r.methods - {"HEAD", "OPTIONS"})) for r in real_app.url_map.iter_rules()
             if r.rule == STATUS_PATH]
    assert rules == [(STATUS_PATH, ["GET"])]


def test_the_real_app_in_production_answers_locally_creates_no_user_data_and_keeps_auth(real_app, monkeypatch):
    monkeypatch.setattr(auth_cf_module, "_IS_PRODUCTION", True)
    before = sorted(p.name for p in users_root().glob("*")) if users_root().is_dir() else []
    with real_app.test_client() as c:
        r = c.get(STATUS_PATH, environ_overrides=LOCAL)
        assert r.status_code == 200 and r.get_json()["schema_version"] > 0
        assert c.get("/api/v1/auth/session", environ_overrides=LOCAL).status_code in (200, 401)  # 기존 공개 경로는 그대로
        assert c.get("/api/v1/data/sync/state", environ_overrides=LOCAL).status_code == 401  # 인증이 필요한 경로
        assert c.get(STATUS_PATH, headers={"Cf-Ray": "abc"}, environ_overrides=LOCAL).status_code in (401, 404)
    after = sorted(p.name for p in users_root().glob("*")) if users_root().is_dir() else []
    assert after == before


def test_the_real_app_reports_the_commit_the_process_loaded(real_app):
    from src.web import ops_status
    assert ops_status.capture_loaded() == ops_status._loaded
    with real_app.test_client() as c:
        body = c.get(STATUS_PATH, environ_overrides=LOCAL).get_json()
    assert body["commit"] == ops_status._loaded["commit"] and set(body["busy"]) == {
        "sync", "recompute", "ai_queued", "ai_running"}
