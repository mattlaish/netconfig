"""SITE-04 worker/agent boundary: synthetic protocol and local spool tests."""
import hashlib
import hmac
import json
import subprocess
import sys
import time

import pytest

from netconfig import monitor_schedule, monitor_worker, site_snmp, snmp, topology
from netconfig.site_agent import Agent, Spool, _validate_assignment_jobs


def job(target="system", **overrides):
    result = {"kind": "snmp", "target": target, "key": "a" * 64,
              "device": "switch", "host": "192.0.2.25", "port": 161,
              "version": "v2c", "credential": {"community": "private-test-community"},
              "timeout": 1, "interval_seconds": 300}
    if target == "vendor":
        result["roots"] = [{"root": "1.3.6.1.4.1.9", "max_values": 2}]
    result.update(overrides)
    return result


FACTS = {"reachable": True, "sysdescr": "Device", "sysobjectid": ".1.3.6.1.4.1.9.1", "uptime": "1m",
         "uptime_ticks": 6000, "contact": "", "sysname": "switch", "location": ""}


def stub_evidence(monkeypatch):
    monkeypatch.setattr(snmp, "poll_system", lambda *a, **kw: dict(FACTS))
    monkeypatch.setattr(snmp, "poll_interfaces", lambda *a, **kw: [
        {"ifindex": "1", "name": "Gi1", "in_hc_octets": 2**63+1, "out_hc_octets": 2**64-1,
         "oper": "up", "admin": "up", "in_errors": 0, "out_discards": 4}])
    monkeypatch.setattr(snmp, "get_oids", lambda host, oids, **kw: [(oid, "test") for oid in oids])
    def walk(host, root, **kw):
        if root == topology.LLDP_REM_BASE:
            return [(topology.LLDP_COLUMNS['sys_name']+'.0.1.1','neighbor'), (topology.LLDP_COLUMNS['port_id']+'.0.1.1','port1')]
        if root == topology.CDP_CACHE_BASE:
            return [(root+'.6.1.1','neighbor'), (root+'.7.1.1','port1')]
        return [(root+'.1', '20')]
    monkeypatch.setattr(snmp, "walk_subtree", walk)
    monkeypatch.setattr(snmp, "poll_ip_neighbors", lambda *a, **kw: [
        {"ip": "2001:db8::1", "address_family": "ipv6", "mac": "aa:bb:cc:dd:ee:ff", "ifindex": "1",
         "ifdescr": "", "neighbor_type": "dynamic", "state": "reachable", "source": "ipNetToPhysicalTable"}])
    monkeypatch.setattr(snmp, "poll_vlan_fdb", lambda *a, **kw: [
        {"vlan_id": "10", "fdb_id": "10", "mac": "aa:bb:cc:dd:ee:ff", "bridge_port": "1",
         "ifindex": "1", "ifdescr": "", "status": "learned", "source": "Q-BRIDGE-MIB"}])


@pytest.mark.parametrize("target", sorted(site_snmp.CATEGORIES))
def test_collector_worker_dispatch_and_result_schema(monkeypatch, target):
    stub_evidence(monkeypatch)
    if target == "routes":
        monkeypatch.setattr(snmp,"get_oids",lambda host,oids,**kw:[(oids[0],0),(oids[1],6000)])
        monkeypatch.setattr(snmp,"walk_subtree",lambda *a,**kw:[])
    spec = job(target)
    if target == "route_neighbors":
        spec.update(version="v3", credential={"username":"fixture-user","auth_proto":"sha256","auth_pass":"fixture-secret"}, route_scope={"context_name":"ctx-blue","vrf_label":"BLUE"})
    rows = monitor_worker.collect(spec)
    assert rows[0]["status"] == "observed"
    assert site_snmp.validate_result(spec, json.loads(json.dumps(rows))) == rows
    assert (spec["credential"].get("community") or spec["credential"]["auth_pass"]) not in json.dumps(rows)
    if target == "interfaces":
        assert rows[0]["evidence"][0]["in_hc_octets"] == 2**63+1
        assert rows[0]["evidence"][0]["out_hc_octets"] == 2**64-1
        assert rows[0]["evidence"][0]["uptime_ticks"] == 6000


@pytest.mark.parametrize("credential", [{"username": "test"}, {"username": "test", "auth_proto": "sha256", "auth_pass": "a-test-auth-password"},
                                        {"username": "test", "auth_proto": "sha1", "auth_pass": "a-test-auth-password", "priv_proto": "aes128", "priv_pass": "a-test-priv-password"}])
