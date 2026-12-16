"""SITE-04 read-only collector worker contract.

One category per invocation; no database access, no credential fields in results.
A failed/oversized walk returns Unknown, never a truncated replacement snapshot.
"""
import ipaddress
import json
import math
import re

from . import snmp, topology, site_snmp_quality as quality, site04_positive_network as positive_network
from .icmp import target_host
from . import site04_disappearance as disappearance
from . import site04_adjacency as adjacency
from . import site04_entity as entity
from . import site04_vendor_identity as vendor_identity
from . import site04_route_withdrawal as withdrawal, site04_route_complete as complete_scope, site04_neighbor_negative as neighbor_negative

CATEGORIES = frozenset({"system", "interfaces", "vendor", "ip_neighbors", "vlan_fdb", "lldp", "cdp", "identity", "routes", "route_neighbors"})
MAX_RESULT_BYTES = 14500  # leave room for the existing 16 KB spool envelope
IF_NUMBER = ".1.3.6.1.2.1.2.1.0"
MAX_ROOTS = 12
MAX_VALUES = 400
DEADLINE = 90
_OID = re.compile(r"(?:0|[1-9][0-9]{0,9})(?:\.(?:0|[1-9][0-9]{0,9})){1,63}")


def _oid(value):
    return (isinstance(value, str) and len(value) <= 256 and _OID.fullmatch(value)
            and all(int(part) <= 2**32-1 for part in value.split("."))
            and int(value.split(".")[0]) <= 2
            and (value.startswith("2.") or int(value.split(".")[1]) <= 39))


def validate_job(job):
    if not isinstance(job, dict) or job.get("kind") != "snmp":
        raise ValueError("Invalid SNMP assignment.")
    if job.get("target") not in CATEGORIES:
        raise ValueError("Unsupported SNMP collection category.")
    if not isinstance(job.get("key"), str) or not re.fullmatch(r"[a-f0-9]{64}", job["key"]):
        raise ValueError("Invalid SNMP assignment identity.")
    if not isinstance(job.get("device"), str) or not 1 <= len(job["device"]) <= 128:
        raise ValueError("Invalid SNMP device identity.")
    if not isinstance(job.get("host"), str) or target_host(job["host"]) != job["host"]:
        raise ValueError("Invalid canonical SNMP host.")
    if type(job.get("port")) is not int or not 1 <= job["port"] <= 65535:
        raise ValueError("Invalid SNMP port.")
    timeout = job.get("timeout")
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or not .1 <= timeout <= 5:
        raise ValueError("Invalid SNMP timeout.")
    if type(job.get("interval_seconds")) is not int or not 10 <= job["interval_seconds"] <= 86400:
        raise ValueError("Invalid SNMP interval.")
    credential = job.get("credential")
    if not isinstance(credential, dict):
        raise ValueError("Invalid SNMP credential fields.")
    if job.get("version") == "v2c":
        if set(credential) != {"community"} or not isinstance(credential["community"], str) or not 1 <= len(credential["community"]) <= 256:
            raise ValueError("Invalid SNMPv2c credentials.")
    elif job.get("version") == "v3":
        if not set(credential) <= {"username", "auth_proto", "auth_pass", "priv_proto", "priv_pass"}:
            raise ValueError("Invalid SNMPv3 credential fields.")
        if any(v is not None and (not isinstance(v, str) or len(v) > 256) for v in credential.values()):
            raise ValueError("Invalid SNMPv3 credential fields.")
        try:
            snmp.V3Params(**credential)
        except (TypeError, ValueError, snmp.SNMPError):
            raise ValueError("Invalid SNMPv3 credentials.") from None
    else:
        raise ValueError("Unsupported SNMP version.")
    max_values = 2048 if job.get("chunked") else MAX_VALUES
    max_total = 8192 if job.get("chunked") else MAX_VALUES
    roots = job.get("roots", [])
    if not isinstance(roots, list) or len(roots) > MAX_ROOTS:
        raise ValueError("Invalid SNMP root budget.")
    if job["target"] == "vendor":
        if not roots:
            raise ValueError("Vendor collection requires approved roots.")
        for root in roots:
            if not isinstance(root, dict) or set(root) != {"root", "max_values"} or not _oid(root["root"]) or type(root["max_values"]) is not int or not 1 <= root["max_values"] <= max_values:
                raise ValueError("Invalid vendor root specification.")
        names = [r["root"] for r in roots]
        if any(a == b or a.startswith(b + ".") or b.startswith(a + ".")
               for i, a in enumerate(names) for b in names[i+1:]) or sum(r["max_values"] for r in roots) > max_total:
            raise ValueError("Invalid or overlapping vendor collection budget.")
    elif roots:
        raise ValueError("Unexpected custom SNMP roots.")
    from .site_route_evidence import LARGE_SAMPLE_FLAG, LARGE_PAGES_FLAG, RESUME_FLAG, RESUME_CURSOR, validate_large_sample_job
    validate_large_sample_job(job)
    allowed = {LARGE_SAMPLE_FLAG, LARGE_PAGES_FLAG, RESUME_FLAG, RESUME_CURSOR, "kind", "target", "key", "device", "host", "port", "version", "credential", "timeout", "interval_seconds", "roots", "hard_deadline", "chunked", "route_scope", "route_metrics", "route_fib", "route_fib_resources", "positive_interfaces", "positive_network_resources", disappearance.FLAG, disappearance.EXTENDED, vendor_identity.FLAG, "positive_route_resources", "route_metric_resources", withdrawal.FLAG, complete_scope.FLAG, neighbor_negative.FLAG, neighbor_negative.LEGACY_FLAG, adjacency.FLAG, adjacency.STATS_FLAG, entity.FLAG, entity.UUID_FLAG}
    if not set(job) <= allowed or ("hard_deadline" in job and job["hard_deadline"] != DEADLINE):
        raise ValueError("Unexpected SNMP assignment fields.")
    if "chunked" in job and job["chunked"] is not True:
        raise ValueError("Invalid chunked snapshot negotiation.")
    if 'positive_interfaces' in job and (job['target'] != 'interfaces' or job['positive_interfaces'] is not True):
        raise ValueError('Invalid positive interface projection assignment')
    if 'positive_network_resources' in job and (job['target'] not in positive_network.CATEGORIES or job['positive_network_resources'] is not True):
        raise ValueError('Invalid positive network projection assignment')
    if "positive_route_resources" in job and (job["target"] not in {"routes", "route_neighbors"} or job["positive_route_resources"] is not True):
        raise ValueError("Invalid positive route assignment")
    if 'route_metric_resources' in job and (job['target']!='routes' or
            job['route_metric_resources'] is not True or job.get('positive_route_resources') is not True or
            job.get('route_metrics') is not True):
        raise ValueError('Invalid independent route metric assignment')
    disappearance.validate_job(job)
    withdrawal.validate_job(job)
    complete_scope.validate_job(job)
    neighbor_negative.validate_job(job)
    adjacency.validate_job(job)
    entity.validate_job(job)
    vendor_identity.validate_job(job)
    if 'route_metrics' in job and (job['target']!='routes' or job['route_metrics'] is not True):
        raise ValueError('Invalid route metric capability')
    if "route_fib" in job and (job["target"]!="routes" or job["route_fib"] is not True or "route_scope" not in job):
        raise ValueError("Invalid vendor FIB assignment")
    if "route_fib_resources" in job and (job["target"]!="routes" or job["route_fib_resources"] not in ("cisco", "arista") or "route_scope" not in job):
        raise ValueError("Invalid FIB resource assignment")
    if job["target"]=="route_neighbors" and "route_scope" not in job:
        raise ValueError("Scoped route neighbors require an explicit route context")
    if "route_scope" in job:
        from .site_route_evidence import job_scope
        job_scope(job)
    return job


