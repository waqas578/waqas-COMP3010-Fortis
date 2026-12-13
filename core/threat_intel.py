"""Match CVEs and ATT&CK IDs in analyst text to local CISA KEV and ATT&CK catalogs.

The catalogs are compact snapshots under core/data/. Chat uses enrichment_block()
as extra prompt context. A missing catalog returns no matches rather than failing the reply.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .indicators import extract_indicators

_DATA = Path(__file__).resolve().parent / "data"


@lru_cache(maxsize=1)
def _kev_by_cve() -> dict[str, dict]:
    path = _DATA / "cisa_kev.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {row["cve"].upper(): row for row in payload.get("vulnerabilities", []) if row.get("cve")}


@lru_cache(maxsize=1)
def _attack_by_id() -> dict[str, str]:
    path = _DATA / "attack_techniques.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {row["id"].upper(): row.get("name", "") for row in payload.get("techniques", []) if row.get("id")}


def kev_matches(cves: list[str]) -> list[dict]:
    catalog = _kev_by_cve()
    return [catalog[cve.upper()] for cve in cves if cve.upper() in catalog]


def attack_matches(technique_ids: list[str]) -> list[dict]:
    catalog = _attack_by_id()
    found = []
    for technique_id in technique_ids:
        key = technique_id.upper()
        if key in catalog:
            found.append({"id": key, "name": catalog[key]})
    return found


def enrichment_block(text: str) -> str:
    """Plain-text block for the chat prompt. Empty when nothing matches."""
    indicators = extract_indicators(text or "")
    kev = kev_matches(indicators["cves"])
    attack = attack_matches(indicators["techniques"])
    if not kev and not attack:
        return ""
    lines = ["=== Threat intelligence ==="]
    for row in kev:
        lines.append(
            "CISA KEV: {cve} — {name} ({vendor} {product}). Added {date_added}. "
            "Known ransomware use: {ransomware}.".format(**row)
        )
    for row in attack:
        lines.append(f"MITRE ATT&CK: {row['id']} {row['name']}".rstrip())
    return "\n".join(lines)