def test_v3_read_only_credential_resolution(monkeypatch, credential):
    def fake(host, **kw):
        assert kw["v3"].username == "test" and kw["version"] == "v3" and kw["retries"] == 0
        assert snmp._STRICT_WALKS.get()
        return dict(FACTS)
    monkeypatch.setattr(snmp, "poll_system", fake)
    assert site_snmp.collect(job(version="v3", credential=credential))[0]["status"] == "observed"
    assert not snmp._STRICT_WALKS.get()


@pytest.mark.parametrize("overrides", [
    {"host": "https://example.test/"}, {"host": "224.0.0.1"}, {"port": True}, {"port": 0},
    {"timeout": float("nan")}, {"timeout": 6}, {"interval_seconds": 1}, {"key": "not-a-key"},
    {"target": "set"}, {"credential": {"community": ""}}, {"credential": {"community": "x", "secret_ref": "forged"}},
    {"version": "v3", "credential": {"username": "test", "auth_proto": "sha1"}},
    {"target": "vendor", "roots": [{"root": "1.3.6.1.4.1.9", "max_values": 401}]},
    {"target": "vendor", "roots": [{"root": "1.3.6.1", "max_values": 2}, {"root": "1.3.6.1.4", "max_values": 2}]},
    {"target": "vendor", "roots": [{"root": "1.3;touch", "max_values": 2}]},
    {"roots": [{"root": "1.3.6.1", "max_values": 2}]}, {"hard_deadline": 1000},
])
def test_bad_assignment_rejected_before_network(overrides):
    with pytest.raises(ValueError):
        _validate_assignment_jobs([job(**overrides)])


@pytest.mark.parametrize("case", ["exception", "oversized", "empty", "duplicate", "float-counter", "out-of-scope"])
def test_unknown_never_exposes_partial_evidence_or_exception(monkeypatch, case):
    stub_evidence(monkeypatch)
    target = "interfaces"
    if case == "exception":
        def fail(*a, **kw):
            raise RuntimeError("private-test-community")
        monkeypatch.setattr(snmp, "poll_interfaces", fail)
    elif case == "oversized":
        monkeypatch.setattr(snmp, "poll_interfaces", lambda *a, **kw: [{"ifindex": str(i), "name": "x" * 1024} for i in range(1, 35)])
    elif case == "empty":
        monkeypatch.setattr(snmp, "poll_interfaces", lambda *a, **kw: [])
    elif case == "duplicate":
        monkeypatch.setattr(snmp, "poll_interfaces", lambda *a, **kw: [{"ifindex": "1"}, {"ifindex": "1"}])
    elif case == "float-counter":
        monkeypatch.setattr(snmp, "poll_interfaces", lambda *a, **kw: [{"ifindex": "1", "in_hc_octets": float(2**63)}])
    else:
        target = "vendor"
        monkeypatch.setattr(snmp, "walk_subtree", lambda *a, **kw: [("1.3.6.1.4.1.99.1", "10")])
    rows = site_snmp.collect(job(target))
    expected = site_snmp.unknown(target, reason={"exception":"internal_failure","oversized":"budget_exceeded","empty":"missing_count_proof","duplicate":"invalid_snapshot","float-counter":"invalid_snapshot","out-of-scope":"invalid_snapshot"}[case])
    if case == 'out-of-scope':
        from netconfig import site_snmp_quality as quality
        assert quality.decode(rows[0]['detail'])['tables'] == {'vendor_root_01':'invalid_snapshot'}
        assert quality.decode(rows[0]['detail'])['reason'] == quality.decode(expected[0]['detail'])['reason']
        assert dict(rows[0],detail=expected[0]['detail']) == expected[0]
    else:
        from netconfig import site_snmp_quality as quality
        diagnostic=quality.decode(rows[0]['detail'])
        assert diagnostic['reason']==quality.decode(expected[0]['detail'])['reason']
        assert set(diagnostic['tables'])==set(quality.allowed_tables(job(target)))
        assert dict(rows[0],detail=expected[0]['detail'])==expected[0]
    assert "private-test-community" not in json.dumps(rows)


def test_vendor_result_scope_and_budget_validation(monkeypatch):
    stub_evidence(monkeypatch)
    spec = job("vendor")
    rows = site_snmp.collect(spec)
    rows[0]["evidence"].append(["1.3.6.1.4.1.99.1", "12"])
    with pytest.raises(ValueError, match="scope"):
        site_snmp.validate_result(spec, rows)
    rows[0]["evidence"] = [["1.3.6.1.4.1.9.1", "1"]] * 2
    with pytest.raises(ValueError, match="duplicate"):
        site_snmp.validate_result(spec, rows)