def unknown(target, *, job=None, reason=None, proof=None, unreturned=False):
    row={"kind": "snmp", "target": target, "status": "unknown", "value": None,
         "detail": quality.encode(reason, proof) if reason is not None else quality.LEGACY}
    if unreturned:
        if not job or job["target"] != target or reason is None or proof is not None:
            raise ValueError("Invalid unreturned diagnostic")
        row["detail"] = quality.encode_tables(reason, {name: "not_collected" for name in quality.allowed_tables(job)})
    if target in {"routes","route_neighbors"} and job and "route_scope" in job:
        from .site_route_evidence import job_scope
        row["route_scope"]=job_scope(job)
    return [row]


def _walk_impl(host, root, limit, kwargs, *, raw_values=False, extended_index=False):
    options = dict(kwargs, raw_values=True) if raw_values else kwargs
    pairs = snmp.walk_subtree(host, root, max_vars=limit + 1, **options)
    seen = set()
    out = []
    for oid, value in pairs:
        valid = _oid(oid)
        # Only the fixed Arista hardware table uses three variable-length
        # DisplayString indices (up to 35 octets each). SMI allows 128 arcs.
        if extended_index and isinstance(oid,str) and len(oid)<=512:
            valid = bool(re.fullmatch(r"1(?:\.(?:0|[1-9][0-9]{0,9})){1,127}",oid)) and all(int(v)<=2**32-1 for v in oid.split('.'))
        if not valid or not (oid == root or oid.startswith(root + ".")) or oid in seen:
            raise ValueError("Invalid SNMP walk evidence.")
        seen.add(oid)
        out.append([oid, value])
    if len(out) > limit:
        raise snmp.SNMPBudgetError("SNMP walk may be incomplete.")
    return out


def _walk(host, root, limit, kwargs, *, raw_values=False, extended_index=False):
    name = quality.table_name(root)
    try:
        rows = _walk_impl(host, root, limit, kwargs, raw_values=raw_values, extended_index=extended_index)
    except Exception as exc:
        quality.record(name, quality.failure_reason(exc))
        raise
    quality.record(name, 'walk_values_returned' if rows else 'empty_unproven')
    return rows


def _text(value, maximum=4096):
    return isinstance(value, str) and len(value) <= maximum


def _integer(value, bits):
    return type(value) is int and 0 <= value < 2**bits


def _ifindex(value, optional=False):
    return (optional and value == "") or (isinstance(value, str) and bool(re.fullmatch(r"[1-9][0-9]{0,9}", value)) and int(value) < 2**31)


def _mac(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}", value))


def _validate_pairs(pairs, roots):
    if not isinstance(pairs, list) or len(pairs) > sum(limit for _, limit in roots):
        raise ValueError("Invalid OID evidence budget.")
    counts = {root: 0 for root, _ in roots}
    limits = dict(roots)
    seen = set()
    for pair in pairs:
        if not isinstance(pair, list) or len(pair) != 2 or not _oid(pair[0]) or not _text(pair[1]):
            raise ValueError("Invalid OID evidence.")
        oid = pair[0]
        matching = [root for root in counts if oid == root or oid.startswith(root + ".")]
        if len(matching) != 1 or oid in seen:
            raise ValueError("Out-of-scope or duplicate OID evidence.")
        root = matching[0]
        counts[root] += 1
        if counts[root] > limits[root]:
            raise ValueError("OID result exceeds the assigned root budget.")
        seen.add(oid)


