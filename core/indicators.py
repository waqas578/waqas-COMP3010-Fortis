"""Pull indicators of compromise out of analyst text.

Finds IPv4 addresses, hostnames, MD5, SHA-1, SHA-256, and CVE IDs.
Defanged dots (203[.]0[.]113[.]50) are restored before matching.
The result is unique values in the order they first appear.
"""

from __future__ import annotations

import re

_DEFANG = re.compile(r"\[\.\]|\(\.\)|\[dot\]", re.IGNORECASE)
_IPV4 = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")
_DOMAIN = re.compile(
    r"\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}\b",
    re.IGNORECASE,
)
_CVE = re.compile(r"\bCVE-\d{4}-\d{4,}\b", re.IGNORECASE)
_TECHNIQUE = re.compile(r"\bT\d{4}(?:\.\d{3})?\b", re.IGNORECASE)
_HASH = {
    "md5": re.compile(r"\b[a-fA-F0-9]{32}\b"),
    "sha1": re.compile(r"\b[a-fA-F0-9]{40}\b"),
    "sha256": re.compile(r"\b[a-fA-F0-9]{64}\b"),
}


def _unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def extract_indicators(text: str) -> dict[str, list[str]]:
    """Return ipv4, domains, md5, sha1, sha256, cves, and ATT&CK technique IDs."""
    normalized = _DEFANG.sub(".", text or "")
    ipv4 = _unique(_IPV4.findall(normalized))
    masked = _IPV4.sub(" ", normalized)
    domains = _unique(_DOMAIN.findall(masked))
    cves = _unique(match.upper() for match in _CVE.findall(normalized))
    techniques = _unique(match.upper() for match in _TECHNIQUE.findall(normalized))
    hashes = {
        name: _unique(pattern.findall(normalized))
        for name, pattern in _HASH.items()
    }
    return {"ipv4": ipv4, "domains": domains, "cves": cves, "techniques": techniques, **hashes}
