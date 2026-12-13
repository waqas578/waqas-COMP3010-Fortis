"""SOC triage brief and a check that reply indicators were actually in the source.

The brief is built from the question text plus the local KEV and ATT&CK catalogs.
It does not call the model. The claim check flags IPs, hostnames, hashes, CVEs,
and ATT&CK IDs that appear in a reply but not in the question or retrieved prompt.
"""

from __future__ import annotations

from .indicators import extract_indicators
from .threat_intel import attack_matches, kev_matches

_KEYS = ("ipv4", "domains", "cves", "techniques", "md5", "sha1", "sha256")


def _severity(text: str, kev: list[dict]) -> str:
    lowered = text.lower()
    if any(row.get("ransomware") == "Known" for row in kev):
        return "critical"
    if ".locked" in lowered or "vssadmin" in lowered:
        return "critical"
    if kev or "accepted password" in lowered or "stoplogging" in lowered:
        return "high"
    return "medium"


def triage_brief(text: str) -> str:
    """Structured Tier-1 brief. Empty when the text has no indicators."""
    indicators = extract_indicators(text or "")
    if not any(indicators[key] for key in _KEYS):
        return ""
    kev = kev_matches(indicators["cves"])
    attack = attack_matches(indicators["techniques"])
    severity = _severity(text or "", kev)
    lines = [
        "=== SOC triage brief ===",
        f"Suggested severity: {severity}",
    ]
    for key in _KEYS:
        if indicators[key]:
            lines.append(f"{key}: {', '.join(indicators[key])}")
    for row in kev:
        lines.append(f"KEV: {row['cve']} {row['name']} (ransomware use: {row['ransomware']})")
    for row in attack:
        lines.append(f"ATT&CK: {row['id']} {row['name']}".rstrip())
    if severity == "critical":
        lines.append("Escalation: page incident response and isolate the affected host before further analysis.")
    elif severity == "high":
        lines.append("Escalation: hand to a Tier-2 analyst with the indicators above.")
    else:
        lines.append("Escalation: Tier-1 can contain and document. Escalate if the user clicked or the host is still exposed.")
    return "\n".join(lines)


def unverified_indicators(reply: str, source: str) -> list[str]:
    """Indicators stated in the reply that do not appear in the source text."""
    reply_items = extract_indicators(reply or "")
    known = extract_indicators(source or "")
    extra: list[str] = []
    for key in _KEYS:
        present = {item.lower() for item in known[key]}
        for item in reply_items[key]:
            if item.lower() not in present:
                extra.append(item)
    return extra


def annotate_unverified(reply: str, source: str) -> str:
    extra = unverified_indicators(reply, source)
    if not extra:
        return reply
    note = "Unverified indicators (not in the question or retrieved context): " + ", ".join(extra)
    return f"{reply}\n\n{note}"