def validate_result(job, rows, *, _worker_preliminary=False):
    """Validate an untrusted result against its assignment (no database side effects)."""
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise ValueError("Invalid SNMP result envelope.")
    row = rows[0]
    if (row.get("kind") != "snmp" or row.get("target") != job["target"] or row.get("value") is not None
            or not _text(row.get("detail"), 1500)):
        raise ValueError("SNMP result does not match the assignment.")
    fields = {"kind", "target", "status", "value", "detail"}
    if entity.FIELD in row:
        entity.validate_job(job)
        if job.get(entity.FLAG) is not True:
            raise ValueError('Unassigned ENTITY component report')
        validate_result(job,[{k:v for k,v in row.items() if k!=entity.FIELD}],_worker_preliminary=_worker_preliminary)
        entity.validate(row)
        if entity.UUID_FIELD in row[entity.FIELD] and job.get(entity.UUID_FLAG) is not True:
            raise ValueError('Unassigned ENTITY UUID evidence')
        if len(json.dumps(rows,allow_nan=False).encode('utf-8'))>512*1024:
            raise ValueError('ENTITY evidence exceeds budget')
        return rows
    if adjacency.FIELD in row:
        adjacency.validate_job(job)
        if job.get(adjacency.FLAG) is not True:
            raise ValueError('Unassigned adjacency report')
        validate_result(job,[{k:v for k,v in row.items() if k!=adjacency.FIELD}],_worker_preliminary=_worker_preliminary)
        adjacency.validate(row)
        if (adjacency.STATS_FIELD in row[adjacency.FIELD]) != (job.get(adjacency.STATS_FLAG) is True):
            raise ValueError('LLDP statistics evidence does not match negotiated assignment')
        if len(json.dumps(rows,allow_nan=False).encode('utf-8'))>512*1024:
            raise ValueError('Adjacency evidence exceeds budget')
        return rows
    if neighbor_negative.FIELD in row:
        neighbor_negative.validate_job(job)
        if job.get(neighbor_negative.FLAG) is not True:
            raise ValueError('Unassigned scoped neighbor negative report')
        validate_result(job,[{k:v for k,v in row.items() if k!=neighbor_negative.FIELD}],_worker_preliminary=_worker_preliminary)
        if 'legacy_invalid' in row[neighbor_negative.FIELD] and job.get(neighbor_negative.LEGACY_FLAG) is not True:
            raise ValueError('Unassigned legacy invalidation proof')
        neighbor_negative.validate(row)
        if len(json.dumps(rows,allow_nan=False).encode('utf-8'))>512*1024:
            raise ValueError('Neighbor report exceeds result budget')
        return rows
    if complete_scope.FIELD in row:
        complete_scope.validate_job(job)
        if job.get(complete_scope.FLAG) is not True:
            raise ValueError("Unassigned complete scope report")
        validate_result(job,[{k:v for k,v in row.items() if k!=complete_scope.FIELD}],_worker_preliminary=_worker_preliminary)
        complete_scope.validate(row)
        if len(json.dumps(rows,allow_nan=False).encode("utf-8"))>512*1024:
            raise ValueError("Complete scope exceeds result budget")
        return rows
    if withdrawal.FIELD in row:
        withdrawal.validate_job(job)
        if job.get(withdrawal.FLAG) is not True:
            raise ValueError("Unassigned withdrawal report")
        stripped = {k:v for k,v in row.items() if k!=withdrawal.FIELD}
        validate_result(job,[stripped],_worker_preliminary=_worker_preliminary)
        withdrawal.validate(row)
        if len(json.dumps(rows,allow_nan=False).encode("utf-8"))>512*1024:
            raise ValueError("Withdrawal exceeds result budget")
        return rows
    scoped = disappearance.FIELD in row
    if scoped:
        disappearance.validate_job(job)
        if not disappearance.enabled(job):
            raise ValueError('Unassigned resource authority')
        if isinstance(row[disappearance.FIELD],dict) and disappearance.INVALID_FDB in row[disappearance.FIELD] and job.get(disappearance.EXTENDED) is not True:
            raise ValueError('Unassigned exact FDB negative authority')
        fields.add(disappearance.FIELD)
    if row.get("status") == "unknown":
        diagnostic = quality.decode(row["detail"])
        quality.validate_tables(diagnostic, job, "unknown")
        if diagnostic["reason"] == "dynamic_fdb_zero_reported" and (job["target"] != "vlan_fdb" or job.get("version") != "v3" or not snmp.V3Params(**job["credential"]).auth_proto):
            raise ValueError("Scoped FDB report requires authenticated FDB assignment")
        if job["target"] in {"routes","route_neighbors"} and "route_scope" in job:
            from .site_route_evidence import job_scope
            if set(row)!=fields|{"route_scope"} or row["route_scope"]!=job_scope(job):
                raise ValueError("Unknown route result lacks its assigned context")
        elif set(row) != fields:
            raise ValueError("Unexpected Unknown result fields.")
        if scoped:
            disappearance.validate_report(job['target'], row)
            if len(json.dumps(rows,allow_nan=False).encode('utf-8')) > (512*1024 if job.get('chunked') else MAX_RESULT_BYTES):
                raise ValueError('Resource authority exceeds budget')
        return rows
    positive = row.get('positive_only') is True
    positive_if = job['target'] == 'interfaces' and job.get('positive_interfaces') is True
    positive_net = job['target'] in positive_network.CATEGORIES and job.get('positive_network_resources') is True
    positive_vi = vendor_identity.enabled(job)
    positive_route = job.get("positive_route_resources") is True and job["target"] in {"routes", "route_neighbors"}
    if 'positive_only' in row and (not positive or not (positive_if or positive_net or positive_vi or positive_route) or not row.get('evidence')):
        raise ValueError('Invalid positive-only evidence')
    if (positive_if or positive_net or positive_vi or positive_route) and row.get('evidence') and not positive:
        raise ValueError('Positive-only assignment requires explicit result mode')
    if positive and row["detail"] and not row["detail"].startswith(quality.TABLE_PREFIXES):
        raise ValueError("Positive-only detail must be a scoped table report")
    if row["detail"].startswith(quality.PREFIX):
        raise ValueError("Unknown diagnostic on observed result")
    if row["detail"].startswith(quality.TABLE_PREFIXES):
        diagnostic = quality.decode(row["detail"])
        # Critical gaps can accompany explicitly positive-only IF evidence,
        # but may never give the entire table replacement authority.
        gap_report = positive and diagnostic['reason'] == 'missing_identity'
        quality.validate_tables(diagnostic, job, 'unknown' if gap_report else 'observed')
        if gap_report and not any(v == 'invalid_or_incomplete' for v in diagnostic['tables'].values()):
            raise ValueError('Missing critical interface gap evidence')
        if job["target"] == "vendor" and not positive_vi:
            raise ValueError("Partial vendor coverage is Unknown")
        tables=diagnostic['tables']
        if positive and positive_if and (set(tables) != {'if_table','ifx_table'}
                         or tables['if_table'] not in {'walk_values_returned','partial_columns','invalid_or_incomplete'}
                         or tables['ifx_table'] not in {'walk_values_returned','partial_columns','invalid_or_incomplete','empty_unproven'}):
            raise ValueError('Positive-only rows contradict returned table coverage')
        if job['target']=='identity' and not positive_vi and any(v=='empty_unproven' for v in tables.values()):
            raise ValueError('Unproven identity subtable absence')
        if not (positive and positive_net) and job['target']=='vlan_fdb' and any(tables.get(name)=='invalid_or_incomplete' for name in ('bridge_ports','vlan_fdb_mapping')):
            raise ValueError('Incomplete FDB mapping')
        if not (positive and positive_net) and job['target']=='vlan_fdb' and tables.get('bridge_ports')=='empty_unproven':
            raise ValueError('Unproven bridge port mapping absence')
    empty_interfaces = (job["target"] == "interfaces" and row.get("evidence") == [])
    if row.get("status") != "observed" or set(row) != fields | {"evidence"} | ({"empty_proof"} if empty_interfaces else set()) | ({"positive_only"} if positive else set()):
        raise ValueError("Invalid SNMP result status or fields.")
    if empty_interfaces:
        proof = row["empty_proof"]
        if (not isinstance(proof, dict) or set(proof) != {"if_number_before","if_number_after","uptime_before","uptime_after"}
                or any(not _integer(v,32) for v in proof.values())
                or proof["if_number_before"] != 0 or proof["if_number_after"] != 0
                or proof["uptime_before"] > proof["uptime_after"]):
            raise ValueError("Empty interface snapshot requires a stable zero ifNumber proof.")
    if len(json.dumps(rows, allow_nan=False).encode("utf-8")) > (512 * 1024 if job.get("chunked") else MAX_RESULT_BYTES):
        raise ValueError("SNMP snapshot exceeds the result budget.")
    evidence = row["evidence"]
    target = job["target"]
    if not evidence and not empty_interfaces:
        raise ValueError("Empty snapshot is not authoritative.")
    if target == "system":
        texts = {"sysdescr", "sysobjectid", "uptime", "contact", "sysname", "location"}
        if (not isinstance(evidence, dict) or set(evidence) != texts | {"reachable", "uptime_ticks"}
                or evidence["reachable"] is not True or not all(_text(evidence[k]) for k in texts)
                or not _oid(evidence["sysobjectid"].lstrip("."))
                or not _integer(evidence["uptime_ticks"], 32)):
            raise ValueError("Invalid SNMP system snapshot.")
    elif target == "interfaces":
        if not isinstance(evidence, list) or len(evidence) > 4096:
            raise ValueError("Invalid interface snapshot.")
        indexes = set()
        texts = {"descr", "name", "alias", "phys", "admin", "oper"}
        for item in evidence:
            if (not isinstance(item, dict) or not set(item) <= set(snmp.IF) | {"ifindex", "uptime_ticks"}
                    or not _ifindex(item.get("ifindex")) or item["ifindex"] in indexes
                    or not _integer(item.get("uptime_ticks"), 32)):
                raise ValueError("Invalid interface identity or uptime.")
            indexes.add(item["ifindex"])
            if (positive or row['detail'].startswith(quality.RESOURCE_PREFIX)) and not quality.interface_core(item):
                raise ValueError('Unproven interface resource identity')
            for key, value in item.items():
                if key == "ifindex":
                    continue
                if key in texts:
                    if not _text(value, 1024):
                        raise ValueError("Invalid interface text.")
                elif not _integer(value, 64 if key.endswith("_hc_octets") else 32):
                    raise ValueError("Invalid interface counter.")
        if row['detail'].startswith(quality.RESOURCE_PREFIX):
            for table, idx, reason in diagnostic['resources']:
                if positive and diagnostic['reason'] == 'missing_identity':
                    # Core gaps and orphan IF-X rows cannot also be positive.
                    if idx in indexes and (table == 'if_table' or reason not in {'partial_columns','optional_ifx_missing'}):
                        raise ValueError('Positive interface contradicts resource gap')
                elif idx not in indexes:
                    raise ValueError('Observed resource hint lacks its interface row')
    elif target == "routes":
        from .site_route_evidence import validate, job_scope, MAX_ROUTES, LARGE_SAMPLE_FLAG, LARGE_PAGES_FLAG, LARGE_PAGES_FIELD, RESUME_FLAG
        validate(evidence,job_scope(job),positive_only=positive_route)
        if evidence['count_before']>MAX_ROUTES and job.get(LARGE_SAMPLE_FLAG) is not True:
            raise ValueError('Unassigned large route sample')
        if evidence['count_before']>MAX_ROUTES and (LARGE_PAGES_FIELD in evidence)!=(job.get(LARGE_PAGES_FLAG) is True):
            raise ValueError('Unassigned or missing paged route scan')
        if 'start_index' in evidence.get(LARGE_PAGES_FIELD, {}) and job.get(RESUME_FLAG) is not True:
            raise ValueError('Unassigned resumed route window')
        from .site04_route_projection import independent_metric_gaps
        independent=any('metric_states' in r for r in evidence['rows'])
        if independent != (job.get('route_metric_resources') is True):
            raise ValueError('Unassigned or missing independent metric evidence')
        if positive_route and not row["detail"] and not _worker_preliminary and (evidence["count_before"]>MAX_ROUTES or len(evidence["rows"]) != evidence["count_before"] or independent_metric_gaps(evidence)):
            raise ValueError("Positive route evidence requires table report")
        if positive_route and row["detail"]:
            from .site04_route_projection import validate_route_report
            validate_route_report(evidence,diagnostic)
        if "vendor_fib" in evidence and job.get("route_fib") is not True:
            raise ValueError("Unassigned vendor FIB evidence")
        if "fib_resources" in evidence:
            from .site_fib_resources import validate as validate_resources
            if not job.get("route_fib_resources"):
                raise ValueError("Unassigned FIB resource evidence")
            validate_resources(evidence["fib_resources"],job["route_fib_resources"])
        if row["detail"].startswith(quality.TABLE_PREFIXES):
            quality.validate_optional_route_coverage(evidence, diagnostic)
    elif target == "route_neighbors":
        from .site_route_evidence import job_scope
        if not isinstance(evidence,dict) or set(evidence)!={"scope","rows"} or evidence["scope"]!=job_scope(job):
            raise ValueError("Scoped neighbor evidence does not match assignment")
        nested_job = dict(job,target="ip_neighbors")
        nested_job.pop("positive_route_resources",None)
        nested_job.pop(neighbor_negative.FLAG,None)
        nested_job.pop(neighbor_negative.LEGACY_FLAG,None)
        if job.get(neighbor_negative.LEGACY_FLAG) is True and any(
                r.get('source')=='ipNetToMediaTable' and r.get('neighbor_type') not in ('dynamic','static')
                for r in evidence['rows']):
            raise ValueError('Untyped legacy positive neighbor')
        if positive_route:
            nested_job["positive_network_resources"] = True
        validate_result(nested_job,[dict(row,target="ip_neighbors",evidence=evidence["rows"])], _worker_preliminary=_worker_preliminary)
    elif target == "vendor":
        _validate_pairs(evidence, [(r["root"], r["max_values"]) for r in job["roots"]])
        if positive_vi:
            vendor_identity.validate_coverage(job,row,quality.decode(row["detail"]),preliminary=_worker_preliminary)
    elif target == "lldp":
        if not isinstance(evidence, dict) or set(evidence) != {"remote", "local"} or not evidence["remote"]:
            raise ValueError("Invalid LLDP snapshot.")
        _validate_pairs(evidence["remote"], [(topology.LLDP_REM_BASE, 512)])
        _validate_pairs(evidence["local"], [(topology.LLDP_LOC_PORT_DESC, 256)])
        if row['detail'].startswith(quality.TABLE_PREFIXES) and not topology.neighbor_evidence(target, evidence):
            raise ValueError('Unparseable LLDP coverage')
    elif target == "cdp":
        _validate_pairs(evidence, [(topology.CDP_CACHE_BASE,512)])
        if row['detail'].startswith(quality.TABLE_PREFIXES) and not topology.neighbor_evidence(target, evidence):
            raise ValueError('Unparseable CDP coverage')
    elif target == "identity":
        if not isinstance(evidence,dict) or set(evidence)!={"local","entity"} or not (evidence["local"] or evidence["entity"]):
            raise ValueError("Invalid topology identity snapshot.")
        _validate_pairs(evidence["local"], [(oid.lstrip("."),1) for oid in topology.LLDP_LOCAL_IDENTITY.values()])
        _validate_pairs(evidence["entity"], [(oid.lstrip("."),256) for oid in topology.ENTITY_COLUMNS.values()])
        if positive_vi:
            vendor_identity.validate_coverage(job,row,quality.decode(row["detail"]),preliminary=_worker_preliminary)
    elif target in {"ip_neighbors", "vlan_fdb"}:
        if not isinstance(evidence, list) or len(evidence) > 512:
            raise ValueError("Invalid neighbor/FDB snapshot.")
        expected = ({"ip", "address_family", "mac", "ifindex", "ifdescr", "neighbor_type", "state", "source"}
                    if target == "ip_neighbors" else {"vlan_id", "fdb_id", "mac", "bridge_port", "ifindex", "ifdescr", "status", "source"})
        for item in evidence:
            if (not isinstance(item, dict) or set(item) != expected or not all(_text(v, 1024) for v in item.values())
                    or not _mac(item["mac"]) or not _ifindex(item["ifindex"], optional=target == "vlan_fdb")):
                raise ValueError("Invalid neighbor/FDB record.")
            if target == "ip_neighbors":
                if item["address_family"] != "ipv" + str(ipaddress.ip_address(item["ip"]).version) or item["source"] not in {"ipNetToPhysicalTable", "ipNetToMediaTable"}:
                    raise ValueError("Invalid IP neighbor identity.")
            elif (item["source"] not in {"Q-BRIDGE-MIB", "BRIDGE-MIB"} or
                  (item["vlan_id"] and not (item["vlan_id"].isdigit() and 1 <= int(item["vlan_id"]) <= 4094))):
                raise ValueError("Invalid VLAN FDB identity.")
        if target=='vlan_fdb' and row['detail'].startswith(quality.TABLE_PREFIXES):
            if quality.decode(row['detail'])['tables'].get('vlan_fdb_mapping')=='empty_unproven' and any(r['source']=='Q-BRIDGE-MIB' for r in evidence):
                raise ValueError('Unproven VLAN mapping absence')
    else:
        raise ValueError("Unsupported SNMP result category.")
    if positive and positive_net:
        normalized = topology.neighbor_evidence(target,evidence) if target in {'lldp','cdp'} else evidence
        positive_network.validate_rows(target,normalized)
        if target in {'ip_neighbors','vlan_fdb'} and not row['detail'] and not _worker_preliminary:
            raise ValueError('Positive normalized network evidence requires table report')
        if row['detail']:
            positive_network.validate_report(target,normalized,diagnostic)
    if scoped:
        disappearance.validate_report(target,row)
    return rows



