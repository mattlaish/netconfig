"""Bounded ICMP echo checks via the platform ping utility; no shell or raw socket."""

from __future__ import annotations

import ipaddress
import math
import os
import re
import shutil
import subprocess
import urllib.parse

DEFINITIONS = [
    {"id": "sent", "label": "Packets sent", "type": "number", "unit": "packets"},
    {"id": "received", "label": "Replies", "type": "number", "unit": "packets"},
    {"id": "jitter_samples", "label": "RTT pairs used for jitter", "type": "number", "unit": "pairs"},
    {"id": "latency", "label": "Average delay", "type": "number", "unit": "ms"},
    {"id": "minimum", "label": "Minimum delay", "type": "number", "unit": "ms"},
    {"id": "maximum", "label": "Maximum delay", "type": "number", "unit": "ms"},
    {"id": "jitter", "label": "Jitter (mean consecutive RTT difference)", "type": "number", "unit": "ms"},
    {"id": "loss", "label": "Packet loss", "type": "number", "unit": "%"},
    {
        "id": "reachable",
        "label": "Reachable",
        "type": "boolean",
        "unit": "",
        "required": True,
        "lookup": {"true": "OK", "false": "CRITICAL"},
    },
    {"id": "downtime", "label": "Down at this check", "type": "number", "unit": "%"},
]
DEFAULT_LIMITS = {"loss": {"warning_above": 0, "critical_above": 99.9}}
MAX_OUTPUT = 16000


def target_host(value):
    value = str(value or "").strip()
    if "://" in value:
        parts = urllib.parse.urlsplit(value)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise ValueError("Use a host name or IP address.")
        value = parts.hostname
    value = value.strip("[]")
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        address = None
    if address is not None:
        if address.is_multicast or address.is_unspecified or str(address) == "255.255.255.255":
            raise ValueError("Use a unicast destination.")
        return str(address)
    if ":" in value:
        raise ValueError("Invalid IP address.")
    value = value.encode("idna").decode("ascii")
    if (
        not value
        or len(value) > 253
        or value.startswith("-")
        or not re.fullmatch(r"[A-Za-z0-9_.:%-]+", value)
    ):
        raise ValueError("Use a valid host name or IP address.")
    return value


def unknown(message):
    return {
        "kind": "ping",
        "target": "icmp",
        "status": "unknown",
        "value": None,
        "values": dict.fromkeys(d["id"] for d in DEFINITIONS),
        "detail": message,
    }


def parse_output(text, returncode, requested):
    text = str(text)
    if len(text.encode()) > MAX_OUTPUT or returncode not in {0, 1}:
        return unknown("Ping could not run. Check its installation, permissions and target name.")
    linux = re.search(r"(\d+) packets transmitted,\s*(\d+)(?: packets)? received", text)
    windows = re.search(r"Sent\s*=\s*(\d+),\s*Received\s*=\s*(\d+)", text)
    stats = linux or windows
    if not stats:
        return unknown("Ping output was not understood. Check the utility and its output language.")
    if any(len(part) > 2 for part in stats.groups()):
        return unknown("Ping packet counts are outside the supported probe budget.")
    sent, received = map(int, stats.groups())
    if type(requested) is not int or not 1 <= requested <= 10 or sent != requested or not 0 <= received <= sent:
        return unknown("Ping did not finish the requested probe count; no availability verdict.")
    values = dict.fromkeys(d["id"] for d in DEFINITIONS)
    values.update(
        sent=sent,
        received=received,
        jitter_samples=0,
        loss=100 * (sent - received) / sent,
        reachable=received > 0,
        downtime=0 if received else 100,
    )
    number = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
    rtt = re.search(r"(?:rtt|round-trip).*?=\s*(" + number + r")/(" + number + r")/(" + number + r")/", text)
    if rtt:
        values.update(zip(("minimum", "latency", "maximum"), map(float, rtt.groups()), strict=True))
    elif windows:
        rtt = re.search(r"Minimum\s*=\s*(\d+)ms,\s*Maximum\s*=\s*(\d+)ms,\s*Average\s*=\s*(\d+)ms", text)
        if rtt:
            minimum, maximum, average = map(float, rtt.groups())
            values.update(minimum=minimum, maximum=maximum, latency=average)
    # Only actual reply lines supply RTT pairs. A duplicate sequence, ambiguous
    # quantized reply or inconsistent visible count withholds jitter, not loss.
    replies, seen = [], set()
    ambiguous = False
    for line in text.splitlines():
        seq = re.search(r"\bicmp_seq=(\d+)\b", line)
        if not seq and not (windows and re.match(r"\s*Reply from ", line, re.I)):
            continue
        if seq:
            ident = seq.group(1)
            if ident in seen:
                ambiguous = True
            seen.add(ident)
        match = re.search(r"\btime\s*([=<])\s*(" + number + r")\s*ms\b", line, re.I)
        if not match or match.group(1) != "=":
            ambiguous = True
            continue
        replies.append(float(match.group(2)))
    if not ambiguous and 2 <= len(replies) <= received:
        values["jitter_samples"] = len(replies) - 1
        values["jitter"] = sum(abs(b - a) for a, b in zip(replies, replies[1:], strict=False)) / (len(replies) - 1)
    if any(
        v is not None and not isinstance(v, bool) and (not math.isfinite(v) or v < 0) for v in values.values()
    ):
        return unknown("Ping returned invalid measurements.")
    timing = [values[k] for k in ("minimum", "latency", "maximum")]
    if (received and (any(v is None for v in timing) or not timing[0] <= timing[1] <= timing[2])) or (
            not received and any(v is not None for v in timing)):
        return unknown("Ping reply count and timing summary are inconsistent.")
    return {
        "kind": "ping",
        "target": "icmp",
        "status": "up" if received else "down",
        "value": values["latency"],
        "values": values,
        "detail": f"{received}/{sent} replies; {(sent - received) * 100 / sent:g}% packet loss.",
    }



