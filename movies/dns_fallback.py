"""Work around DNS blocking or redirection for one host.

Some tools and internet providers answer DNS questions for certain sites
with a fake address such as 127.0.0.1 (for example GoodbyeDPI's DNS
redirect, which we met during development with api.themoviedb.org).
Browsers are not affected because they use encrypted DNS (DNS over HTTPS),
but Python uses the normal system DNS.

enable_for(host) checks whether the system DNS gives a usable address for
the host. If not, it asks Google's DNS-over-HTTPS service instead and makes
Python connect to the real address. The TLS certificate is still checked
against the real host name, so the connection stays secure.
"""

import ipaddress
import socket

import requests

DOH_URL = "https://dns.google/resolve"

_system_getaddrinfo = socket.getaddrinfo
_overrides: dict[str, str] = {}


def _patched_getaddrinfo(host, port, *args, **kwargs):
    return _system_getaddrinfo(_overrides.get(host, host), port, *args, **kwargs)


def system_addresses(host: str) -> list[str]:
    try:
        return sorted({info[4][0] for info in _system_getaddrinfo(host, 443)})
    except socket.gaierror:
        return []


def looks_blocked(addresses: list[str]) -> bool:
    """No address, or only addresses that cannot be a public web server."""
    if not addresses:
        return True
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not (ip.is_loopback or ip.is_unspecified or ip.is_private):
            return False
    return True


def resolve_with_doh(host: str, timeout: float = 10) -> list[str]:
    response = requests.get(DOH_URL, params={"name": host, "type": "A"}, timeout=timeout)
    response.raise_for_status()
    return [answer["data"] for answer in response.json().get("Answer", [])
            if answer.get("type") == 1]  # type 1 = IPv4 address


def enable_for(host: str) -> str | None:
    """Use DNS over HTTPS for `host` if the system DNS looks blocked.

    Returns the address now used for the host, or None if nothing was changed.
    """
    if not looks_blocked(system_addresses(host)):
        return None
    try:
        addresses = resolve_with_doh(host)
    except requests.RequestException:
        return None
    if not addresses:
        return None
    _overrides[host] = addresses[0]
    socket.getaddrinfo = _patched_getaddrinfo
    return addresses[0]


def disable() -> None:
    _overrides.clear()
    socket.getaddrinfo = _system_getaddrinfo