def _interface_count_proof(host, kwargs):
    """Explicit read of IF-MIB ifNumber plus uptime; missing is not zero."""
    uptime_oid=snmp.SYS["sysUpTime"]
    pairs=snmp.get_oids(host,[IF_NUMBER,uptime_oid],**kwargs)
    if len(pairs)!=2:
        raise quality.EvidenceError("missing_count_proof")
    values={oid.lstrip("."):v for oid,v in pairs}
    count=values.get(IF_NUMBER.lstrip("."))
    uptime=values.get(uptime_oid.lstrip("."))
    if not _integer(count,32) or count != 0 or not _integer(uptime,32):
        raise quality.EvidenceError("missing_count_proof")
    return count,uptime

def _collection_kwargs(job):
    kwargs = {"version": job["version"], "port": job["port"], "timeout": job["timeout"], "retries": 0}
    if job["version"] == "v3":
        kwargs["v3"] = snmp.V3Params(**job["credential"], context_name=job.get("route_scope",{}).get("context_name",""))
    else:
        kwargs["community"] = job["credential"]["community"]
    return kwargs


def _collect(job, kwargs=None):
    validate_job(job)
    target = job["target"]
    kwargs = _collection_kwargs(job) if kwargs is None else kwargs
    proof = None
    try:
        with snmp.strict_walks():
            if target == "system":
                try:
                    evidence = snmp.poll_system(job["host"], **kwargs)
                except Exception as exc:
                    quality.record("system_identity",quality.failure_reason(exc))
                    raise
                quality.record("system_identity", "walk_values_returned" if evidence.get("sysobjectid") else "missing_identity")
                if not evidence.get("reachable") or not _oid(str(evidence.get("sysobjectid") or "").lstrip(".")):
                    return unknown(target,job=job,reason="missing_identity")
            elif target == "interfaces":
                facts = snmp.poll_system(job["host"], **kwargs)
                evidence = snmp.poll_interfaces(job["host"], **kwargs)
                if len({r["ifindex"] for r in evidence}) != len(evidence):
                    raise ValueError("Duplicate interface evidence.")
                if not evidence:
                    # Never infer a complete empty table from GETNEXT leaving
                    # the subtree. Only explicit zero cardinality on both
                    # sides of a second complete walk establishes IF-MIB empty.
                    if not facts.get("reachable") or not _integer(facts.get("uptime_ticks"),32):
                        raise ValueError("Missing system evidence.")
                    count1,up1=_interface_count_proof(job["host"],kwargs)
                    if snmp.poll_interfaces(job["host"],**kwargs):
                        raise quality.EvidenceError("unstable_snapshot")
                    count2,up2=_interface_count_proof(job["host"],kwargs)
                    if up2 < up1:
                        raise quality.EvidenceError("unstable_snapshot")
                    proof=dict(if_number_before=count1,if_number_after=count2,uptime_before=up1,uptime_after=up2)
                evidence = [dict(row, uptime_ticks=facts.get("uptime_ticks")) for row in evidence]
            elif vendor_identity.enabled(job):
                evidence = vendor_identity.collect(job,kwargs,_walk)
            elif target == "vendor":
                evidence = []
                seen = set()
                for spec in job["roots"]:
                    for oid, value in _walk(job["host"], spec["root"], spec["max_values"], kwargs):
                        if oid in seen:
                            raise ValueError("Overlapping vendor evidence.")
                        seen.add(oid)
                        evidence.append([oid, value])
            elif target == "routes":
                from .site_route_evidence import collect as collect_routes, job_scope
                evidence = collect_routes(job["host"],kwargs,_walk,job_scope(job),metrics=job.get('route_metrics',False),vendor_fib=job.get('route_fib',False),fib_resources=job.get('route_fib_resources'),positive_only=job.get('positive_route_resources',False),independent_metrics=job.get('route_metric_resources',False),large_sample=job.get('route_large_sample',False),large_pages=job.get('route_large_pages',False),resume_cursor=job.get('route_resume_cursor'))
            elif target == "route_neighbors":
                from .site_route_evidence import job_scope
                neighbors=snmp.poll_ip_neighbors(job["host"],**kwargs)
                if not neighbors:
                    return unknown(target,job=job,reason="empty_unproven")
                evidence=dict(scope=job_scope(job),rows=neighbors)
            elif target == "ip_neighbors":
                evidence = snmp.poll_ip_neighbors(job["host"], **kwargs)
            elif target == "vlan_fdb":
                evidence = snmp.poll_vlan_fdb(job["host"], **kwargs)
                if not evidence:
                    report = quality.fdb_zero_report(job["host"], kwargs, _walk, snmp.poll_vlan_fdb)
                    if report is not None:
                        return unknown(target,job=job,reason="dynamic_fdb_zero_reported",proof=report)
                    # Do not hide an already reported contradictory port observation.
                    try:
                        report = quality.bridge_zero_report(job["host"], kwargs, _walk)
                    except Exception as exc:
                        quality.record("bridge_ports", quality.failure_reason(exc), replace=True)
                        raise
                    if report is not None:
                        quality.record("bridge_ports", "counted_zero_view", replace=True)
                        rows = unknown(target,job=job)
                        rows[0]["detail"] = quality.encode_tables(quality.BRIDGE_ZERO, {"bridge_ports":"counted_zero_view"}, report)
                        return rows
            elif target == "cdp":
                evidence = _walk(job["host"],topology.CDP_CACHE_BASE,512,kwargs)
            elif target == "identity":
                try:
                    local = snmp.get_oids(job["host"],list(topology.LLDP_LOCAL_IDENTITY.values()),**kwargs)
                except Exception as exc:
                    quality.record("lldp_local_identity", quality.failure_reason(exc))
                    raise
                present={oid.lstrip('.') for oid,v in local if v is not None}
                expected={oid.lstrip('.') for oid in topology.LLDP_LOCAL_IDENTITY.values()}
                quality.record("lldp_local_identity", "walk_values_returned" if present==expected else "partial_columns" if present else "empty_unproven")
                evidence={"local":[[oid.lstrip("."),snmp._fmt_value(value)] for oid,value in local if value is not None],"entity":[]}
                for root in topology.ENTITY_COLUMNS.values():
                    evidence["entity"].extend(_walk(job["host"],root.lstrip("."),256,kwargs))
            else:
                evidence = {"remote": _walk(job["host"], topology.LLDP_REM_BASE, 512, kwargs),
                            "local": _walk(job["host"], topology.LLDP_LOC_PORT_DESC, 256, kwargs)}
        # Other empty/unsupported tables lack a positive cardinality proof.
        # Do not grant them authority to clear a previous snapshot.
        if (not evidence and proof is None) or (target == "lldp" and not evidence["remote"]) or (target == "identity" and not (evidence["local"] or evidence["entity"])):
            return unknown(target,job=job,reason="empty_unproven")
        if target in {"lldp", "cdp"} and job.get("positive_network_resources"):
            evidence = positive_network.salvage_links(target,evidence)
        if target in {"lldp", "cdp"} and not topology.neighbor_evidence(target, evidence):
            quality.record("lldp_remote" if target == "lldp" else "cdp_cache", "invalid_or_incomplete", replace=True)
            table = "lldp_remote" if target == "lldp" else "cdp_cache"
            pairs = evidence['remote'] if target == 'lldp' else evidence
            base = topology.LLDP_REM_BASE if target == 'lldp' else topology.CDP_CACHE_BASE
            parsed = (topology.parse_lldp_walk(pairs, evidence['local']) if target == 'lldp' else topology.parse_cdp_walk(pairs))
            valid = {r['raw_index'] for r in parsed if r.get('local_port_num') and 0 < int(r['local_port_num']) < 2**31 and (r.get('sys_name') or r.get('chassis_id'))}
            for oid, _ in pairs:
                if oid.startswith(base+'.'):
                    idx = oid[len(base)+1:].partition('.')[2]
                    if idx not in valid:
                        quality.record_resource(table, idx, 'missing_identity')
            return unknown(target,job=job,reason="invalid_snapshot")
        rows = [{"kind": "snmp", "target": target, "status": "observed", "value": None,
                 "detail": "", "evidence": evidence}]
        if evidence and (target == 'interfaces' and job.get('positive_interfaces') or target in positive_network.CATEGORIES and job.get('positive_network_resources') or vendor_identity.enabled(job) or job.get("positive_route_resources")):
            rows[0]['positive_only'] = True
        if proof is not None:
            rows[0]["empty_proof"] = proof
        # Never truncate; no credential fields are copied into the result envelope.
        if len(json.dumps(rows, allow_nan=False).encode("utf-8")) > (512 * 1024 if job.get("chunked") else MAX_RESULT_BYTES):
            return unknown(target,job=job,reason="budget_exceeded")
        return validate_result(job, rows, _worker_preliminary=True)
    except quality.EvidenceError as exc:
        return unknown(target,job=job,reason=exc.reason)
    except snmp.SNMPNoResponse:
        return unknown(target,job=job,reason="no_response")
    except snmp.SNMPAccessError:
        return unknown(target,job=job,reason="reported_access_denied")
    except snmp.SNMPBudgetError:
        return unknown(target,job=job,reason="budget_exceeded")
    except TimeoutError:
        return unknown(target,job=job,reason="timeout")
    except snmp.SNMPError:
        return unknown(target,job=job,reason="snmp_failure")
    except (ValueError, TypeError, KeyError, OverflowError):
        return unknown(target,job=job,reason="invalid_snapshot")
    except Exception:
        # Network/library error text can contain credentials or untrusted data.
        return unknown(target,job=job,reason="internal_failure")


