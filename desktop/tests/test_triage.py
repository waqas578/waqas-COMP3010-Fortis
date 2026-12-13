"""SOC triage brief and unverified-indicator check. No model required."""

from core.triage import annotate_unverified, triage_brief, unverified_indicators


def test_log4shell_brief_is_critical_because_kev_lists_ransomware():
    brief = triage_brief("Triage CVE-2021-44228 on 203.0.113.10. Technique T1190.")
    assert "Suggested severity: critical" in brief
    assert "CVE-2021-44228" in brief
    assert "T1190 Exploit Public-Facing Application" in brief
    assert "isolate" in brief.lower()


def test_plain_question_has_no_brief():
    assert triage_brief("What are the OWASP Top 10 risks?") == ""


def test_reply_indicator_missing_from_source_is_flagged():
    source = "Source address 203.0.113.50 failed then accepted."
    reply = "Also investigate 198.51.100.23 and CVE-2099-00001."
    assert unverified_indicators(reply, source) == ["198.51.100.23", "CVE-2099-00001"]
    annotated = annotate_unverified(reply, source)
    assert "Unverified indicators" in annotated
    assert "198.51.100.23" in annotated


def test_indicators_present_in_the_source_are_not_flagged():
    source = "CVE-2021-44228 on 203.0.113.10"
    reply = "The urgent item is CVE-2021-44228 at 203.0.113.10."
    assert unverified_indicators(reply, source) == []
    assert annotate_unverified(reply, source) == reply
