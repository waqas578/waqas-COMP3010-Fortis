"""IOC extraction against the synthetic SOC artefacts and a hash sample."""

from pathlib import Path

from core.indicators import extract_indicators

ARTEFACTS = Path(__file__).resolve().parents[2] / "eval" / "datasets" / "soc_triage" / "artefacts"


def _read(name: str) -> str:
    return (ARTEFACTS / name).read_text(encoding="utf-8")


def test_ssh_log_has_the_source_address():
    found = extract_indicators(_read("ssh-auth.txt"))
    assert found["ipv4"] == ["203.0.113.50"]
    assert found["cves"] == []


def test_vuln_scan_has_cve_and_host():
    found = extract_indicators(_read("vuln-scan.txt"))
    assert "203.0.113.10" in found["ipv4"]
    assert "CVE-2021-44228" in found["cves"]
    assert "vpn.example.internal" in found["domains"]


def test_dns_log_separates_addresses_from_names():
    found = extract_indicators(_read("dns-log.txt"))
    assert found["ipv4"] == ["10.8.0.24"]
    assert "a8f3c1.example-dns.net" in found["domains"]
    assert "login.microsoftonline.com" in found["domains"]


def test_phish_and_cloudtrail_and_edr():
    phish = extract_indicators(_read("phish-headers.txt"))
    assert "micros0ft-login.example" in phish["domains"]
    edr = extract_indicators(_read("edr-powershell.txt"))
    assert "198.51.100.40" in edr["ipv4"]
    trail = extract_indicators(_read("cloudtrail-stop.txt"))
    assert "198.51.100.23" in trail["ipv4"]


def test_defang_and_hashes_and_lowercase_cve():
    text = (
        "seen 203[.]0[.]113[.]50 and cve-2021-44228 T1190 "
        "md5 d41d8cd98f00b204e9800998ecf8427e "
        "sha256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )
    found = extract_indicators(text)
    assert found["ipv4"] == ["203.0.113.50"]
    assert found["cves"] == ["CVE-2021-44228"]
    assert found["techniques"] == ["T1190"]
    assert found["md5"] == ["d41d8cd98f00b204e9800998ecf8427e"]
    assert found["sha256"] == ["e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"]
