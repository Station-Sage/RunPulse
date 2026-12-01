"""deploy/ai-worker/proxy.py — 코치 엔진 프록시의 목적지·SNI·주소 제한과 터널 동작(네트워크·Docker 없이)."""
from __future__ import annotations

import asyncio
import importlib.util
import json
import ssl
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parent.parent / "deploy" / "ai-worker" / "proxy.py"
_SPEC = importlib.util.spec_from_file_location("ai_engine_proxy", _PATH)
proxy = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(proxy)

API = proxy.ALLOWED_HOST


def real_hello(host: str | None) -> bytes:
    """표준 라이브러리 TLS 가 실제로 보내는 ClientHello 바이트."""
    context = ssl.create_default_context()
    if host is None:
        context.check_hostname = False
    incoming, outgoing = ssl.MemoryBIO(), ssl.MemoryBIO()
    tls = context.wrap_bio(incoming, outgoing, server_hostname=host)
    with pytest.raises(ssl.SSLWantReadError):
        tls.do_handshake()
    return outgoing.read()


def vec(n: int, data: bytes) -> bytes:
    return len(data).to_bytes(n, "big") + data


def hello(extensions: list[tuple[int, bytes]]) -> bytes:
    ext = b"".join(kind.to_bytes(2, "big") + vec(2, data) for kind, data in extensions)
    body = b"\x03\x03" + b"r" * 32 + vec(1, b"") + vec(2, b"\x13\x01") + vec(1, b"\x00") + vec(2, ext)
    return b"\x01" + vec(3, body)


def sni(*hosts: str) -> tuple[int, bytes]:
    return 0, vec(2, b"".join(b"\x00" + vec(2, h.encode()) for h in hosts))


def record(payload: bytes) -> bytes:
    return b"\x16\x03\x01" + vec(2, payload)


def feed(data: bytes) -> tuple[bytes, bytes]:
    async def go():
        reader = asyncio.StreamReader()
        reader.feed_data(data)
        reader.feed_eof()
        return await proxy.read_client_hello(reader)
    return asyncio.run(go())


@pytest.mark.parametrize("host", [API, "example.com"])
def test_sni_from_real_client_hello(host):
    _, message = feed(real_hello(host))
    assert proxy.parse_sni(message) == host


def test_hello_split_across_records_is_reassembled():
    message = hello([sni(API)])
    data = record(message[:3]) + record(message[3:20]) + record(message[20:])
    raw, got = feed(data)
    assert raw == data and proxy.parse_sni(got) == API


@pytest.mark.parametrize("message", [
    hello([]),
    hello([sni(API, "example.com")]),
    hello([sni(API), sni("example.com")]),
    hello([sni(API), (proxy.EXT_ECH, b"x")]),
    hello([sni(API)])[:-3],
    b"\x02" + hello([sni(API)])[1:],
])
def test_bad_client_hello_is_denied(message):
    with pytest.raises(proxy.Denied):
        proxy.parse_sni(message)


@pytest.mark.parametrize("data", [
    b"GET / HTTP/1.1\r\n\r\n",
    record(hello([sni(API)]) + b"extra"),
    record(b"\x01\xff\xff\xff" + b"x" * 10),
])
def test_bad_tls_records_are_denied(data):
    with pytest.raises(proxy.Denied):
        feed(data)


def test_connect_line_must_match_exactly():
    proxy.check_connect(f"CONNECT {API}:443 HTTP/1.1\r\n\r\n".encode())
    for line in (f"GET http://{API}/ HTTP/1.1", "CONNECT example.com:443 HTTP/1.1", f"CONNECT {API}:80 HTTP/1.1",
                 f"CONNECT {API}.:443 HTTP/1.1", "CONNECT 169.254.169.254:80 HTTP/1.1", f"CONNECT {API}:443"):
        with pytest.raises(proxy.Denied):
            proxy.check_connect(f"{line}\r\n\r\n".encode())


def test_only_public_addresses():
    for ip in ("127.0.0.1", "172.17.0.1", "169.254.169.254", "::1", "fe80::1",
               "::ffff:10.0.0.1", "10.0.0.5", "224.0.0.1", "100.64.0.1"):
        assert not proxy.is_public(ip), ip
    assert proxy.is_public("160.79.104.10")


def test_resolve_rejects_private_result():
    with pytest.raises(proxy.Denied):
        asyncio.run(proxy.resolve_public("localhost", 443))


def run_tunnel(request: str, payload: bytes, capsys) -> tuple[bytes, bytes, list[dict]]:
    """가짜 상위 서버(받은 것을 그대로 돌려줌)에 연결한 프록시로 요청한다."""
    received = bytearray()

    async def upstream(reader, writer):
        while data := await reader.read(4096):
            received.extend(data)
            writer.write(data)
            await writer.drain()
        writer.close()

    async def go():
        up = await asyncio.start_server(upstream, "127.0.0.1", 0)
        port = up.sockets[0].getsockname()[1]

        async def resolve(host, _port):
            return ["127.0.0.1"]

        async def connect(ips, _port):
            return await asyncio.open_connection(ips[0], port)

        server = await asyncio.start_server(
            lambda r, w: proxy.handle(r, w, resolve=resolve, connect=connect), "127.0.0.1", 0)
        reader, writer = await asyncio.open_connection("127.0.0.1", server.sockets[0].getsockname()[1])
        writer.write(f"{request}\r\n\r\n".encode())
        head = await reader.readuntil(b"\r\n\r\n")
        body = b""
        if b" 200 " in head:
            writer.write(payload)
            writer.write_eof()
            body = await asyncio.wait_for(reader.read(), 5)
        writer.close()
        await asyncio.sleep(0.05)
        server.close()
        up.close()
        return head, body

    head, body = asyncio.run(go())
    logs = [json.loads(l) for l in capsys.readouterr().out.splitlines()]
    assert bytes(received) == body
    return head, body, logs


def test_tunnel_forwards_matching_sni(capsys):
    data = real_hello(API)
    head, body, logs = run_tunnel(f"CONNECT {API}:443 HTTP/1.1", data, capsys)
    assert b" 200 " in head and body == data
    assert [l["decision"] for l in logs] == ["allow", "close"]
    assert logs[-1]["up"] == len(data)


def test_tunnel_drops_other_sni_before_upstream(capsys):
    head, body, logs = run_tunnel(f"CONNECT {API}:443 HTTP/1.1", real_hello("example.com"), capsys)
    assert b" 200 " in head and body == b""
    assert logs[-1]["decision"] == "deny" and "SNI" in logs[-1]["reason"]


def test_other_target_gets_403(capsys):
    head, _, logs = run_tunnel("CONNECT example.com:443 HTTP/1.1", b"", capsys)
    assert b" 403 " in head
    assert logs == [{**logs[0], "decision": "deny", "target": "example.com:443"}]
