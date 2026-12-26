"""CFG-07: imported advisories and end-of-support dates matched to reported model and version."""
import hashlib
import json
import time

import pytest

from netconfig import advisories, firmware
from test_snmp_channels import save  # noqa: F401
from test_web_ux import _device, console  # noqa: F401

E = "1.3.6.1.2.1.47.1.1.1.1."
TODAY = time.strftime("%Y-%m-%d", time.gmtime())


def doc(**kw):
    base = {"format": advisories.FORMAT, "source": "Cisco PSIRT", "source_url": "https://example.invalid/psirt",
            "retrieved": TODAY,
            "advisories": [
                {"id": "CVE-2026-0001", "vendor": "Cisco", "models": ["C9300-*"], "affected": ["<17.9.5", ">=17.12 <17.12.4"],
                 "fixed": "17.12.4", "severity": "high", "title": "Web UI privilege escalation",
                 "url": "https://example.invalid/a1"},
                {"id": "CVE-2026-0002", "vendor": "Cisco", "models": ["C9300-*"], "affected": ["17.12.*"],
                 "fixed": "17.15.1", "severity": "medium"},
                {"id": "CVE-2026-0003", "vendor": "Cisco", "models": ["ISR4*"], "affected": ["<99"], "severity": "low"}],
            "lifecycle": [{"vendor": "Cisco", "models": ["C9300-48P"], "end_of_sale": "2025-01-31",
                           "end_of_support": time.strftime("%Y-%m-%d", time.gmtime(time.time() + 100 * 86400))}]}
    base.update(kw)
    return base


@pytest.fixture
def adv(console, tmp_path, monkeypatch):  # noqa: F811
    d = tmp_path / "advisories"
    d.mkdir()
    monkeypatch.setenv("NETCONFIG_ADVISORY_DIR", str(d))
    monkeypatch.setenv("NETCONFIG_FIRMWARE_DIR", str(tmp_path))
    return console, d


def write(d, name, body):
    (d / name).write_text(json.dumps(body) if not isinstance(body, str) else body)


def device(m, name, ip, model=None, version=None):
    _device(m, name, ip, device_type="network", snmp_version="v2c")
    rows = []
    if model is not None:
        rows += [(E + "5.1", 3), (E + "13.1", model)]
        if version is not None:
            rows.append((E + "10.1", version))
    if rows:
        save(m, rows, at=time.time() - 5, name=name)


def test_version_ordering_and_ranges():
    k = advisories.version_key
    assert k("17.9.4") < k("17.9.4a") < k("17.9.5") < k("17.10.1")
    assert k("15.2(7)E2") < k("15.2(7)E3") and k("V7.2.5,build1517") == k("7.2.5")
    assert advisories.is_affected("17.12.3", [">=17.12 <17.12.4"])
    assert not advisories.is_affected("17.12.4", [">=17.12 <17.12.4", "<17.9.5"])
    assert advisories.is_affected("17.9.4", ["<17.9.5"]) and advisories.is_affected("17.12.1", ["17.12.*"])
    assert not advisories.is_affected("17.13.1", ["17.12.*"])
    for bad in ("", "<", "<>1", "17.9 <18", "latest", "x" * 101):
        with pytest.raises(ValueError):
            advisories.parse_range(bad)


def test_import_validates_whole_file_and_replaces_same_source(adv):
    client, d = adv
    m = client.m
    write(d, "bad.json", doc(advisories=[{"id": "X", "vendor": "C", "models": ["A"], "affected": ["soon"]}]))
    with pytest.raises(ValueError, match=r"advisories\[1\] \(X\)"):
        advisories.import_file(m, "admin", "bad.json")
    future = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 5 * 86400))
    for name, body, match in (("f.json", doc(retrieved=future), "future"),
                              ("u.json", doc(source_url="http://x"), "https://"),
                              ("s.json", doc(advisories=[dict(doc()["advisories"][0], severity="urgent")]), "severity"),
                              ("d.json", doc(advisories=[doc()["advisories"][0]] * 2), "twice"),
                              ("n.json", "not json", "valid JSON"),
                              ("w.json", dict(doc(), format="other"), "format")):
        write(d, name, body)
        with pytest.raises(ValueError, match=match):
            advisories.import_file(m, "admin", name)
    for bad in ("../x.json", "missing.json"):
        with pytest.raises(ValueError):
            advisories.import_file(m, "admin", bad)
    (d / "link.json").symlink_to(d / "bad.json")
    with pytest.raises(ValueError, match="regular file"):
        advisories.import_file(m, "admin", "link.json")
    assert advisories.sources(m) == []
    write(d, "cisco.json", doc())
    _, parsed, replaced = advisories.import_file(m, "admin", "cisco.json")
    assert not replaced and len(parsed["advisories"]) == 3
    write(d, "cisco2.json", doc(advisories=doc()["advisories"][:1], lifecycle=[]))
    _, _, replaced = advisories.import_file(m, "admin", "cisco2.json")
    src, = advisories.sources(m)
    assert replaced and src["advisory_count"] == 1 and src["lifecycle_count"] == 0 and not src["stale"]
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM advisory_entries").fetchone()["n"] == 1
    audit = [json.loads(r["detail"]) for r in m.db.conn.execute(
        "SELECT detail FROM audit WHERE action='advisory_import' ORDER BY id")]
    assert [a["replaced"] for a in audit] == [False, True]
    assert advisories.delete_source(m, "admin", src["id"]) == "Cisco PSIRT"
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM advisory_entries").fetchone()["n"] == 0