def test_strict_walk_rejects_limit_and_nonadvancing_result_but_legacy_unchanged(monkeypatch):
    monkeypatch.setattr(snmp, "getnext_v2c", lambda *a, **kw: [(".1.3.6.1.1", 1)])
    assert snmp.walk_table("x", [".1.3.6.1"], max_rows=1)
    with snmp.strict_walks(), pytest.raises(snmp.SNMPError, match="limit"):
        snmp.walk_table("x", [".1.3.6.1"], max_rows=1)
    with snmp.strict_walks(), pytest.raises(snmp.SNMPError, match="Non-advancing"):
        snmp.walk_table("x", [".1.3.6.1"], max_rows=3)
    with snmp.strict_walks(), pytest.raises(snmp.SNMPError, match="Non-advancing"):
        snmp.walk_subtree("x", "1.3.6.1", max_vars=3)
    assert not snmp._STRICT_WALKS.get()


def response_pdu(rid, oid=".1.3.6.1.2.1.1.3.0", status=0, value=60):
    return snmp._tlv(snmp.GET_RESPONSE, snmp.enc_int(rid) + snmp.enc_int(status) + snmp.enc_int(0) +
                     snmp.enc_seq(snmp.enc_seq(snmp.enc_oid(oid), snmp.enc_int(value))))


@pytest.mark.parametrize("fault", [None, "id", "community", "error", "oid", "trailing", "truncated"])
def test_strict_v2c_request_correlation(monkeypatch, fault):
    oid = ".1.3.6.1.2.1.1.3.0"
    def exchange(host, port, payload, timeout, retries):
        _, parts, _ = snmp.decode(payload)
        rid = parts[2][1][0][1]
        body = snmp.enc_seq(snmp.enc_int(1), snmp.enc_octet("wrong" if fault == "community" else "test"),
                            response_pdu(rid + (fault == "id"), oid + (".1" if fault == "oid" else ""), status=int(fault == "error")))
        return body + b"x" if fault == "trailing" else body[:-1] if fault == "truncated" else body
    monkeypatch.setattr(snmp, "_udp_exchange", exchange)
    with snmp.strict_walks():
        if fault is None:
            assert snmp.get_v2c("x", "test", [oid]) == [(oid, 60)]
        else:
            with pytest.raises(snmp.SNMPError):
                snmp.get_v2c("x", "test", [oid])


@pytest.mark.parametrize("privacy", [False, True])
@pytest.mark.parametrize("fault", [None, "hmac", "msgid", "requestid", "engine", "username", "time", "downgrade"])
def test_strict_v3_authenticated_response(monkeypatch, privacy, fault):
    oid = ".1.3.6.1.2.1.1.3.0"
    engine = (b"engine-test", 5, 200)
    auth_key = b"a" * 20
    priv_key = b"b" * 16
    params = snmp.V3Params("test", "sha1", "test-password", "aes128" if privacy else None, "test-privacy" if privacy else None)
    monkeypatch.setattr(snmp, "_localized_for", lambda *a: (hashlib.sha1, 12, auth_key, priv_key))
    def exchange(host, port, payload, timeout, retries):
        _, top, _ = snmp.decode(payload)
        mid = top[1][1][0][1]
        _, fields = snmp._strict_v3_header(payload, mid, encrypted=privacy)
        start, end = fields[4]
        assert hmac.compare_digest(payload[start:end], hmac.new(auth_key, payload[:start]+bytes(12)+payload[end:], hashlib.sha1).digest()[:12])
        new_mid = mid + (fault == "msgid")
        eid = b"wrong-engine" if fault == "engine" else engine[0]
        etime = 500 if fault == "time" else engine[2]
        scoped = snmp.enc_seq(snmp.enc_octet(eid), snmp.enc_octet(b""), response_pdu(mid + (fault == "requestid"), oid))
        salt = b"p" * 8 if privacy else b""
        if privacy:
            import struct
            scoped = snmp.aes.cfb128_encrypt(priv_key, struct.pack(">II", engine[1], etime) + salt, scoped)
        sec = snmp._usm_params(eid, engine[1], etime, b"wrong" if fault == "username" else b"test", bytes(12), salt)
        flags = (0 if fault == "downgrade" else (1 | (2 if privacy else 0)))
        body = snmp._v3_message(new_mid, bytes([flags]), sec, scoped, privacy)
        _, fields = snmp._strict_v3_header(body, new_mid, encrypted=privacy)
        start, end = fields[4]
        digest = hmac.new(auth_key, body, hashlib.sha1).digest()[:12]
        if fault == "hmac":
            digest = bytes([digest[0] ^ 1])+digest[1:]
        return body[:start]+digest+body[end:]
    monkeypatch.setattr(snmp, "_udp_exchange", exchange)
    with snmp.strict_walks():
        if fault is None:
            assert snmp._v3_request("x", params, [oid], snmp.GET_REQUEST, engine) == [(oid, 60)]
        else:
            with pytest.raises(snmp.SNMPError):
                snmp._v3_request("x", params, [oid], snmp.GET_REQUEST, engine)


