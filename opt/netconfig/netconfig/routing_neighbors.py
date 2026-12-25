"""NET-10 BGP/OSPF neighbour session alerts from saved SNMP evidence.

Transition based, inside the SNMP save transaction: a neighbour that was
Established (BGP) or Full (OSPF) and is now in any other state, or no longer
listed (OSPF drops a lost adjacency from its table), raises one alert; it
resolves when the neighbour is Established/Full again. A BGP peer an
administrator has stopped is not an outage. Neighbours that were never up
(including on the first poll) do not alert.
"""
from .db import operational_alert_correlation_key
from .snmp import ROUTING_UP

EVENT_TYPE = "ROUTING_NEIGHBOR"
_LABEL = {"bgp": "BGP", "ospf": "OSPF"}
_UP_NAME = {"bgp": "Established", "ospf": "Full"}


def is_up(row):
    return bool(row) and (row.get("protocol"), row.get("state")) in ROUTING_UP


def _key(row):
    return (str(row.get("protocol") or ""), str(row.get("neighbor") or ""))


def _describe(protocol, neighbor, row):
    extra = ""
    if row and row.get("remote_as"):
        extra = f" (AS {row['remote_as']})"
    elif row and row.get("router_id"):
        extra = f" (router ID {row['router_id']})"
    return f"{_LABEL.get(protocol, protocol.upper())} neighbor {neighbor}{extra}"


def _event(device, protocol, neighbor):
    entity = f"{protocol}:{neighbor}"
    return dict(source_type="snmp_poll", source="routing-neighbors", device=device, event_type=EVENT_TYPE,
                domain="NETWORK", entity_type="routing_neighbor", entity_id=entity, resource=entity)


def _alert_active(manager, event):
    key = operational_alert_correlation_key(event)
    return bool(manager.db.active_operational_alert_for_correlation(key))


def transitions(before, after):
    """[(protocol, neighbor, old_row, new_row, 'down'|'up')] between two saved views."""
    old = {_key(r): r for r in before or ()}
    new = {_key(r): r for r in after or ()}
    out = []
    for key in sorted(old.keys() | new.keys()):
        was, now = old.get(key), new.get(key)
        if is_up(was) and not is_up(now):
            if now and now.get("admin_state") == "stop":
                continue
            out.append((*key, was, now, "down"))
        elif is_up(now) and not is_up(was):
            out.append((*key, was, now, "up"))
    return out


def record_transitions(manager, device, before, after):
    recorded = []
    for protocol, neighbor, was, now, kind in transitions(before, after):
        base = _event(device, protocol, neighbor)
        name = _describe(protocol, neighbor, now or was)
        if kind == "down":
            message = (f"{name} left {_UP_NAME[protocol]}: now {now['state']}" if now
                       else f"{name} is no longer listed (session or adjacency lost)")
            recorded.append(manager.events.record(
                **base, severity="MAJOR", status="DOWN", message=message, dedup_seconds=0,
                metadata={"protocol": protocol, "previous_status": was.get("state"),
                          "new_status": now["state"] if now else "absent"}))
        elif was is not None or _alert_active(manager, base):
            # Recovery only matters for a neighbour we saw before or that has an alert.
            recorded.append(manager.events.record(
                **base, severity="INFO", status="RECOVERED", dedup_seconds=0,
                message=f"{name} is {_UP_NAME[protocol]} again",
                metadata={"protocol": protocol, "previous_status": was.get("state") if was else "absent",
                          "new_status": now["state"]}))
    return recorded
