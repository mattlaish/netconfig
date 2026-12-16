"""Opt-in, exact-name A/AAAA health check via the controller's system resolver.

No DNS packet construction, custom resolver, discovery, address range,
arbitrary query type, or Site execution. OS NSS/cache/hosts may answer.
The existing isolated worker owns the execution deadline.
"""
import ipaddress
import re
import socket
import time

PREFIXES = {"dns-a=": 4, "dns-aaaa=": 6}


from .monitor_diagnostics import exception_code

def configured(dev, *, strict=False):
    """Explicit markers in the existing System monitor_ports field.

    Invalid or duplicate DNS markers fail closed, never reinterpret a generic
    port check. The Web edit path can request strict validation.
    """
    found = {}
    try:
        for token in re.split(r"[,\s]+", str(dev.get("monitor_ports") or "")):
            lower = token.lower()
            prefix = next((p for p in PREFIXES if lower.startswith(p)), None)
            if prefix is None:
                continue
            version = PREFIXES[prefix]
            address = ipaddress.ip_address(token[len(prefix):])
            if address.version != version or getattr(address, "scope_id", None) is not None or version in found:
                raise ValueError("Use one literal expected address of the selected DNS family.")
            found[version] = str(address)
        if found:
            hostname(dev.get("host"))
    except (ValueError, TypeError, UnicodeError):
        if strict:
            raise ValueError("DNS check requires an exact qualified device name and one expected address per family.") from None
        return {}
    return {("dns", "dns/a" if family == 4 else "dns/aaaa"): address
            for family, address in found.items()}


def hostname(value):
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("Invalid DNS name")
    name = value.removesuffix(".").encode("idna").decode("ascii").lower()
    if len(name) > 253 or "." not in name:
        raise ValueError("Qualified DNS name required")
    try:
        ipaddress.ip_address(name)
    except ValueError:
        pass
    else:
        raise ValueError("DNS name cannot be an IP literal")
    if not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
               for label in name.split(".")):
        raise ValueError("Invalid DNS name")
    return name + "."


def unknown(target, detail="DNS observation unavailable."):
    return {"kind": "dns", "target": target, "status": "unknown", "value": None, "detail": detail}


def collect(job):
    """Resolve only the configured absolute name and selected address family."""
    target = job["target"]
    if target not in ("dns/a", "dns/aaaa"):
        raise ValueError("Unsupported DNS check")
    name = hostname(job["host"])
    expected = ipaddress.ip_address(job["expected"])
    version = 4 if target == "dns/a" else 6
    if expected.version != version or getattr(expected, "scope_id", None) is not None:
        raise ValueError("Invalid DNS expectation")
    family = socket.AF_INET if version == 4 else socket.AF_INET6
    start = time.monotonic()
    try:
        rows = socket.getaddrinfo(name, None, family, socket.SOCK_STREAM)
    except socket.gaierror as exc:
        if exc.errno in {socket.EAI_NONAME, getattr(socket, "EAI_NODATA", socket.EAI_NONAME)}:
            return {"kind":"dns", "target":target, "status":"not_found", "value":None,
                    "detail":"System resolver reported no name/address."}
        return unknown(target,"NETWORK_ERROR")
    except OSError as exc:
        return unknown(target,exception_code(exc))
    latency = (time.monotonic() - start) * 1000
    # Do not persist returned addresses or allow a partial answer set to
    # support a mismatch. A large or malformed resolver result is Unknown.
    if not rows or len(rows) > 256:
        return unknown(target,"RESPONSE_INVALID")
    try:
        if any(row[0] != family for row in rows):
            return unknown(target,"RESPONSE_INVALID")
        addresses = {ipaddress.ip_address(row[4][0]) for row in rows}
        if len(addresses) == 0 or any(a.version != version for a in addresses):
            return unknown(target,"RESPONSE_INVALID")
    except (ValueError, TypeError, IndexError):
        return unknown(target,"RESPONSE_INVALID")
    match = expected in addresses
    return {"kind":"dns", "target":target, "status":"match" if match else "mismatch",
            "value":round(latency, 3),
            "detail":"Expected address present." if match else "Expected address absent."}


def manual(dev, *, manager=None):
    """Same isolated worker and hard deadline as background collection."""
    from .monitor_schedule import CheckProcess, jobs_for
    out = []
    for job in jobs_for(dev):
        if job["kind"] != "dns":
            continue
        process = None
        complete = False
        try:
            launch = dict(job, hard_deadline=5)
            if manager is not None:
                from .monitor_schedule import worker_job
                launch = worker_job(manager, launch, "*")
            process = CheckProcess(launch)
            deadline = time.monotonic() + 6
            while not process.done() and time.monotonic() < deadline:
                time.sleep(.02)
            if not process.done() or process.expired:
                raise TimeoutError("DNS worker deadline")
            rows = process.result()
            if len(rows) != 1 or rows[0].get("kind") != "dns" or rows[0].get("target") != job["target"]:
                raise ValueError("DNS worker identity mismatch")
            out.extend(rows)
            complete = True
        except (OSError, ValueError, TimeoutError) as exc:
            out.append(unknown(job["target"],exception_code(exc)))
        finally:
            if process is not None and not complete:
                process.stop()
    return out