def test_exposure_states_staleness_and_lifecycle(adv):
    client, d = adv
    m = client.m
    write(d, "cisco.json", doc())
    advisories.import_file(m, "admin", "cisco.json")
    device(m, "old", "192.0.2.70", "C9300-48P", "17.9.4")
    device(m, "mid", "192.0.2.71", "C9300-24T", "17.12.3")
    device(m, "new", "192.0.2.72", "C9300-48P", "17.15.1")
    device(m, "nover", "192.0.2.73", "C9300-48P")
    device(m, "nomodel", "192.0.2.74")
    r = advisories.evaluate(m)
    state = {(f["device"], f["advisory"]): f["state"] for f in r["findings"]}
    assert state == {("old", "CVE-2026-0001"): "affected", ("old", "CVE-2026-0002"): "not_affected",
                     ("mid", "CVE-2026-0001"): "affected", ("mid", "CVE-2026-0002"): "affected",
                     ("new", "CVE-2026-0001"): "not_affected", ("new", "CVE-2026-0002"): "not_affected",
                     ("nover", "CVE-2026-0001"): "unknown", ("nover", "CVE-2026-0002"): "unknown"}
    assert r["findings"][0]["state"] == "affected" and r["findings"][0]["severity"] == "high"
    assert [u["device"] for u in r["unchecked"]] == ["nomodel"]
    life = {f["device"]: f for f in r["lifecycle"]}
    assert set(life) == {"old", "new", "nover"} and life["old"]["state"] == "soon" and 98 <= life["old"]["days"] <= 100
    later = advisories.evaluate(m, now=time.time() + 120 * 86400)
    assert {f["state"] for f in later["lifecycle"]} == {"past"}
    assert all(f["stale"] for f in later["findings"]) and later["sources"][0]["stale"]
    image = {"model_pattern": "C9300-*", "version": "17.12.4"}
    assert {(f["device"], f["advisory"]) for f in advisories.fixes_for_image(m, image)} == {
        ("old", "CVE-2026-0001"), ("mid", "CVE-2026-0001")}


def test_pages_csv_and_permissions(adv):
    client, d = adv
    m = client.m
    write(d, "cisco.json", doc())
    device(m, "=evil", "192.0.2.75", "C9300-48P", "17.9.4")
    oper, admin = client.session("operator"), client.session("admin")
    code, _, _ = client.request("POST", "/advisory-import", {"csrf": "ux-csrf", "filename": "cisco.json"}, token=oper)
    assert code == 403
    code, _, body = client.request("POST", "/advisory-import", {"csrf": "ux-csrf", "filename": "cisco.json"}, token=admin)
    assert code == 200 and "Imported Cisco PSIRT" in body and "3 advisories" in body
    code, _, body = client.request("GET", "/advisories", token=oper)
    assert code == 200 and "CVE-2026-0001" in body and "affected" in body and "Validate and import" not in body
    code, headers, body = client.request("GET", "/advisories?format=csv", token=oper)
    assert code == 200 and "'=evil" in body and "CVE-2026-0001" in body and "CVE-2026-0002" not in body
    assert "end_of_support" in body
    (d.parent / "cat9k.bin").write_bytes(b"img" * 10)
    firmware.register(m, "admin", vendor="Cisco", model_pattern="C9300-*", version="17.12.4",
                      filename="cat9k.bin", published_checksum=hashlib.sha256(b"img" * 10).hexdigest())
    code, _, body = client.request("GET", "/firmware", token=oper)
    assert code == 200 and "1 advisory" in body and "on 1 device" in body
    src = advisories.sources(m)[0]["id"]
    code, _, body = client.request("POST", "/advisory-delete", {"csrf": "ux-csrf", "source": str(src)}, token=admin)
    assert code == 200 and "Removed Cisco PSIRT" in body and advisories.sources(m) == []
