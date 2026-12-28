"""INV-07: CMDB export with chosen fields and scope; credentials never exported."""
import csv
import io
import json
import time

import pytest

from netconfig import cmdb_export as cx
from netconfig.apitokens import ApiTokens
from test_snmp_channels import save  # noqa: F401
from test_web_ux import _device, console  # noqa: F401

E = "1.3.6.1.2.1.47.1.1.1.1."


def fleet(m):
    _device(m, "core1", "192.0.2.1", device_type="network", snmp_version="v2c", secret_ref="vault-core-ssh",
            tags='["dc1"]', notes="rack 4 key under mat")
    _device(m, "=evil", "192.0.2.2", device_type="network", tags='["lab"]')
    m.inv.set_facts("core1", reachable=True, sysname="core1.example", location="DC1 R4", last_polled=time.time())
    save(m, [(E + "5.1", 3), (E + "13.1", "C9500-24Y4C"), (E + "11.1", "FDO123"), (E + "10.1", "17.12.4")],
         at=time.time() - 5, name="core1")
    m.inv.add_group("Core")
    m.inv.set_group_members("Core", ["core1"])


def test_catalog_never_contains_credentials():
    assert not set(cx.NEVER) & set(cx.FIELDS)
    with pytest.raises(ValueError, match="Unknown export field"):
        cx.parse_fields(["name", "secret_ref"])
    assert cx.parse_fields([]) == list(cx.DEFAULT_FIELDS)


def test_rows_scope_and_hardware(console):  # noqa: F811
    m = console.m
    fleet(m)
    data = cx.rows(m, ["name", "groups", "model", "serial", "software", "location", "tags"], group="Core")
    assert data == [{"name": "core1", "groups": "Core", "model": "C9500-24Y4C", "serial": "FDO123",
                     "software": "17.12.4", "location": "DC1 R4", "tags": "dc1"}]
    assert [r["name"] for r in cx.rows(m, ["name"], tag="lab")] == ["=evil"]
    with pytest.raises(ValueError, match="existing group"):
        cx.rows(m, ["name"], group="nope")


def test_page_csv_json_and_audit(console):  # noqa: F811
    m = console.m
    fleet(m)
    token = console.session("viewer")
    code, _, body = console.request("GET", "/cmdb-export", token=token)
    assert code == 200 and "never exported" in body and 'href="/cmdb-export"' in body
    code, headers, body = console.request(
        "GET", "/cmdb-export?format=csv&field=name&field=host&field=serial", token=token)
    assert code == 200 and headers["Content-Type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(body)))
    assert rows[0] == ["name", "host", "serial"] and ["core1", "192.0.2.1", "FDO123"] in rows
    assert ["'=evil", "192.0.2.2", ""] in rows                      # formula neutralised
    assert "vault-core-ssh" not in body and "key under mat" not in body
    code, headers, body = console.request("GET", "/cmdb-export?format=json&group=Core", token=token)
    doc = json.loads(body)
    assert doc["fields"] == list(cx.DEFAULT_FIELDS) and [d["name"] for d in doc["devices"]] == ["core1"]
    code, _, body = console.request("GET", "/cmdb-export?format=csv&field=secret_ref", token=token)
    assert code == 400 and "Unknown export field" in body
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM audit WHERE action='cmdb_export'").fetchone()["n"] == 2


def test_api_requires_scope(console):  # noqa: F811
    m = console.m
    fleet(m)
    reader = ApiTokens(m.db.conn).create("cmdb", {"inventory:read"}, created_by="test", role="viewer")[1]
    other = ApiTokens(m.db.conn).create("other", {"topology:read"}, created_by="test", role="viewer")[1]
    code, _, body = console.request("GET", "/api/v1/inventory-export?fields=name,serial&group=Core",
                                    headers={"Authorization": "Bearer " + reader})
    assert code == 200 and json.loads(body) == {"fields": ["name", "serial"], "devices": [{"name": "core1", "serial": "FDO123"}]}
    assert console.request("GET", "/api/v1/inventory-export", headers={"Authorization": "Bearer " + other})[0] == 403
    code, _, body = console.request("GET", "/api/v1/inventory-export?fields=notes",
                                    headers={"Authorization": "Bearer " + reader})
    assert code == 400
