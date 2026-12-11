from __future__ import annotations

import re
import socket
import ssl
import time
from urllib.parse import urlsplit

PROVIDERS = ["anthropic", "bedrock", "vertex"]
SWITCHES = {"bedrock": "CLAUDE_CODE_USE_BEDROCK", "vertex": "CLAUDE_CODE_USE_VERTEX"}
BASE_URLS = {
    "anthropic": "ANTHROPIC_BASE_URL",
    "bedrock": "ANTHROPIC_BEDROCK_BASE_URL",
    "vertex": "ANTHROPIC_VERTEX_BASE_URL",
}
REGIONS = {
    "bedrock": ["AWS_REGION", "AWS_DEFAULT_REGION"],
    "vertex": ["CLOUD_ML_REGION"],
}
SKIPPED_AUTH = {
    "bedrock": "CLAUDE_CODE_SKIP_BEDROCK_AUTH",
    "vertex": "CLAUDE_CODE_SKIP_VERTEX_AUTH",
}
PROXIES = ["HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"]
REGION = re.compile(r"[a-z0-9-]{1,40}")
SAMPLES = 5
TIMEOUT_SECONDS = 5


def route(
    environ: dict, provider: str | None = None, region: str | None = None
) -> dict:
    provider = provider or _detected(environ)
    names = REGIONS.get(provider, [])
    region = region or next((environ[n] for n in names if environ.get(n)), None)
    return {
        "provider": provider,
        "region": region if region and REGION.fullmatch(region) else None,
        "gateway": bool(environ.get(BASE_URLS[provider])),
        "provider_auth_skipped": _on(environ, SKIPPED_AUTH.get(provider)),
        "proxied": any(environ.get(name) for name in PROXIES),
    }


def measure(environ: dict, route: dict) -> dict | None:
    # A direct connection says nothing about a path that goes through a proxy.
    target = None if route["proxied"] else address(environ, route)
    if not target:
        return None
    try:
        return _timings(*target, _context(environ))
    except OSError:
        return None


def address(environ: dict, route: dict) -> tuple[str, int, bool] | None:
    parts = urlsplit(environ.get(BASE_URLS[route["provider"]]) or _default(route))
    if not parts.hostname:
        return None
    secure = parts.scheme == "https"
    return parts.hostname, parts.port or (443 if secure else 80), secure


def _detected(environ: dict) -> str:
    switched = [name for name, switch in SWITCHES.items() if _on(environ, switch)]
    return switched[0] if switched else "anthropic"


def _on(environ: dict, name: str | None) -> bool:
    value = environ.get(name, "") if name else ""
    return str(value).lower() in ("1", "true", "yes", "on")


def _default(route: dict) -> str:
    provider, region = route["provider"], route["region"]
    if provider == "anthropic":
        return "https://api.anthropic.com"
    if not region:
        return ""
    if provider == "bedrock":
        return f"https://bedrock-runtime.{region}.amazonaws.com"
    if region == "global":
        return "https://aiplatform.googleapis.com"
    return f"https://{region}-aiplatform.googleapis.com"


def _context(environ: dict) -> ssl.SSLContext:
    context = ssl.create_default_context()
    if environ.get("NODE_EXTRA_CA_CERTS"):
        context.load_verify_locations(environ["NODE_EXTRA_CA_CERTS"])
    return context


def _timings(host: str, port: int, secure: bool, context: ssl.SSLContext) -> dict:
    started = time.monotonic()
    family, _, _, _, peer = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)[0]
    dns_ms = _since(started)
    tls = context if secure else None
    samples = [_handshake(host, family, peer, tls) for _ in range(SAMPLES)]
    return {
        "dns_ms": dns_ms,
        "connect_ms": [connect for connect, _ in samples],
        "tls_ms": [handshake for _, handshake in samples],
    }


def _handshake(
    host: str, family: int, peer: tuple, tls: ssl.SSLContext | None
) -> tuple:
    started = time.monotonic()
    with socket.socket(family, socket.SOCK_STREAM) as plain:
        plain.settimeout(TIMEOUT_SECONDS)
        plain.connect(peer)
        connect_ms = _since(started)
        if not tls:
            return connect_ms, None
        started = time.monotonic()
        try:
            with tls.wrap_socket(plain, server_hostname=host):
                return connect_ms, _since(started)
        except ssl.SSLError:
            return connect_ms, None


def _since(started: float) -> float:
    return round((time.monotonic() - started) * 1000, 1)
