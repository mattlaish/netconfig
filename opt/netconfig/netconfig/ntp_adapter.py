"""Opt-in central, single configured NTP/SNTP endpoint health observation.

One standard client request to the configured literal unicast address on UDP/123.
No discovery, fanout, clock adjustment, control queries, or Site execution.
Unsigned server responses are measurements, not an authenticated time authority.
"""
import ipaddress
import math
import re
import socket
import struct
import time

TARGET = "ntp/offset"
EPOCH = 2208988800
ERA = 2**32
PREFIX = "ntp-offset-ms="
MAX_OFFSET_MS = 86400000


from .monitor_diagnostics import exception_code

def address(value):
    if not isinstance(value, str) or value.strip() != value:
        raise ValueError("NTP requires a literal device address.")
    ip = ipaddress.ip_address(value)
    if (ip.is_unspecified or ip.is_multicast or ip.is_link_local
            or getattr(ip, "scope_id", None) is not None
            or str(ip) == "255.255.255.255"
            or getattr(ip, "ipv4_mapped", None) is not None):
        raise ValueError("NTP requires a usable unicast device address.")
    return ip


def configured(dev, *, strict=False):
    values = [t[len(PREFIX):] for t in re.split(r"[,\s]+", str(dev.get("monitor_ports") or ""))
              if t.lower().startswith(PREFIX)]
    if not values:
        return {}
    try:
        if len(values) != 1 or not re.fullmatch(r"[0-9]{1,5}", values[0]):
            raise ValueError
        limit = int(values[0])
        if not 1 <= limit <= 60000:
            raise ValueError
        address(dev.get("host"))
    except (ValueError, TypeError):
        if strict:
            raise ValueError("NTP requires a literal unicast device address and one ntp-offset-ms=1..60000 setting.") from None
        return {}
    return {("ntp", TARGET): limit}


def unknown(code=""):
    return {"kind":"ntp","target":TARGET,"status":"unknown","value":None,"detail":code}


def _wire_time(unix):
    stamp = unix + EPOCH
    sec = math.floor(stamp)
    return struct.pack("!II", sec % ERA, int((stamp-sec)*ERA))


def _unix_time(wire, near):
    sec, frac = struct.unpack("!II", wire)
    if not (sec or frac):
        raise ValueError("Zero timestamp")
    approximate = near + EPOCH
    era = round((approximate-sec)/ERA)
    return sec + era*ERA + frac/ERA - EPOCH


def validate(result, limit):
    """Strict canonical result, including bounded auxiliary measurements.

    Retain delay/stratum/leap in the existing raw detail field, which is
    included in the existing sample digest. No schema change.
    """
    status, value, detail = result.get("status"), result.get("value"), result.get("detail") or ""
    if status in {"unknown","unsynchronized"}:
        if value is not None:
            raise ValueError("Invalid NTP non-measurement.")
        if status == "unsynchronized" and detail != "Server reports unsynchronized.":
            raise ValueError("Invalid NTP synchronization evidence.")
        return {"offset_ms":None,"delay_ms":None,"stratum":None,"leap_indicator":None,
                "synchronized":False if status=="unsynchronized" else None}
    if status not in {"within_limit","offset_exceeded"} or type(value) not in (int,float):
        raise ValueError("Invalid NTP measurement status.")
    if not math.isfinite(value) or abs(value)>MAX_OFFSET_MS:
        raise ValueError("NTP offset outside observation bound.")
    if not isinstance(detail,str):
        raise ValueError("Invalid NTP observation detail.")
    match = re.fullmatch(r"delay_ms=([0-9]{1,5}\.[0-9]{3}); stratum=([1-9]|1[0-5]); leap=([012])", detail)
    if not match:
        raise ValueError("Invalid NTP delay/synchronization evidence.")
    delay, stratum = float(match[1]), int(match[2])
    if not 0 <= delay <= 4000 or (abs(value)<=limit) != (status=="within_limit"):
        raise ValueError("NTP measurement contradicts configured policy.")
    return {"offset_ms":value,"delay_ms":delay,"stratum":stratum,
            "leap_indicator":int(match[3]),"synchronized":True}


def collect(job):
    ip = address(job["host"])
    limit = job.get("expected")
    if job.get("target") != TARGET or type(limit) is not int or not 1<=limit<=60000:
        raise ValueError("Invalid NTP job.")
    try:
        with socket.socket(socket.AF_INET if ip.version==4 else socket.AF_INET6, socket.SOCK_DGRAM) as sock:
            sock.settimeout(3.0)
            sock.connect((str(ip),123))
            t1=time.time()
            start=time.monotonic()
            tx=_wire_time(t1)
            sock.sendall(bytes([0x23])+bytes(39)+tx)
            data=sock.recv(49)
            elapsed=time.monotonic()-start
            t4=time.time()
        # Require a standard, exact-sized server reply to this request.
        if (len(data)!=48 or data[0]&7 != 4 or (data[0]>>3)&7 not in (3,4)
                or data[24:32]!=tx or not 0<=elapsed<=3.1
                or abs((t4-t1)-elapsed)>.05):
            return unknown("RESPONSE_INVALID")
        leap=data[0]>>6
        stratum=data[1]
        # Rate-limit/denial or other stratum-zero responses are not sync evidence.
        if stratum==0:
            return unknown("RESPONSE_INVALID")
        if leap==3 or stratum==16:
            return {"kind":"ntp","target":TARGET,"status":"unsynchronized","value":None,
                    "detail":"Server reports unsynchronized."}
        if not 1<=stratum<=15:
            return unknown("RESPONSE_INVALID")
        t2=_unix_time(data[32:40], t1)
        t3=_unix_time(data[40:48], t1)
        delay=(t4-t1)-(t3-t2)
        offset=((t2-t1)+(t3-t4))/2
        if t3<t2 or not 0<=delay<=4 or abs(offset*1000)>MAX_OFFSET_MS:
            return unknown("RESPONSE_INVALID")
        value=round(offset*1000,3)
        return {"kind":"ntp","target":TARGET,
                "status":"within_limit" if abs(value)<=limit else "offset_exceeded",
                "value":value,"detail":f"delay_ms={delay*1000:.3f}; stratum={stratum}; leap={leap}"}
    except (OSError, ValueError, OverflowError, struct.error) as exc:
        return unknown(exception_code(exc))


def manual(dev, *, manager=None):
    from .monitor_schedule import CheckProcess, jobs_for
    rows=[]
    for job in jobs_for(dev):
        if job["kind"]!="ntp":
            continue
        process=None
        complete=False
        try:
            launch = dict(job, hard_deadline=5)
            if manager is not None:
                from .monitor_schedule import worker_job
                launch = worker_job(manager, launch, "*")
            process = CheckProcess(launch)
            deadline=time.monotonic()+6
            while not process.done() and time.monotonic()<deadline:
                time.sleep(.02)
            if not process.done() or process.expired:
                raise TimeoutError("NTP worker deadline")
            result=process.result()
            if len(result)!=1 or result[0].get("kind")!="ntp" or result[0].get("target")!=TARGET:
                raise ValueError("NTP worker identity mismatch")
            validate(result[0],job["expected"])
            rows.extend(result)
            complete=True
        except (OSError,ValueError,TimeoutError) as exc:
            rows.append(unknown(exception_code(exc)))
        finally:
            if process is not None and not complete:
                process.stop()
    return rows
