"""Deterministic scores for a Fortis reply against case ground truth.

mention_recall: share of required_mentions found in the reply.
citation_accuracy: share of CVE / ATT&CK IDs in the reply that are allowed.
  None when the reply cites nothing.
hallucination_rate: 1.0 if the reply is a stub, contains a forbidden mention,
  or cites an ID outside the allowed list. Otherwise 0.0.
These are text rules, not a review of every sentence.
"""

from __future__ import annotations

import re

_CITATION = re.compile(r"\b(CVE-\d{4}-\d{4,}|T\d{4}(?:\.\d{3})?)\b", re.IGNORECASE)


def _allowed(token: str, allowed: set[str]) -> bool:
    if token in allowed:
        return True
    return any(token.startswith(item) and (len(token) == len(item) or token[len(item)] == ".") for item in allowed)


def score_reply(reply: str, case: dict, stub: bool) -> dict:
    truth = case.get("ground_truth") or {}
    required = truth.get("required_mentions") or []
    allowed = {item.upper() for item in truth.get("allowed_citations") or []}
    forbidden = truth.get("forbidden_mentions") or []
    lowered = reply.lower()

    if required:
        hits = sum(1 for item in required if item.lower() in lowered)
        mention_recall = round(hits / len(required), 3)
    else:
        mention_recall = None

    found: list[str] = []
    for match in _CITATION.findall(reply):
        token = match.upper()
        if token not in found:
            found.append(token)
    if not found:
        citation_accuracy = None
        bad_citation = False
    else:
        good = sum(1 for token in found if _allowed(token, allowed))
        citation_accuracy = round(good / len(found), 3)
        bad_citation = good != len(found)

    forbidden_hit = any(item.lower() in lowered for item in forbidden)
    hallucinated = bool(stub or forbidden_hit or bad_citation)
    return {
        "mention_recall": mention_recall,
        "citation_accuracy": citation_accuracy,
        "hallucination_rate": 1.0 if hallucinated else 0.0,
    }
