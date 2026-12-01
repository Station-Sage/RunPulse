"""api.anthropic.com:443 만 여는 CONNECT 프록시 — SNI 일치 확인, 공인 주소만 접속, 접속 기록은 stdout JSON 줄.

AI 코치 엔진의 유일한 외부 통로다(ADR-083). TLS 는 풀지 않는다. 허용하지 않는 요청은 403, 터널을 연 뒤의
위반(SNI 불일치 등)은 끊는다. 콘솔 실행기의 프록시를 복사해 온 것이며 두 저장소에서 따로 관리한다.
"""
from __future__ import annotations

import asyncio
import ipaddress
import json
import os
import socket
import time

ALLOWED_HOST = "api.anthropic.com"
ALLOWED_PORT = 443
HEADER_LIMIT = 8192
MAX_HELLO = 65536
MAX_CLIENTS = 64
HANDSHAKE_TIMEOUT = 15
CONNECT_TIMEOUT = 15
IDLE_TIMEOUT = 900
EXT_SERVER_NAME = 0
EXT_ECH = 0xFE0D  # 암호화된 ClientHello 는 실제 목적지를 숨기므로 거부


class Denied(Exception):
    pass


def log(client: str, target: str, decision: str, **extra) -> None:
    print(json.dumps({"ts": time.time(), "client": client, "target": target[:200], "decision": decision, **extra}),
          flush=True)


def request_target(head: bytes) -> str:
    parts = head.split(b"\r\n", 1)[0].decode("latin-1").split(" ")
    return parts[1] if len(parts) > 1 else ""


def check_connect(head: bytes) -> None:
    parts = head.split(b"\r\n", 1)[0].decode("latin-1").split(" ")
    if len(parts) != 3 or not parts[2].startswith("HTTP/1."):
        raise Denied("요청 형식")
    if parts[0] != "CONNECT":
        raise Denied("CONNECT 아님")
    if parts[1].lower() != f"{ALLOWED_HOST}:{ALLOWED_PORT}":
        raise Denied("허용하지 않는 목적지")


class _Reader:
    def __init__(self, data: bytes):
        self.data, self.pos = data, 0

    def take(self, n: int) -> bytes:
        if self.pos + n > len(self.data):
            raise ValueError("short")
        out = self.data[self.pos:self.pos + n]
        self.pos += n
        return out

    def uint(self, n: int) -> int:
        return int.from_bytes(self.take(n), "big")

    def vec(self, n: int) -> bytes:
        return self.take(self.uint(n))

    @property
    def left(self) -> int:
        return len(self.data) - self.pos


def parse_sni(handshake: bytes) -> str:
    """ClientHello 메시지(4바이트 헤더 포함)의 SNI. 형식 오류·SNI 가 정확히 1개가 아님·ECH 는 Denied."""
    try:
        msg = _Reader(handshake)
        if msg.uint(1) != 1:
            raise Denied("ClientHello 아님")
        body = _Reader(msg.vec(3))
        body.take(2 + 32)  # version, random
        body.vec(1)        # session id
        body.vec(2)        # cipher suites
        body.vec(1)        # compression
        extensions = _Reader(body.vec(2))
        if msg.left or body.left:
            raise Denied("ClientHello 뒤에 남는 바이트")
        seen: set[int] = set()
        names: list[tuple[int, bytes]] = []
        while extensions.left:
            kind, data = extensions.uint(2), extensions.vec(2)
            if kind in seen:
                raise Denied("중복 확장")
            seen.add(kind)
            if kind == EXT_ECH:
                raise Denied("ECH")
            if kind == EXT_SERVER_NAME:
                outer = _Reader(data)
                entries = _Reader(outer.vec(2))
                if outer.left:
                    raise Denied("SNI 형식")
                while entries.left:
                    names.append((entries.uint(1), entries.vec(2)))
        if len(names) != 1 or names[0][0] != 0:
            raise Denied("SNI 없음 또는 여러 개")
        return names[0][1].decode("ascii").lower()
    except (ValueError, UnicodeDecodeError) as e:
        raise Denied("ClientHello 형식 오류") from e


