"""Templates are initial snapshots, gated below the page and revalidated on apply."""
import json
import re
import pytest
from test_web_ux import console as console_fixture, _device
from netconfig.device_templates import DeviceTemplates
from netconfig.config import DEFAULT_SETTINGS

console = console_fixture


def test_new_capabilities_default_off_without_hiding_existing_workspaces(console):
    for key in ("device_templates", "site_collectors", "high_availability"):
        assert DEFAULT_SETTINGS["optional_" + key] is False
    assert console.request("GET","/device-templates",token=console.session())[0] == 403
    with pytest.raises(ValueError, match="is off"):
        DeviceTemplates(console.m).all()
    assert console.m.db.conn.execute(
        "SELECT name FROM sqlite_master WHERE name='device_setup_templates'").fetchone() is None


def setup(console):
    console.m.settings["optional_device_templates"] = True
    _device(console.m, "source", "old.example", device_type="application",
            monitor_urls="https://old.example/health 200\nhttps://fixed.example/check", legacy=True)
    service = DeviceTemplates(console.m)
    service.save_from_device("web", "source", "tester")
    return service


def test_preview_retargets_urls_and_apply_saves_snapshot_without_inheritance(console):
    s = setup(console)
    preview = s.preview("web","name,host\nnew,new.example\nother,other.example")
    assert "https://new.example/health 200" in preview["rows"][0]["values"]["monitor_urls"]
    assert "https://fixed.example/check" in preview["rows"][0]["values"]["monitor_urls"]
    assert s.apply(preview, "tester") == {"saved":["new","other"],"failed":[]}
    dev = console.m.inv.get("new")
    assert dev["platform"] == "generic" and not dev["legacy"] and not dev["snmp_version"]
    console.m.inv.upsert(name="source", monitor_urls="https://changed.example/")
    s.save_from_device("web","source","tester")
    assert console.m.inv.get("new")["monitor_urls"] == dev["monitor_urls"]
    with pytest.raises(ValueError, match="changed"):
        s.apply(preview,"tester")


def test_apply_rejects_stale_conflicting_preview_and_off_stops_backend(console):
    s = setup(console)
    preview = s.preview("web","name,host\nnew,new.example")
    _device(console.m,"new","original.example")
    with pytest.raises(ValueError, match="changed"):
        s.apply(preview,"tester")
    assert console.m.inv.get("new")["host"] == "original.example"
    console.m.settings["optional_device_templates"] = False
    with pytest.raises(ValueError, match="is off"):
        s.apply(preview,"tester")
    console.m.settings["optional_device_templates"] = True
    preview = s.preview("web","name,host\nanother,another.example")
    preview["created"] -= 601
    with pytest.raises(ValueError,match="expired"):
        s.apply(preview,"tester")


def test_http_template_workflow_checks_role_csrf_and_preview_token(console):
    setup(console)
    admin = console.session()
    base = {"csrf":"ux-csrf","name":"web","devices":"name,host\nnew,new.example","action":"preview"}
    assert console.request("POST","/device-template-action",base,token=console.session("viewer"))[0] == 403
    assert console.request("POST","/device-template-action",{**base,"csrf":"wrong"},token=admin)[0] == 403
    code,_,body = console.request("POST","/device-template-action",base,token=admin)
    assert code == 200 and "Review new devices" in body and not console.m.inv.get("new")
    token = re.search(r'name=preview_token value="([^"]+)"',body)[1]
    code,_,body = console.request("POST","/device-template-action",
        {"csrf":"ux-csrf","action":"apply","preview_token":token},token=admin)
    assert code == 200 and "1 device(s) added" in body and console.m.inv.get("new")
    code,_,_ = console.request("POST","/device-template-action",
        {"csrf":"ux-csrf","action":"apply","preview_token":token},token=admin)
    assert code == 400


def test_unknown_template_fields_and_plaintext_never_get_saved(console):
    s=setup(console)
    data=json.loads(s.get("web")["data"])
    assert not ({"host","name","password","snmp_auth_pass","community"} & data.keys())
    preview=s.preview("web","name,host\n../bad,192.0.2.1\nbad name,")
    assert all(row["errors"] for row in preview["rows"])


def test_template_refuses_embedded_url_passwords_without_leaking_them(console):
    s=setup(console)
    console.m.inv.upsert(name="source",monitor_urls="https://user:private@old.example/health")
    with pytest.raises(ValueError,match="credentials"):
        s.save_from_device("unsafe","source","tester")
    assert not any(row["name"]=="unsafe" for row in s.all())
