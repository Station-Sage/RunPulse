"""`GET /ops/status` — 배포 적용기(호스트)가 읽는 **로컬 전용** 상태 주소(ADR-086).

Cloudflare 를 거친 요청(`Cf-*` 헤더)·프록시를 거친 요청·루프백·사설 주소가 아닌 요청은 모두 404 로 돌려 이 주소가 있는지
알리지 않는다. 인증 미들웨어는 이 경로를 건너뛴다(`public_paths`·`auth_cf`·`app._ensure_user_db_migrated`) — 대신 이 관문이
막는다. 응답에는 사용자 식별 값이 없다(`src/ops/status.py`).
"""
from __future__ import annotations

import ipaddress

from flask import Blueprint, abort, jsonify, request

from src.ops import status

STATUS_PATH = "/ops/status"
# 클라이언트가 지울 수 없는 쪽(Cloudflare)과 다른 프록시가 붙이는 헤더 — 하나라도 있으면 로컬 호출이 아니다.
_PROXY_HEADERS = {"x-forwarded-for", "x-forwarded-host", "x-real-ip", "forwarded", "true-client-ip"}
# 로컬로 보는 주소: 루프백, 사설(RFC1918 — docker 브리지 포함), IPv6 루프백·ULA. 파이썬 `is_private` 는 문서용·예약·링크 로컬
# 대역까지 포함해 너무 넓다.
_LOCAL_NETWORKS = tuple(ipaddress.ip_network(n) for n in (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "::1/128", "fc00::/7"))
ops_status_bp = Blueprint("ops_status", __name__)
_loaded: dict | None = None  # 프로세스가 코드를 읽은 때의 폴더 커밋(앱을 만들 때 한 번)


def capture_loaded() -> dict:
    """앱을 만들 때 호출 — 이 프로세스가 읽은 코드의 커밋을 기억한다."""
    global _loaded
    _loaded = status.read_head()
    return _loaded


def is_local_request() -> bool:
    for name in request.headers.keys():
        lowered = name.lower()
        if lowered.startswith("cf-") or lowered in _PROXY_HEADERS:
            return False
    try:
        addr = ipaddress.ip_address(request.remote_addr or "")
    except ValueError:
        return False
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped  # ::ffff:172.17.0.1
    return any(addr in net for net in _LOCAL_NETWORKS if net.version == addr.version)


@ops_status_bp.get(STATUS_PATH)
def ops_status():
    if not is_local_request():
        abort(404)
    response = jsonify(status.collect(_loaded))
    response.headers["Cache-Control"] = "no-store"
    return response
