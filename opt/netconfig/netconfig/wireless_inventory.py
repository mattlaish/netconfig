"""NET-09: Wireless controller, AP, radio, and client roaming normalization.

Requires explicit source provenance on every observation so controller, AP,
radio, and roaming signals are always attributable.
"""
from __future__ import annotations

import re

VALID_SOURCES = frozenset({"CONTROLLER_API", "SNMP_MIB", "CLI_SHOW", "MANUAL"})
_MAC_RE = re.compile(r"^[0-9a-f]{2}(?::[0-9a-f]{2}){5}$")


def normalize_mac(value: str) -> str:
    """Normalize MAC address to lowercase colon-separated ``aa:bb:cc:dd:ee:ff``."""
    raw = re.sub(r"[^0-9a-fA-F]", "", str(value or ""))
    if len(raw) != 12:
        raise ValueError(f"Invalid MAC address: {value!r}")
    raw = raw.lower()
    return ":".join(raw[i:i + 2] for i in range(0, 12, 2))


def normalize_wireless_observation(
    *,
    source_kind: str,
    controller: str,
    source_ref: str,
    ap_name: str,
    band: str = "",
    channel: int | None = None,
    tx_power_dbm: int | None = None,
    client_mac: str = "",
    ssid: str = "",
    rssi_dbm: int | None = None,
    observed_ts: float = 0.0,
) -> dict:
    """Validate and normalize a wireless AP/radio/client observation with provenance."""
    src = str(source_kind or "").strip().upper()
    if src not in VALID_SOURCES:
        raise ValueError(f"Unsupported wireless source_kind: {source_kind!r}")
    ctrl = str(controller or "").strip()
    ref = str(source_ref or "").strip()
    ap = str(ap_name or "").strip()
    if not ctrl:
        raise ValueError("controller is required")
    if not ref:
        raise ValueError("source_ref is required")
    if not ap:
        raise ValueError("ap_name is required")
    mac = normalize_mac(client_mac) if client_mac else ""
    if mac and not _MAC_RE.match(mac):
        raise ValueError(f"Invalid normalized MAC: {mac!r}")
    return {
        "source_kind": src,
        "controller": ctrl,
        "source_ref": ref,
        "ap_name": ap,
        "band": str(band or "").strip(),
        "channel": int(channel) if channel is not None else None,
        "tx_power_dbm": int(tx_power_dbm) if tx_power_dbm is not None else None,
        "client_mac": mac,
        "ssid": str(ssid or "").strip(),
        "rssi_dbm": int(rssi_dbm) if rssi_dbm is not None else None,
        "observed_ts": float(observed_ts or 0.0),
    }


def detect_roaming_events(previous_clients: list[dict], current_clients: list[dict]) -> list[dict]:
    """Identify client roaming transitions preserving controller/source provenance."""
    prev_by_mac = {
        str(c["client_mac"]): c
        for c in (previous_clients or [])
        if c.get("client_mac") and c.get("ap_name") and c.get("source_kind") in VALID_SOURCES
    }
    events = []
    for cur in current_clients or []:
        mac = str(cur.get("client_mac") or "")
        ap_to = str(cur.get("ap_name") or "")
        src = str(cur.get("source_kind") or "")
        if not mac or not ap_to or src not in VALID_SOURCES:
            continue
        prev = prev_by_mac.get(mac)
        if not prev:
            continue
        ap_from = str(prev.get("ap_name") or "")
        if ap_from and ap_from != ap_to:
            events.append({
                "client_mac": mac,
                "from_ap": ap_from,
                "to_ap": ap_to,
                "from_controller": str(prev.get("controller") or ""),
                "to_controller": str(cur.get("controller") or ""),
                "from_source_ref": str(prev.get("source_ref") or ""),
                "to_source_ref": str(cur.get("source_ref") or ""),
                "ssid": str(cur.get("ssid") or prev.get("ssid") or ""),
                "rssi_dbm": cur.get("rssi_dbm"),
                "observed_ts": float(cur.get("observed_ts") or 0.0),
            })
    return sorted(events, key=lambda e: (e["observed_ts"], e["client_mac"]))


def poll_controller(
    controller: str,
    *,
    fetcher=None,
    source_kind: str = "CONTROLLER_API",
    now: float | None = None,
) -> dict:
    """Poll a wireless controller via an injectable ``fetcher(controller)`` adapter.

    Returns ``status='unsupported'`` when no live fetcher is configured; when a
    fetcher is provided, normalizes and deduplicates returned observations.
    """
    import time

    ctrl = str(controller or "").strip()
    if not ctrl:
        raise ValueError("controller is required")
    if fetcher is None:
        return {
            "status": "unsupported",
            "controller": ctrl,
            "observations": [],
            "duplicates": 0,
            "skipped": 0,
            "errors": [],
            "error": "no_controller_fetcher_configured",
        }
    ts = time.time() if now is None else float(now)
    try:
        raw_items = list(fetcher(ctrl) or [])
    except Exception as exc:
        return {
            "status": "error",
            "controller": ctrl,
            "observations": [],
            "duplicates": 0,
            "skipped": 0,
            "errors": [],
            "error": f"{type(exc).__name__}:{str(exc)[:200]}",
        }
    seen: set[tuple[str, str, str, str]] = set()
    observations: list[dict] = []
    duplicates = 0
    skipped = 0
    errors: list[str] = []
    for item in raw_items:
        if not isinstance(item, dict):
            skipped += 1
            errors.append("non_dict_record")
            continue
        try:
            obs = normalize_wireless_observation(
                source_kind=item.get("source_kind") or source_kind,
                controller=item.get("controller") or ctrl,
                source_ref=item.get("source_ref") or "",
                ap_name=item.get("ap_name") or "",
                band=item.get("band") or "",
                channel=item.get("channel"),
                tx_power_dbm=item.get("tx_power_dbm"),
                client_mac=item.get("client_mac") or "",
                ssid=item.get("ssid") or "",
                rssi_dbm=item.get("rssi_dbm"),
                observed_ts=item.get("observed_ts") if item.get("observed_ts") is not None else ts,
            )
        except ValueError as exc:
            skipped += 1
            if len(errors) < 20:
                errors.append(str(exc))
            continue
        key = (obs["controller"], obs["ap_name"], obs["client_mac"], obs["source_ref"])
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        observations.append(obs)
    return {
        "status": "ok",
        "controller": ctrl,
        "observations": observations,
        "duplicates": duplicates,
        "skipped": skipped,
        "errors": errors,
        "error": "",
    }