def _collect_quality(job, kwargs=None):
    """Collect one bounded category and preserve actual table-level diagnostics."""
    validate_job(job)
    resource_report = {'entries': set(), 'truncated': False}
    with quality.capture(job, resource_report) as states:
        rows = _collect(job) if kwargs is None else _collect(job, kwargs)
    row = rows[0]
    if not states and row['status'] == 'observed':
        if vendor_identity.enabled(job) or job.get('positive_route_resources') or job.get('positive_network_resources') and job['target'] in {'ip_neighbors','vlan_fdb'}:
            return unknown(job['target'],job=job,reason='invalid_snapshot',unreturned=True)
        return rows
    diagnostic = quality.decode(row['detail'])
    tables = {name: states.get(name, 'not_collected') for name in quality.allowed_tables(job)}
    if job['target'] == 'routes' and row['status']=='observed':
        evidence=row['evidence']
        # Raw values may still fail adapter normalization. Do not call
        # those rows observed when the normalized adapter is unavailable.
        optional = {'route_targets': evidence.get('route_targets'), 'cisco_cef': evidence.get('vendor_fib')}
        optional.update({t['adapter']:t for t in evidence.get('fib_resources', {}).get('tables', [])})
        for name, report in optional.items():
            if name in tables and report and report.get('state') == 'unavailable' and tables[name] == 'walk_values_returned':
                tables[name] = 'invalid_or_incomplete'
        if 'route_metrics' in tables and evidence['rows'] and any(None in r.get('metrics', []) for r in evidence['rows']):
            if job.get('route_metric_resources'):
                # Exact cell reasons are in the validated vectors. The aggregate
                # is coverage only, not a missing core route identity.
                tables['route_metrics'] = 'partial_columns'
            elif tables['route_metrics'] == 'walk_values_returned':
                tables['route_metrics'] = 'invalid_or_incomplete'
        # Existing count-proven route zero is not an unproven empty.
        if not evidence['rows']:
            tables.pop('route_rows', None)
    if row.get('positive_only'):
        if any(v == 'invalid_or_incomplete' for v in tables.values()):
            row['detail'] = quality.resource_detail('missing_identity', tables, resource_report)
        elif any(v != 'walk_values_returned' for v in tables.values()):
            row['detail'] = quality.resource_detail('partial_coverage', tables, resource_report)
        if len(json.dumps(rows, allow_nan=False).encode('utf-8')) > (512*1024 if job.get('chunked') else MAX_RESULT_BYTES):
            rows = unknown(job['target'], job=job, reason='budget_exceeded')
            rows[0]['detail'] = quality.resource_detail('budget_exceeded', tables, resource_report)
        try:
            return validate_result(job, rows)
        except ValueError:
            rows = unknown(job['target'],job=job,reason='invalid_snapshot')
            rows[0]['detail'] = quality.resource_detail('invalid_snapshot',tables,resource_report)
            return validate_result(job,rows)
    if row['status'] == 'observed':
        # Do not replace a whole vendor snapshot with a strict subset of its
        # assigned roots: a hidden/empty root has no negative authority.
        if job['target'] == 'vendor' and any(v != 'walk_values_returned' for v in tables.values()):
            rows = unknown(job['target'], job=job, reason='empty_unproven')
            row = rows[0]
            diagnostic = quality.decode(row['detail'])
        elif (job['target'] == 'identity' and any(v == 'empty_unproven' for v in tables.values())
              or job['target'] == 'vlan_fdb' and (tables.get('bridge_ports') == 'empty_unproven'
                  or tables.get('vlan_fdb_mapping') == 'empty_unproven' and any(r['source']=='Q-BRIDGE-MIB' for r in row['evidence']))):
            # A missing required mapping/identity component must not replace
            # previously retained canonical identity or FDB mapping.
            rows = unknown(job['target'],job=job,reason='missing_identity')
            row = rows[0]
            diagnostic = quality.decode(row['detail'])
        else:
            evidence = row['evidence']
            if job['target'] == 'interfaces' and not evidence:
                tables.pop('if_table', None)
            if not tables or all(v == 'walk_values_returned' for v in tables.values()):
                return rows
            row['detail'] = quality.resource_detail('partial_coverage', tables, resource_report)
            if len(json.dumps(rows, allow_nan=False).encode('utf-8')) > (512*1024 if job.get('chunked') else MAX_RESULT_BYTES):
                rows = unknown(job['target'],job=job,reason='budget_exceeded')
                rows[0]['detail'] = quality.resource_detail('budget_exceeded', tables, resource_report)
            return validate_result(job, rows)
    reason = diagnostic['reason']
    row['detail'] = quality.resource_detail(reason, tables, resource_report, diagnostic.get('proof'))
    return validate_result(job, rows)


