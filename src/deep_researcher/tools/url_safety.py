"""URL safety checks to mitigate SSRF when fetching web pages."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

BLOCKED_HOSTNAMES = frozenset(
    {
        "localhost",
        "metadata.google.internal",
        "metadata.google",
    }
)


def _is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def _validate_resolved_addresses(hostname: str) -> None:
    try:
        addr_infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        msg = f"Unable to resolve host '{hostname}': {exc}"
        raise ValueError(msg) from exc

    if not addr_infos:
        msg = f"No addresses resolved for host '{hostname}'"
        raise ValueError(msg)

    for family, _, _, _, sockaddr in addr_infos:
        if family not in {socket.AF_INET, socket.AF_INET6}:
            continue
        ip = ipaddress.ip_address(sockaddr[0])
        if _is_blocked_ip(ip):
            msg = f"Blocked address for host '{hostname}': {ip}"
            raise ValueError(msg)


def validate_url_for_fetch(url: str) -> None:
    """Validate that a URL is safe to fetch over HTTP(S)."""
    parsed = urlparse(url)

    if parsed.scheme not in {"http", "https"}:
        msg = f"Unsupported URL scheme: {parsed.scheme or 'missing'}"
        raise ValueError(msg)

    hostname = parsed.hostname
    if not hostname:
        msg = "URL is missing a hostname"
        raise ValueError(msg)

    normalized_host = hostname.lower().rstrip(".")
    if normalized_host in BLOCKED_HOSTNAMES:
        msg = f"Blocked hostname: {hostname}"
        raise ValueError(msg)

    if normalized_host.endswith(".localhost"):
        msg = f"Blocked hostname: {hostname}"
        raise ValueError(msg)

    try:
        literal_ip = ipaddress.ip_address(normalized_host)
    except ValueError:
        _validate_resolved_addresses(normalized_host)
    else:
        if _is_blocked_ip(literal_ip):
            msg = f"Blocked address: {literal_ip}"
            raise ValueError(msg)