def validate_result(result, job):
    """Validate the shared complete Ping result; no acquisition or storage."""
    from .sensor_channels import evaluate

    if not isinstance(result, dict) or result.get("kind") != "ping" or result.get("target") != "icmp":
        raise ValueError("Invalid Ping result target.")
    if set(result) - {"kind", "target", "status", "value", "values", "detail"}:
        raise ValueError("Ping result contains unsupported fields.")
    status = str(result.get("status") or "")
    values = result.get("values")
    keys = {definition["id"] for definition in DEFINITIONS}
    if not isinstance(values, dict) or set(values) != keys:
        raise ValueError("Ping result must include the complete shared Channel value set.")
    if status == "unknown":
        if any(value is not None for value in values.values()) or result.get("value") is not None:
            raise ValueError("Unknown Ping results cannot contain measurements.")
        evaluate(DEFINITIONS, values, {}, quality="unknown")
        return
    if status not in {"up", "down"}:
        raise ValueError("Invalid Ping result status.")
    evaluate(DEFINITIONS, values, {})
    if any(value is not None and (type(value) not in (int, float) or value < 0)
           for key, value in values.items() if key != "reachable"):
        raise ValueError("Ping measurement must be nonnegative and numeric.")
    sent, received, jitter_samples = values["sent"], values["received"], values["jitter_samples"]
    if type(sent) is not int or sent != job["packets"]:
        raise ValueError("Ping result packet count does not match the assigned check.")
    if type(received) is not int or not 0 <= received <= sent:
        raise ValueError("Invalid Ping reply count.")
    if type(jitter_samples) is not int or not 0 <= jitter_samples <= max(0, received - 1):
        raise ValueError("Invalid Ping jitter sample count.")
    reachable = received > 0
    if values["reachable"] is not reachable or status != ("up" if reachable else "down"):
        raise ValueError("Ping status does not match the received packet count.")
    expected_loss = 100.0 * (sent - received) / sent
    if isinstance(values["loss"], bool) or not isinstance(values["loss"], (int, float)):
        raise ValueError("Ping packet loss must be numeric.")
    if not math.isclose(float(values["loss"]), expected_loss, rel_tol=1e-6, abs_tol=1e-6):
        raise ValueError("Ping packet loss does not match the packet counts.")
    if (isinstance(values["downtime"], bool) or not isinstance(values["downtime"], (int, float))
            or values["downtime"] != (0 if reachable else 100)):
        raise ValueError("Ping downtime does not match reachability.")
    if not reachable:
        if any(values[key] is not None for key in ("latency", "minimum", "maximum", "jitter")):
            raise ValueError("A total-loss Ping cannot contain RTT measurements.")
    else:
        rtts = [values[key] for key in ("minimum", "latency", "maximum")]
        if any(value is None for value in rtts) or not rtts[0] <= rtts[1] <= rtts[2]:
            raise ValueError("Ping RTT measurements are incomplete or inconsistent.")
        if jitter_samples == 0 and values["jitter"] is not None:
            raise ValueError("Ping jitter requires at least one consecutive RTT pair.")
        if jitter_samples > 0 and values["jitter"] is None:
            raise ValueError("Ping jitter sample count has no jitter measurement.")
    latency = values["latency"]
    value = result.get("value")
    from .sensor_channels import numeric
    if value is not None and not numeric(value):
        raise ValueError("Ping primary value must be numeric.")
    if (latency is None) != (value is None) or (
        latency is not None and not math.isclose(float(latency), float(value), rel_tol=1e-6, abs_tol=1e-6)
    ):
        raise ValueError("Ping primary value does not match average latency.")


def check(host, count=4, timeout_limit=None, timeout_ms=1000):
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 10:
        raise ValueError("Ping packet count must be from 1 to 10.")
    if type(timeout_ms) is not int or not 100 <= timeout_ms <= 5000:
        raise ValueError("Ping reply timeout must be 100–5000 milliseconds.")
    host = target_host(host)
    binary = shutil.which("ping.exe" if os.name == "nt" else "ping")
    if not binary:
        return unknown("Ping is not installed. Install iputils on this collector.")
    if os.name == "nt":
        argv = [binary, "-n", str(count), "-w", str(timeout_ms), host]
        timeout = count * (timeout_ms / 1000 + 1) + 5
    else:
        deadline = math.ceil(count * timeout_ms / 1000) + 3
        argv = [
            binary,
            "-n",
            "-c",
            str(count),
            "-W",
            str(timeout_ms / 1000),
            "-w",
            str(deadline),
            "-i",
            "0.2",
            "--",
            host,
        ]
        timeout = deadline + 2
    if timeout_limit is not None:
        timeout = min(timeout, max(1, float(timeout_limit)))
    env = {**os.environ, "LC_ALL": "C", "LANG": "C", "IPUTILS_PING_PTR_LOOKUP": "0"}
    try:
        result = subprocess.run(
            argv,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired:
        return unknown("Ping exceeded its execution limit, including name lookup.")
    except OSError:
        return unknown("Ping could not start. Check the utility and service permissions.")
    return parse_output(result.stdout.decode("utf-8", "replace"), result.returncode, count)