def collect(job):
    """Optionally bracket a positive snapshot and explicit scoped negative proof.

    Failure to obtain the extra proof does not change existing collection authority.
    No additional retries; the worker's existing absolute deadline still applies.
    """
    validate_job(job)
    if job.get(entity.FLAG) is True:
        return entity.collect(job,_collect_quality)
    if job.get(adjacency.FLAG) is True:
        return adjacency.collect(job,_collect_quality)
    if job.get(neighbor_negative.FLAG) is True:
        return neighbor_negative.collect(job,_collect_quality)
    if job.get(withdrawal.FLAG) is True:
        return withdrawal.collect(job,_collect_quality)
    if not disappearance.enabled(job):
        return _collect_quality(job)
    kwargs = _collection_kwargs(job)
    with snmp.strict_walks():
        try:
            before, up1 = disappearance.identity_sample(job,kwargs)
        except (snmp.SNMPError, TimeoutError, ValueError, TypeError, KeyError, OSError, OverflowError):
            return _collect_quality(job,kwargs)
        rows = _collect_quality(job,kwargs)
        row = rows[0]
        try:
            scopes = disappearance.scopes(job,kwargs,row)
            exact_fdb = disappearance.invalid_fdb_scopes(job,kwargs,row) if not scopes else []
            if not scopes and not exact_fdb and row['status'] != 'observed':
                return rows
            after, up2 = disappearance.identity_sample(job,kwargs)
            if before != after or up2 < up1:
                return rows
            extended = [dict(row, resource_authority=dict(identity=before,uptime_before=up1,uptime_after=up2,scopes=scopes))]
            if exact_fdb:
                extended[0][disappearance.FIELD][disappearance.INVALID_FDB] = exact_fdb
            return validate_result(job,extended)
        except (snmp.SNMPError, TimeoutError, ValueError, TypeError, KeyError, OSError, OverflowError):
            return rows