async def read_client_hello(reader: asyncio.StreamReader) -> tuple[bytes, bytes]:
    """(전달할 원본 바이트, ClientHello 메시지). 여러 TLS 레코드로 나뉘어도 모은다."""
    raw, message = bytearray(), bytearray()
    while True:
        header = await reader.readexactly(5)
        length = int.from_bytes(header[3:5], "big")
        if header[0] != 22 or header[1] != 3 or not 0 < length <= 16384 + 256:
            raise Denied("TLS 핸드셰이크 아님")
        body = await reader.readexactly(length)
        raw += header + body
        message += body
        if len(message) < 4:
            continue
        need = 4 + int.from_bytes(message[1:4], "big")
        if need > MAX_HELLO:
            raise Denied("ClientHello 가 너무 큼")
        if len(message) > need:
            raise Denied("ClientHello 뒤에 남는 핸드셰이크")
        if len(message) == need:
            return bytes(raw), bytes(message)


def is_public(ip: str) -> bool:
    addr = ipaddress.ip_address(ip)
    addr = getattr(addr, "ipv4_mapped", None) or addr
    return addr.is_global and not addr.is_multicast


async def resolve_public(host: str, port: int) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    ips = list(dict.fromkeys(i[4][0] for i in infos))
    if not ips or not all(is_public(ip) for ip in ips):
        raise Denied(f"공인 주소가 아닌 해석 결과: {', '.join(ips)[:100]}")
    return sorted(ips, key=lambda ip: ":" in ip)  # IPv4 먼저


async def dial(ips: list[str], port: int):
    error: Exception = OSError("주소 없음")
    for ip in ips:
        try:
            return await asyncio.wait_for(asyncio.open_connection(ip, port), CONNECT_TIMEOUT)
        except (OSError, asyncio.TimeoutError) as e:
            error = e
    raise error


async def pipe(client_r, client_w, up_r, up_w) -> dict:
    loop = asyncio.get_running_loop()
    stats = {"up": 0, "down": 0}
    last = [loop.time()]

    async def copy(src, dst, key: str) -> None:
        while data := await src.read(65536):
            dst.write(data)
            await dst.drain()
            stats[key] += len(data)
            last[0] = loop.time()
        if dst.can_write_eof():
            dst.write_eof()

    pending = {asyncio.create_task(copy(client_r, up_w, "up")), asyncio.create_task(copy(up_r, client_w, "down"))}
    try:
        while pending:
            done, pending = await asyncio.wait(pending, timeout=30, return_when=asyncio.FIRST_COMPLETED)
            if any(t.exception() for t in done) or loop.time() - last[0] > IDLE_TIMEOUT:
                break
    finally:
        for t in pending:
            t.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
    return stats


async def handle(reader, writer, *, resolve=resolve_public, connect=dial) -> None:
    client = (writer.get_extra_info("peername") or ("?",))[0]
    target, established, up_writer = "", False, None
    try:
        head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), HANDSHAKE_TIMEOUT)
        target = request_target(head)
        check_connect(head)
        ips = await asyncio.wait_for(resolve(ALLOWED_HOST, ALLOWED_PORT), CONNECT_TIMEOUT)
        up_reader, up_writer = await connect(ips, ALLOWED_PORT)
        writer.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
        await writer.drain()
        established = True
        raw, message = await asyncio.wait_for(read_client_hello(reader), HANDSHAKE_TIMEOUT)
        sni = parse_sni(message)
        if sni != ALLOWED_HOST:
            raise Denied(f"SNI 불일치: {sni[:100]}")
        log(client, target, "allow")
        up_writer.write(raw)
        await up_writer.drain()
        sent = await pipe(reader, writer, up_reader, up_writer)
        log(client, target, "close", up=sent["up"] + len(raw), down=sent["down"])
    except Denied as e:
        log(client, target, "deny", reason=str(e))
        if not established:
            writer.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
    except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError) as e:
        log(client, target, "error", reason=type(e).__name__)
    finally:
        for w in (up_writer, writer):
            if w is not None:
                w.close()


async def serve(host: str, port: int) -> None:
    slots = asyncio.Semaphore(MAX_CLIENTS)

    async def on_client(reader, writer) -> None:
        if slots.locked():
            log("?", "", "deny", reason="동시 접속 상한")
            writer.close()
            return
        async with slots:
            await handle(reader, writer)

    server = await asyncio.start_server(on_client, host, port, limit=HEADER_LIMIT)
    log("-", f"{host}:{port}", "listen")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    listen_host, listen_port = os.environ["PROXY_LISTEN"].rsplit(":", 1)
    asyncio.run(serve(listen_host, int(listen_port)))