def test_agent_spool_does_not_store_assignment_credentials(monkeypatch, tmp_path):
    stub_evidence(monkeypatch)
    spec = job()
    sent = []
    now = [0.0]
    class Worker:
        def __init__(self, assigned):
            self.assigned = assigned
        def done(self):
            return True
        def result(self):
            return monitor_worker.collect(self.assigned)
        def stop(self):
            pass
    def transport(config, method, payload=None):
        if method == "GET":
            return {"generation": "g", "jobs": [spec], "lease_seconds": 120, "interval": 60, "last_seq": 0}
        sent.extend(payload["samples"])
        return {"ack": max((x["seq"] for x in payload["samples"]), default=0)}
    spool = Spool(tmp_path / "spool.db", "g")
    try:
        agent = Agent({"generation": "g"}, spool, clock=lambda: now[0], transport=transport, process_factory=Worker)
        agent.tick()
        now[0] = 1
        agent.tick()
        assert spool.pending() == 1
        sample = spool.batch()[0]
        assert sample["rows"][0]["status"] == "observed"
        assert "credential" not in json.dumps(sample)
        assert spec["credential"]["community"] not in (tmp_path / "spool.db").read_bytes().decode("latin1")
        now[0] = 31
        agent.tick()
        assert len(sent) == 1 and spool.pending() == 0
        agent.close()
    finally:
        spool.close()


def test_large_worker_output_does_not_deadlock_on_pipe(monkeypatch):
    real = subprocess.Popen
    body = json.dumps([{"kind": "snmp", "target": "vendor", "detail": "x" * 12000}])
    monkeypatch.setattr(monitor_schedule.subprocess, "Popen", lambda *a, **kw: real(
        [sys.executable, "-c", f"print({body!r})"], **kw))
    process = monitor_schedule.CheckProcess(job("vendor", hard_deadline=90))
    try:
        deadline = time.monotonic()+5
        while not process.done() and time.monotonic() < deadline:
            time.sleep(.01)
        assert process.done()
        assert len(process.result()[0]["detail"]) == 12000
    finally:
        process.stop()


@pytest.mark.parametrize("family,host", [("AF_INET", "127.0.0.1"), ("AF_INET6", "::1")])
def test_real_local_udp_worker_system_group(family, host):
    """Real subprocess, socket and BER exchange against a synthetic loopback agent."""
    import socket
    import threading

    try:
        sock = socket.socket(getattr(socket, family), socket.SOCK_DGRAM)
        sock.bind((host, 0))
    except OSError as exc:
        if "sock" in locals():
            sock.close()
        pytest.skip(f"Loopback UDP unavailable: {exc.__class__.__name__}")
    sock.settimeout(5)
    errors = []
    community = "loopback-test-community"

    def responder():
        try:
            data, addr = sock.recvfrom(65535)
            _, req, _ = snmp.decode(data)
            assert req[1][1] == community.encode()
            pdu = req[2][1]
            oid_list = [oid for oid, _ in snmp._extract_varbinds(pdu)]
            values = {
                snmp.SYS["sysDescr"]: snmp.enc_octet("Loopback agent"),
                snmp.SYS["sysObjectID"]: snmp.enc_oid(".1.3.6.1.4.1.9.1"),
                snmp.SYS["sysUpTime"]: snmp._tlv(snmp.TIMETICKS, b"\x17\x70"),
                snmp.SYS["sysContact"]: snmp.enc_octet(""),
                snmp.SYS["sysName"]: snmp.enc_octet("loopback"),
                snmp.SYS["sysLocation"]: snmp.enc_octet(""),
            }
            resp = snmp._tlv(snmp.GET_RESPONSE, snmp.enc_int(pdu[0][1]) + snmp.enc_int(0) + snmp.enc_int(0) +
                             snmp.enc_seq(*[snmp.enc_seq(snmp.enc_oid(oid), values[oid]) for oid in oid_list]))
            sock.sendto(snmp.enc_seq(snmp.enc_int(1), snmp.enc_octet(community), resp), addr)
        except Exception as exc:
            errors.append(exc)
        finally:
            sock.close()

    thread = threading.Thread(target=responder, daemon=True)
    thread.start()
    spec = job(host=host, port=sock.getsockname()[1], credential={"community": community}, hard_deadline=90)
    proc = monitor_schedule.CheckProcess(spec)
    try:
        until = time.monotonic() + 6
        while not proc.done() and time.monotonic() < until:
            time.sleep(.01)
        assert proc.done()
        rows = proc.result()
        assert rows[0]["status"] == "observed"
        assert rows[0]["evidence"]["sysname"] == "loopback"
        assert rows[0]["evidence"]["uptime_ticks"] == 6000
        assert community not in json.dumps(rows)
    finally:
        proc.stop()
        thread.join(timeout=6)
    assert not errors


