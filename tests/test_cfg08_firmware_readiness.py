"""CFG-08 part 1: firmware catalog verified against vendor checksums, and readiness checks."""
import hashlib
import json
import time

import pytest

from netconfig import firmware
from test_snmp_channels import save  # noqa: F401
from test_web_ux import _device, console  # noqa: F401

E = "1.3.6.1.2.1.47.1.1.1.1."
IMAGE = b"\x7fELF fake firmware image " * 1000


@pytest.fixture
def fw(console, tmp_path, monkeypatch):  # noqa: F811
    d = tmp_path / "firmware"
    d.mkdir()
    (d / "cat9k-17.12.4.bin").write_bytes(IMAGE)
    monkeypatch.setenv("NETCONFIG_FIRMWARE_DIR", str(d))
    return console, d


def register(m, checksum=None, **kw):
    return firmware.register(m, "admin", vendor="Cisco", model_pattern="C9300-*", version="17.12.4",
                             filename=kw.pop("filename", "cat9k-17.12.4.bin"),
                             published_checksum=checksum or hashlib.sha256(IMAGE).hexdigest(), **kw)


def test_register_accepts_matching_checksums_and_refuses_others(fw):
    client, d = fw
    m = client.m
    register(m)
    register(m, hashlib.md5(IMAGE).hexdigest())
    register(m, hashlib.sha512(IMAGE).hexdigest())
    assert [i["published_algorithm"] for i in firmware.images(m)] == ["sha256", "md5", "sha512"]
    with pytest.raises(ValueError, match="does not match"):
        register(m, "0" * 64)
    for bad in ("../etc/passwd", "missing.bin"):
        with pytest.raises(ValueError):
            register(m, filename=bad)
    (d / "link.bin").symlink_to(d / "cat9k-17.12.4.bin")
    with pytest.raises(ValueError, match="regular file"):
        register(m, filename="link.bin")
    with pytest.raises(ValueError, match="hex checksum"):
        register(m, "xyz")
    assert len(firmware.images(m)) == 3


def ready_device(m):
    _device(m, "sw1", "192.0.2.60", device_type="network", snmp_version="v2c")
    m.inv.set_facts("sw1", reachable=True, sysobjectid="1.3.6.1.4.1.9.1.2494")
    save(m, [(E + "5.1", 3), (E + "13.1", "C9300-48P"), (E + "10.1", "17.9.4")], at=time.time() - 5, name="sw1")
    m.store.save("sw1", "hostname sw1\n")
    now = time.time()
    m.db.add_maintenance_window("upgrade", "sw1", now + 3600, now + 7200, "planned upgrade", "admin", now)


def test_ready_when_every_check_passes(fw):
    client, _ = fw
    m = client.m
    image_id = register(m)
    ready_device(m)
    plan_id, checks, ready = firmware.plan(m, "oper", "sw1", image_id)
    assert ready and {c["id"]: c["state"] for c in checks} == dict.fromkeys(
        ("image", "model", "version", "backup", "maintenance", "reachable"), "pass")
    saved, = firmware.plans(m)
    assert saved["id"] == plan_id and saved["ready"] == 1 and saved["version"] == "17.12.4"
    audit = m.db.conn.execute("SELECT detail FROM audit WHERE action='firmware_readiness_check'").fetchone()
    assert json.loads(audit["detail"])["ready"] is True


def test_each_failure_is_explained(fw):
    client, d = fw
    m = client.m
    image_id = register(m)
    _device(m, "sw2", "192.0.2.61", device_type="network", snmp_version="v2c")
    _, checks, ready = firmware.plan(m, "oper", "sw2", image_id)
    states = {c["id"]: c["state"] for c in checks}
    assert not ready and states == {"image": "pass", "model": "unknown", "version": "unknown",
                                    "backup": "fail", "maintenance": "fail", "reachable": "unknown"}
    ready_device(m)
    save(m, [(E + "5.1", 3), (E + "13.1", "ISR4431"), (E + "10.1", "17.12.4")], at=time.time() - 1, name="sw1")
    (d / "cat9k-17.12.4.bin").write_bytes(IMAGE + b"tampered")
    _, checks, ready = firmware.plan(m, "oper", "sw1", image_id)
    states = {c["id"]: c for c in checks}
    assert not ready and states["image"]["state"] == "fail" and "changed" in states["image"]["detail"]
    assert states["model"]["state"] == "fail" and states["version"]["state"] == "fail"
    assert "Already on the target" in states["version"]["detail"]


def test_old_backup_fails(fw, monkeypatch):
    client, _ = fw
    m = client.m
    image_id = register(m)
    ready_device(m)
    _, checks, _ = firmware.plan(m, "oper", "sw1", image_id, now=time.time() + 2 * 86400)
    backup = next(c for c in checks if c["id"] == "backup")
    assert backup["state"] == "fail" and "within 24 h" in backup["detail"]


def test_pages_and_permissions(fw):
    client, _ = fw
    m = client.m
    ready_device(m)
    admin = client.session("admin")
    form = {"csrf": "ux-csrf", "vendor": "Cisco", "model_pattern": "C9300-*", "version": "17.12.4",
            "filename": "cat9k-17.12.4.bin", "checksum": hashlib.sha256(IMAGE).hexdigest()}
    code, _, body = client.request("POST", "/firmware-register", form, token=admin)
    assert code == 200 and "checksum verified" in body
    code, _, body = client.request("POST", "/firmware-register", dict(form, checksum="1" * 64), token=admin)
    assert code == 400 and "does not match" in body
    viewer = client.session("viewer")
    assert client.request("POST", "/firmware-register", form, token=viewer)[0] == 403
    image_id = firmware.images(m)[0]["id"]
    code, _, body = client.request("POST", "/firmware-plan", {"csrf": "ux-csrf", "device": "sw1", "image": str(image_id)},
                                    token=client.session("operator"))
    assert code == 200 and "sw1: ready." in body and "does not copy, install or reboot" in body
    assert client.request("POST", "/firmware-plan", {"csrf": "ux-csrf", "device": "sw1", "image": str(image_id)},
                           token=viewer)[0] == 403
    assert 'href="/firmware"' in client.request("GET", "/", token=admin)[2]
