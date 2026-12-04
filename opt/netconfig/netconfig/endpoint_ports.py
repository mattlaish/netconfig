"""Read-only saved-config port classification and per-device endpoint filters."""
from __future__ import annotations

import re
import threading
from pathlib import Path

from .store import _safe_name

SUPPORTED = {"cisco_ios", "cisco_nxos", "arista_eos", "aruba_aoscx"}


def port_key(value):
    """Normalize names without confusing bridge-port numbers with ifIndex."""
    value = re.sub(r"\s+", "", str(value or "")).lower()
    for short, full in (("gi", "gigabitethernet"), ("te", "tengigabitethernet"),
                        ("fa", "fastethernet"), ("eth", "ethernet"),
                        ("et", "ethernet"), ("po", "port-channel")):
        if re.match(rf"^{short}\d", value):
            return full + value[len(short):]
    if value.startswith("port-channel"):
        return value
    if re.fullmatch(r"lag\d+", value):
        return value
    return value


def row_port_keys(row):
    keys = {port_key(row.get(k)) for k in ("ifdescr", "ifname") if row.get(k)}
    if row.get("ifindex"):
        keys.add("ifindex:" + str(row["ifindex"]).strip())
    return keys


def parse_trunks(platform, config):
    """Recognize explicit mode only; Access and missing LLDP never prove direct."""
    if platform not in SUPPORTED:
        return {}
    modes, members, current = {}, {}, ""
    for raw in str(config or "").splitlines():
        line = raw.strip()
        low = line.lower()
        if not line or low.startswith(("!", "#")):
            current = ""
            continue
        match = re.fullmatch(r"interface\s+(\S+(?:\s+\d+)?)", line, re.I)
        if match:
            name = match.group(1)
            current = "" if name.lower().startswith("range") else port_key(name)
            continue
        if low in {"exit", "end"} or (raw and not raw[0].isspace()):
            current = ""
            continue
        if not current:
            continue
        if low == "switchport mode trunk" or (
                platform == "aruba_aoscx" and low.startswith(("vlan trunk allowed ", "vlan trunk native "))):
            modes[current] = True
        elif low in {"switchport mode access", "no switchport", "no switchport mode trunk", "routing"} or (
                platform == "aruba_aoscx" and low.startswith("vlan access ")):
            modes[current] = False
        lag = (re.match(r"channel-group\s+(\d+)\b", low)
               if platform != "aruba_aoscx" else re.fullmatch(r"lag\s+(\d+)", low))
        if lag:
            members[current] = ("port-channel" if platform != "aruba_aoscx" else "lag") + lag.group(1)
    result = {name: "Trunk in saved configuration" for name, trunk in modes.items() if trunk}
    for name, aggregate in members.items():
        if aggregate in result:
            result[name] = f"Member of trunk {aggregate} in saved configuration"
    return result


def parse_port_list(text):
    values = [value.strip() for value in re.split(r"[,\n]+", str(text or "")) if value.strip()]
    if len(values) > 256:
        raise ValueError("Use at most 256 ports in each list.")
    if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9/:._ -]{0,95}", v) for v in values):
        raise ValueError("Use interface names, separated by commas or new lines.")
    return sorted({port_key(v) for v in values})


class EndpointPortFilters:
    def __init__(self, manager):
        self.manager = manager
        self.lock = threading.RLock()
        self._cache = {}

    def rules(self, devices=None):
        inventory = self.manager.inv.all()
        selected = set(devices) if devices is not None else None
        settings = self.manager.settings.get("endpoint_port_filters") or {}
        result = {}
        with self.lock:
            for dev in inventory:
                name = dev["name"]
                if selected is not None and name not in selected:
                    continue
                platform = dev.get("platform") or "generic"
                automatic = {}
                if platform in SUPPORTED:
                    path = Path(self.manager.store.root) / _safe_name(name) / "current.cfg"
                    try:
                        stat = path.stat()
                        identity = (platform, stat.st_mtime_ns, stat.st_size, stat.st_ino)
                        cached = self._cache.get(name)
                        if cached is None or cached[0] != identity:
                            # Match ConfigStore's text encoding; keep no config or secrets in cache.
                            with path.open() as handle:
                                parsed = parse_trunks(platform, handle.read())
                            cached = (identity, parsed)
                            self._cache[name] = cached
                        automatic = dict(cached[1])
                    except (OSError, UnicodeError):
                        self._cache.pop(name, None)
                manual = settings.get(name) or {}
                for port in manual.get("exclude") or []:
                    automatic[port_key(port)] = "Excluded by port filtering"
                for port in manual.get("include") or []:
                    # Keep the exception as an explicit allow marker: a user
                    # may identify the same interface by ifIndex rather than name.
                    automatic[port_key(port)] = ""
                result[name] = automatic
            # Deleted devices must not accumulate cached entries indefinitely.
            active = {dev["name"] for dev in inventory}
            self._cache = {name: row for name, row in self._cache.items() if name in active}
        return result

    def save(self, device, excluded, included):
        from .config import save_settings
        if not self.manager.inv.get(device):
            raise ValueError("Choose an existing device.")
        exclude, include = parse_port_list(excluded), parse_port_list(included)
        if set(exclude) & set(include):
            raise ValueError("A port cannot be both excluded and kept as an exception.")
        with self.lock:
            settings = dict(self.manager.settings)
            rules = dict(settings.get("endpoint_port_filters") or {})
            if exclude or include:
                rules[device] = {"exclude": exclude, "include": include}
            else:
                rules.pop(device, None)
            settings["endpoint_port_filters"] = rules
            save_settings(self.manager.paths, settings)
            self.manager.settings["endpoint_port_filters"] = rules


def trunk_observation(endpoint, device, entry):
    keys = row_port_keys(entry)
    return any(row.get("device") == device and row.get("trunk_filtered")
               and keys & row_port_keys(row)
               for row in (endpoint.get("evidence_chain") or {}).get("fdb_candidates", []))


def visible_endpoints(rows, device=None, show_trunk=False):
    if show_trunk:
        return rows
    result = []
    for row in rows:
        observations = (row.get("evidence_chain") or {}).get("fdb_candidates") or []
        if device:
            observations = [item for item in observations if item.get("device") == device]
        if observations and all(item.get("trunk_filtered") for item in observations):
            continue
        result.append(row)
    return result