@pytest.mark.parametrize('counts,uptimes,expected', [([0,0],[6000,6100],'observed'),([0,1],[6000,6100],'unknown'),([0,0],[6000,100],'unknown'),([None,0],[6000,6100],'unknown'),([False,0],[6000,6100],'unknown')])
def test_empty_interface_requires_stable_explicit_ifnumber(monkeypatch,counts,uptimes,expected):
    stub_evidence(monkeypatch)
    monkeypatch.setattr(snmp,'poll_interfaces',lambda *a,**kw:[])
    readings=iter(zip(counts,uptimes))
    def get(host,oids,**kw):
        n,u=next(readings)
        return [(site_snmp.IF_NUMBER,n),(snmp.SYS['sysUpTime'],u)]
    monkeypatch.setattr(snmp,'get_oids',get)
    spec=job('interfaces')
    result=site_snmp.collect(spec)
    assert result[0]['status']==expected
    if expected=='observed':
        assert result[0]['evidence']==[] and result[0]['empty_proof']['if_number_after']==0
        assert site_snmp.validate_result(spec,result)==result
    else:
        assert 'evidence' not in result[0]


@pytest.mark.parametrize('category,legacy',[('ip_neighbors',False),('ip_neighbors',True),('vlan_fdb',False),('vlan_fdb',True)])
def test_strict_partial_neighbor_walk_not_a_replacement(monkeypatch,category,legacy):
    # A usable row followed by an incomplete row used to yield a partial list
    # which the controller could mistake for the entire table.
    def walk(host,columns,**kwargs):
        first=columns[0]
        if category=='ip_neighbors':
            if first.endswith('4.35.1.2'):
                if legacy:
                    return {}
                return {'1.1.4.192.0.2.1':{columns[0]:1,columns[1]:b'\xc0\x00\x02\x01',columns[2]:b'\xaa\xbb\xcc\xdd\xee\xff'},
                        '1.1.4.192.0.2.2':{columns[0]:1,columns[1]:b'\xc0\x00\x02\x02'}}
            if first.endswith('4.22.1.2'):
                return {'1.192.0.2.1':{columns[0]:b'\xaa\xbb\xcc\xdd\xee\xff'},'1.192.0.2.2':{columns[1]:b'\xc0\x00\x02\x02'}}
        else:
            if first.endswith('17.7.1.2.2.1.2'):
                if legacy:
                    return {}
                return {'10.1.2.3.4.5.6':{first:1},'10.1.2.3.4.5.7':{columns[1]:3}}
            if first.endswith('17.4.3.1.2'):
                return {'1.2.3.4.5.6':{first:1},'1.2.3.4.5.7':{}}
        return {}
    monkeypatch.setattr(snmp,'walk_table',walk)
    central=snmp.poll_ip_neighbors if category=='ip_neighbors' else snmp.poll_vlan_fdb
    # Existing central behavior includes the string 'None' for missing MACs.
    # Keep the legacy path unchanged in this SITE-04-only correction.
    rows=central('192.0.2.1')
    assert len(rows)==(2 if category=='ip_neighbors' else 1)
    if category=='ip_neighbors':
        assert rows[1]['mac']=='None'
    from netconfig import site_snmp_quality as quality
    collected=site_snmp.collect(job(category))
    assert collected[0]['status']=='unknown'
    assert quality.decode(collected[0]['detail'])['reason']=='snmp_failure' 
