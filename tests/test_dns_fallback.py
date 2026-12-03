import socket

from movies import dns_fallback


def test_looks_blocked():
    assert dns_fallback.looks_blocked([])
    assert dns_fallback.looks_blocked(["127.0.0.1", "::1"])
    assert dns_fallback.looks_blocked(["0.0.0.0"])
    assert not dns_fallback.looks_blocked(["3.160.57.74"])


def test_enable_for_uses_doh_only_when_blocked(monkeypatch):
    monkeypatch.setattr(dns_fallback, "resolve_with_doh", lambda host: ["3.160.57.74"])

    monkeypatch.setattr(dns_fallback, "system_addresses", lambda host: ["3.160.57.80"])
    assert dns_fallback.enable_for("api.example.org") is None

    monkeypatch.setattr(dns_fallback, "system_addresses", lambda host: ["127.0.0.1"])
    try:
        assert dns_fallback.enable_for("api.example.org") == "3.160.57.74"
        assert socket.getaddrinfo is dns_fallback._patched_getaddrinfo
        assert dns_fallback._overrides["api.example.org"] == "3.160.57.74"
    finally:
        dns_fallback.disable()
    assert socket.getaddrinfo is dns_fallback._system_getaddrinfo
