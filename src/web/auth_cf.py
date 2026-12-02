"""Cloudflare Zero Trust 헤더 기반 사용자 식별 미들웨어.

Cloudflare Zero Trust가 외부 인증(GitHub/Google 로그인)을 담당하고,
인증된 요청에 CF-Access-Authenticated-User-Email 헤더를 추가한다.
Flask는 이 헤더를 읽어 session["user_id"]를 세팅하는 역할만 수행한다.

APP_ENV:
  - "production": CF 헤더 필수. 헤더 없으면 401 반환. KEY 없으면 앱 시작 거부.
  - "development" (기본값): CF 헤더 없으면 DEV_USER_ID 환경변수 또는 "default" 사용.
"""

from __future__ import annotations

import logging
import os

from flask import Flask, Response, request, session

from src.utils.user_context import InvalidUserId, validate_uid

from .request_guard import forbidden_response

log = logging.getLogger(__name__)
security_log = logging.getLogger("runpulse.security")

_CF_EMAIL_HEADER = "CF-Access-Authenticated-User-Email"
_SESSION_KEY = "user_id"
_APP_ENV = os.environ.get("APP_ENV", "development").lower()
_IS_PRODUCTION = _APP_ENV == "production"


def _reject_uid(source: str, exc: InvalidUserId) -> Response:
    """uid 규칙 위반(V1-20) — 세션에 기록하지 않고 403 + 마스킹 보안 로그. default 로 폴백하지 않는다."""
    security_log.warning("[auth_cf] uid 규칙 위반 (source=%s, value=%s, path=%s)", source, exc.masked, request.path)
    return forbidden_response("FORBIDDEN_USER", "허용되지 않는 사용자 식별자입니다.")


def _get_dev_user_id() -> str:
    """개발 환경 fallback user_id. DEV_USER_ID 환경변수 우선, 없으면 'default'."""
    return os.environ.get("DEV_USER_ID", "default")


def _load_svc_token() -> tuple[str, str, str]:
    """루트 config에서 CF 서비스 토큰 자격증명을 읽어 반환 (요청별 동적 로딩)."""
    try:
        from src.utils.config import load_config
        cfg = load_config(user_id="default")
        cf = cfg.get("cf", {})
        svc_user = cfg.get("garmin", {}).get("email", "service")
        return cf.get("service_client_id", ""), cf.get("service_client_secret", ""), svc_user
    except Exception:
        return "", "", "service"


def init_cf_auth(app: Flask, config: dict | None = None) -> None:
    """Flask 앱에 CF 헤더 기반 사용자 식별 before_request 훅 등록.

    CF 서비스 토큰은 요청마다 루트 config에서 동적으로 로드하므로
    설정 변경 후 서버 재시작이 불필요하다.

    Args:
        app: Flask 앱 인스턴스.
        config: 사용하지 않음 (하위 호환 유지용).
    """
    from src.auth import auth_mode
    if auth_mode() == "registry":
        from src.auth.identify import init_registry_auth
        init_registry_auth(app)
        log.info("[auth_cf] AUTH_MODE=registry — CF JWT 검증 + 계정 레지스트리")
        return

    if _IS_PRODUCTION:
        log.info("[auth_cf] production 모드: CF 헤더 필수 (서비스 토큰 동적 로딩)")
    else:
        fallback = _get_dev_user_id()
        log.warning(
            "[auth_cf] development 모드: CF 헤더 없으면 '%s' 사용 (로컬 개발 전용)",
            fallback,
        )

    @app.before_request
    def _identify_user() -> Response | None:
        """CF 헤더에서 이메일을 읽어 session["user_id"] 세팅."""
        # 캘린더 구독 공개 경로: 토큰 인증, 세션·쿠키 미사용 (CF Access Bypass 대상)
        if request.path.startswith("/feeds/cal/"):
            return None
        # 원격 MCP: Bearer 토큰이 유일한 신원. 세션·쿠키·CF 서비스 토큰 우회를 타지 않는다(정확 일치만).
        if request.path in ("/mcp", "/mcp/"):
            return None
        # 배포 적용기의 로컬 전용 상태 주소: 신원이 없다. 자체 관문(src/web/ops_status.py)이 Cloudflare·바깥 주소를 404 로 막는다.
        if request.path == "/ops/status":
            return None
        # 이미 세션에 user_id가 있으면 매 요청마다 헤더 재파싱 불필요 — 단, 저장값이 규칙 위반이면
        # (규칙 도입 전 세션 우회 방지, V1-20) 세션 키를 지우고 403. 다음 요청은 CF 헤더로 다시 식별된다.
        if _SESSION_KEY in session:
            try:
                validate_uid(session[_SESSION_KEY])
            except InvalidUserId as exc:
                session.pop(_SESSION_KEY, None)
                return _reject_uid("session", exc)
            return None

        email = request.headers.get(_CF_EMAIL_HEADER, "").strip()
        if email:
            try:
                validate_uid(email)
            except InvalidUserId as exc:
                return _reject_uid("cf_email", exc)
            session.permanent = True
            session[_SESSION_KEY] = email
            log.debug("[auth_cf] 사용자 식별: %s", email)
            return None

        # CF Zero Trust는 서비스 토큰 헤더를 엣지에서 검증 후 제거하고 전달한다.
        # /api/garmin/local-sync는 body의 sync_key로 2차 인증하므로 여기서 건너뜀.
        if request.path == "/api/garmin/local-sync" and request.method == "POST":
            log.debug("[auth_cf] /api/garmin/local-sync — sync_key 인증으로 위임")
            return None

        # CF 서비스 토큰 바이패스 (localhost 직접 호출 등 CF 미경유 경로용)
        svc_id, svc_secret, svc_user = _load_svc_token()
        if svc_id:
            req_id = request.headers.get("CF-Access-Client-Id", "")
            req_secret = request.headers.get("CF-Access-Client-Secret", "")
            if req_id == svc_id and req_secret == svc_secret:
                try:
                    validate_uid(svc_user)
                except InvalidUserId as exc:
                    return _reject_uid("svc_user", exc)
                session.permanent = True
                session[_SESSION_KEY] = svc_user
                log.debug("[auth_cf] 서비스 토큰 인증 성공 (user=%s)", svc_user)
                return None

        if _IS_PRODUCTION:
            log.warning(
                "[auth_cf] production 환경에서 CF 헤더 없음 (path=%s). 401 반환.",
                request.path,
            )
            # E-03: 화면 요청은 로그인 안내 HTML, /api/ 는 JSON 봉투
            from .auth_required import auth_required_response
            return auth_required_response(
                "AUTH_REQUIRED", "로그인 정보가 확인되지 않았어요. 다시 시도하면 로그인 화면으로 이동해요.",
                registry_mode=False,
            )

        # 개발 환경 fallback
        fallback = _get_dev_user_id()
        try:
            validate_uid(fallback)
        except InvalidUserId as exc:
            return _reject_uid("dev_user_id", exc)
        session.permanent = True
        session[_SESSION_KEY] = fallback
        return None


def get_current_user_email() -> str | None:
    """현재 요청의 CF 인증 이메일 반환. 없으면 None."""
    return request.headers.get(_CF_EMAIL_HEADER, "").strip() or None
