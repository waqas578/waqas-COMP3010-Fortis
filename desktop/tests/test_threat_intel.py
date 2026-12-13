"""CISA KEV and ATT&CK lookups used to enrich a chat prompt."""

from core.threat_intel import attack_matches, enrichment_block, kev_matches


def test_log4shell_is_in_the_kev_snapshot():
    hits = kev_matches(["cve-2021-44228"])
    assert len(hits) == 1
    assert hits[0]["cve"] == "CVE-2021-44228"
    assert "Log4" in hits[0]["name"] or "log4" in hits[0]["name"].lower()


def test_unknown_cve_is_not_a_kev_match():
    assert kev_matches(["CVE-2099-00001"]) == []


def test_attack_id_resolves_to_a_name():
    hits = attack_matches(["T1190"])
    assert hits == [{"id": "T1190", "name": "Exploit Public-Facing Application"}]


def test_enrichment_block_lists_kev_and_attack():
    text = "Internet-exposed CVE-2021-44228. Technique T1190."
    block = enrichment_block(text)
    assert "CISA KEV: CVE-2021-44228" in block
    assert "MITRE ATT&CK: T1190 Exploit Public-Facing Application" in block


def test_enrichment_block_is_empty_without_matches():
    assert enrichment_block("No indicators in this sentence.") == ""
