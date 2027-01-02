"""Zero-dependency TCP/UDP port status checks for 'system' devices.

Given a host and a port spec like "tcp/22, 80, udp/53, tcp/443", check each port
and report open / closed / filtered. Checks run in parallel with a short timeout.

TCP is reliable (connect succeeds = open, refused = closed, timeout = filtered).
UDP: well-known services (DNS, NTP, SNMPv3, TFTP, NetBIOS, SSDP, SIP) get a real
protocol request and are open only on a valid matching reply; other ports are
open on any reply from the device. ICMP port-unreachable means closed, and
silence is open|filtered (the usual UDP ambiguity).
"""
import re
import socket
import time
from concurrent.futures import ThreadPoolExecutor

# a few well-known ports for friendlier display
_WELL_KNOWN = {
    22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 80: "http", 88: "kerberos",
    110: "pop3", 123: "ntp", 143: "imap", 161: "snmp", 389: "ldap", 443: "https",
    445: "smb", 465: "smtps", 514: "syslog", 587: "submission", 636: "ldaps",
    993: "imaps", 995: "pop3s", 1433: "mssql", 1521: "oracle", 2049: "nfs",
    3306: "mysql", 3389: "rdp", 5432: "postgres", 5900: "vnc", 6379: "redis",
    8080: "http-alt", 8443: "https-alt", 9200: "elastic", 27017: "mongodb",
}


def service_name(port):
    return _WELL_KNOWN.get(port, "")


def parse_ports(spec, limit=64):
    """'tcp/22, 80, udp/53' -> [('tcp',22),('tcp',80),('udp',53)] (default tcp)."""
    out, seen = [], set()
    for tok in re.split(r"[,\s]+", (spec or "").strip()):
        if not tok:
            continue
        tok = tok.lower()
        if tok.startswith(("dns-a=", "dns-aaaa=", "ntp-offset-ms=", "sql-health=", "vcenter-read=", "hyperv-read=", "azure-health=", "cloud-read=", "mail-check=", "ldap-check=", "script-check=", "k8s-check=", "radius-check=", "http-check=", "process=", "winservice=", "winperf=")):
            continue
        proto = "tcp"
        p = tok
        if "/" in tok:
            proto, _, p = tok.partition("/")
        elif ":" in tok:
            proto, _, p = tok.partition(":")
        proto = "udp" if proto.startswith("u") else "tcp"
        try:
            pn = int(p)
        except ValueError:
            continue
        if 0 < pn < 65536 and (proto, pn) not in seen:
            seen.add((proto, pn))
            out.append((proto, pn))
        if len(out) >= limit:
            break
    return out


def check_tcp(host, port, timeout=1.5):
    t0 = time.time()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return {"state": "open", "ms": round((time.time() - t0) * 1000)}
    except TimeoutError:
        return {"state": "filtered", "ms": None}
    except ConnectionRefusedError:
        return {"state": "closed", "ms": round((time.time() - t0) * 1000)}
    except OSError as e:
        return {"state": "error", "ms": None, "detail": str(e)}
    finally:
        try:
            s.close()
        except OSError:
            pass


def check_udp(host, port, timeout=1.5):
    """UDP check. Well-known services get a real protocol request (``udp_probes``)
    and count as open only on a valid matching reply. The socket is connected
    so an ICMP port-unreachable is seen as closed. Silence is open|filtered.
    """
    from .udp_probes import PROBES
    probe = PROBES.get(port)
    try:
        family, _, _, _, addr = socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM)[0]
    except (OSError, UnicodeError) as e:
        return {"state": "error", "ms": None, "detail": str(e)}
    s = socket.socket(family, socket.SOCK_DGRAM)
    try:
        packet, state = probe.build(addr[0]) if probe else (b"\x00", None)
        any_port = bool(probe and probe.reply_from_any_port)
        if any_port:
            def send():
                return s.sendto(packet, addr)
        else:
            s.connect(addr)
            def send():
                return s.send(packet)
        start = time.monotonic()
        deadline, resend = start + timeout, start + timeout / 2
        send()
        invalid = False
        while True:
            now = time.monotonic()
            if resend is not None and now >= resend:
                send()
                resend = None
            wait = min(deadline, resend or deadline) - now
            if now >= deadline:
                break
            s.settimeout(max(wait, 0.001))
            try:
                if any_port:
                    data, source = s.recvfrom(4096)
                    if source[0] != addr[0]:
                        continue            # only the device itself may answer
                else:
                    data = s.recv(4096)
            except TimeoutError:
                continue
            ms = round((time.monotonic() - start) * 1000)
            if probe is None:
                return {"state": "open", "ms": ms, "detail": "UDP reply (protocol not verified)."}
            what = probe.verify(data, state)
            if what:
                return {"state": "open", "ms": ms, "detail": f"{probe.name} reply verified ({what})."}
            invalid = True                  # keep waiting for a valid reply
        if invalid:
            return {"state": "open", "ms": None,
                    "detail": f"Something answered, but not with a valid {probe.name} response."}
        if probe:
            return {"state": "open|filtered", "ms": None,
                    "detail": f"No {probe.name} reply; the service may be down, filtered or not answering this request."}
        return {"state": "open|filtered", "ms": None}
    except ConnectionRefusedError:
        return {"state": "closed", "ms": None, "detail": "ICMP port unreachable."}
    except OSError as e:
        return {"state": "error", "ms": None, "detail": str(e)}
    finally:
        try:
            s.close()
        except OSError:
            pass


def check_ports(host, spec, timeout=1.5, workers=16):
    ports = parse_ports(spec)
    if not ports:
        return []
    results = []
    with ThreadPoolExecutor(max_workers=min(workers, len(ports))) as ex:
        futs = {}
        for proto, pn in ports:
            fn = check_tcp if proto == "tcp" else check_udp
            futs[ex.submit(fn, host, pn, timeout)] = (proto, pn)
        for fut, (proto, pn) in futs.items():
            try:
                r = fut.result()
            except Exception as e:  # pragma: no cover
                r = {"state": "error", "detail": str(e)}
            results.append({"proto": proto, "port": pn,
                            "service": service_name(pn), **r})
    results.sort(key=lambda x: (x["proto"], x["port"]))
    return results
