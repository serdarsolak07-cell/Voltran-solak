from __future__ import annotations

"""SSRF korumasi: ozel kaynaklarin (ve disaridan gelen adreslerin) ic aga
istek atmasini engeller. Her yonlendirme adiminda yeniden kontrol edilir."""

import asyncio
import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx

MAX_REDIRECTS = 5
MAX_BODY_BYTES = 3_000_000

_BLOCKED_NETS = [
    ipaddress.ip_network(n)
    for n in (
        "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16",
        "172.16.0.0/12", "192.168.0.0/16", "192.0.0.0/24", "198.18.0.0/15",
        "224.0.0.0/4", "240.0.0.0/4",
        "::/128", "::1/128", "fc00::/7", "fe80::/10", "ff00::/8",
    )
]
_BLOCKED_HOSTS = {"localhost", "localhost.localdomain", "metadata.google.internal"}
_BLOCKED_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home", ".ts.net")


class SSRFBlocked(ValueError):
    pass


def _ip_blocked(ip: ipaddress._BaseAddress) -> bool:
    if isinstance(ip, ipaddress.IPv6Address):
        mapped = ip.ipv4_mapped
        if mapped is not None:
            ip = mapped
        elif getattr(ip, "sixtofour", None) is not None:
            ip = ip.sixtofour
    if ip.is_loopback or ip.is_private or ip.is_link_local or ip.is_multicast \
            or ip.is_reserved or ip.is_unspecified:
        return True
    return any(ip in net for net in _BLOCKED_NETS if net.version == ip.version)


def check_url_sync(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise SSRFBlocked(f"izin verilmeyen sema: {parsed.scheme or '-'}")
    host = (parsed.hostname or "").strip().rstrip(".").lower()
    if not host:
        raise SSRFBlocked("adres icinde sunucu adi yok")
    if host in _BLOCKED_HOSTS or host.endswith(_BLOCKED_SUFFIXES):
        raise SSRFBlocked(f"ic ag adresi engellendi: {host}")
    try:
        literal = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        literal = None
    if literal is not None:
        if _ip_blocked(literal):
            raise SSRFBlocked(f"ic ag IP adresi engellendi: {host}")
        return
    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SSRFBlocked(f"adres cozulemedi: {host}") from exc
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if _ip_blocked(ip):
            raise SSRFBlocked(f"ic aga cozulen adres engellendi: {host}")


async def check_url(url: str) -> None:
    await asyncio.to_thread(check_url_sync, url)


async def safe_get(
    url: str,
    *,
    timeout: float = 20.0,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    """Yonlendirmeleri elle izler; her adimda SSRF kontrolu yapar."""
    current = url
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False, headers=headers or {}) as client:
        for _ in range(MAX_REDIRECTS + 1):
            await check_url(current)
            resp = await client.get(current)
            if resp.status_code in {301, 302, 303, 307, 308} and resp.headers.get("location"):
                current = urljoin(current, resp.headers["location"])
                continue
            if len(resp.content) > MAX_BODY_BYTES:
                raise SSRFBlocked("yanit cok buyuk")
            return resp
    raise SSRFBlocked("cok fazla yonlendirme")
