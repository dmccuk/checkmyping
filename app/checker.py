"""The bit that actually decides 'is it up?'.

Two kinds of check:
  * http  -> GET the URL, it's UP if we get any response under 400
  * tcp   -> open a socket to host:port, it's UP if the connection succeeds

Both return real round-trip latency in milliseconds. This is how commercial
uptime monitors work too -- no raw-socket ICMP ping required, which means it
runs fine on managed hosts like Render.
"""
import asyncio
import time

import httpx


def classify_kind(address: str) -> str:
    """Decide how to check an address based on how it's written.

    - full URL   (https://example.com)      -> HTTP check
    - host:port  (db.example.com:5432)       -> TCP check
    - bare domain/IP (google.com)            -> HTTP check (what people expect)
    """
    if address.startswith("http://") or address.startswith("https://"):
        return "http"
    host, sep, port = address.partition(":")
    if sep and port.isdigit():
        return "tcp"
    return "http"


def _split_host_port(address: str, default_port: int = 443):
    if ":" in address:
        host, _, port = address.partition(":")
        try:
            return host, int(port)
        except ValueError:
            return host, default_port
    return address, default_port


async def check_http(url: str, timeout: float = 10.0):
    if not url.startswith(("http://", "https://")):
        url = "https://" + url  # bare domain -> assume https
    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=timeout) as client:
            resp = await client.get(url)
        latency = round((time.perf_counter() - start) * 1000, 1)
        return resp.status_code < 400, latency, f"HTTP {resp.status_code}"
    except Exception as exc:  # noqa: BLE001 - we want to report any failure
        return False, None, type(exc).__name__


async def check_tcp(host: str, port: int, timeout: float = 10.0):
    start = time.perf_counter()
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port), timeout=timeout
        )
        latency = round((time.perf_counter() - start) * 1000, 1)
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:  # noqa: BLE001
            pass
        return True, latency, f"TCP {port} open"
    except Exception as exc:  # noqa: BLE001
        return False, None, type(exc).__name__


async def run_check(kind: str, address: str):
    """Return (ok: bool, latency_ms: float|None, status: str)."""
    if kind == "http":
        return await check_http(address)
    host, port = _split_host_port(address)
    return await check_tcp(host, port)
