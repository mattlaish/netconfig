"""Transient, unbound review of proposed channel-policy fields.

No device identities, targets, acquisition parameters, credential references,
activation, storage or executable policy serialization. Existing channel
validators are reused only as pure field validators.
"""
from __future__ import annotations

import math
import re

from . import template_catalog
from .sensor_channels import validate_limits
from .snmp_channels import definition, HOST_SOURCE
from .interface_channels import DEFINITIONS as INTERFACE
from .service_channels import DEFINITIONS as SERVICE
from .icmp import DEFINITIONS as PING

TIMES = ('trigger_seconds', 'recovery_seconds')
BLOCKED = {
    'hardware': 'A matching approved vendor profile and channel definition are required.',
    'vpn': 'A matching approved vendor VPN profile and channel definition are required.',
}


def _host(kind):
    # Same typed host resource channel definition as the existing adapter;
    # this is a schema example, NOT a detected or selected source.
    return definition({'sensor_type': 'snmp.host.' + kind, 'source': HOST_SOURCE,
                       'unit': '%', 'channel_spec': {'numeric': {'minimum': 0, 'maximum': 100}}})


def _specs(key):
    if key in ('cpu', 'memory', 'disk'):
        return _host(key), ('value',)
    if key == 'interfaces':
        return INTERFACE, ('in_utilization', 'out_utilization', 'in_errors_ps', 'out_errors_ps',
                           'in_discards_ps', 'out_discards_ps')
    if key == 'interface_alerts':
        return INTERFACE, ('oper',)
    if key == 'service':
        return SERVICE['port'], ('state', 'latency_ms')
    if key == 'http':
        return SERVICE['http'], ('availability', 'latency_ms')
    if key == 'tls':
        return SERVICE['tls'], ('valid', 'expiry_days')
    if key == 'ping':
        return PING, ('reachable', 'latency', 'loss')
    return [], ()


def channel_summary(pack):
    """Existing channel shape reference, including read-only measurements."""
    pack = template_catalog.saved_selection(pack)
    out = []
    for key in pack['selected']:
        defs, allowed = _specs(key)
        if key == 'interface_alerts':
            defs = [d for d in defs if d['id'] == 'oper']
        out.append({'capability': key, 'channels': [
            {'label': d['label'], 'unit': d['unit'], 'type': d['type'],
             'editable': d['id'] in allowed} for d in defs]})
    return out


def fields(pack):
    """Return approved field descriptions, never runtime configuration."""
    pack = template_catalog.saved_selection(pack)
    out = []
    for key in pack['selected']:
        defs, allowed = _specs(key)
        for channel in defs:
            cid = channel['id']
            if cid not in allowed:
                continue
            unit = channel['unit']
            rules = TIMES
            if channel['type'] == 'number':
                direction = 'below' if key == 'tls' and cid == 'expiry_days' else 'above'
                rules = ('warning_' + direction, 'critical_' + direction, 'hysteresis') + TIMES
            for rule in rules:
                out.append({'key': f'{key}.{cid}.{rule}', 'capability': key, 'channel': cid,
                            'label': channel['label'], 'unit': 's' if rule in TIMES else unit,
                            'rule': rule})
    return out


def _parse(raw, field):
    if type(raw) is not str or len(raw) > 24:
        raise ValueError('Invalid draft field value.')
    if raw == '':
        return None
    if not re.fullmatch(r'(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,6})?', raw):
        raise ValueError('Use nonnegative decimal values or leave fields empty.')
    n = float(raw)
    if not math.isfinite(n):
        raise ValueError('Invalid draft number.')
    if field['unit'] == '%' and n > 100:
        raise ValueError('Percentage draft fields must be 0–100.')
    if field['rule'] in TIMES and not n.is_integer():
        raise ValueError('Confirmation times must be whole seconds.')
    return int(n) if n.is_integer() else n


def review(pack, supplied):
    """Validate only explicitly supplied proposals, then report a human diff.

    The saved pack contains selection metadata only. Missing values remain unset;
    no default or effective policy is asserted. No machine-readable policy export.
    """
    pack = template_catalog.saved_selection(pack)
    schema = fields(pack)
    if type(supplied) is not dict or set(supplied) != {f['key'] for f in schema}:
        raise ValueError('Draft fields changed or are incomplete. Reopen the saved pack.')
    parsed = {f['key']: _parse(supplied[f['key']], f) for f in schema}
    rows = []
    for key in pack['selected']:
        defs, _ = _specs(key)
        rules_by_channel = {}
        for f in schema:
            if f['capability'] == key and parsed[f['key']] is not None:
                rules_by_channel.setdefault(f['channel'], {})[f['rule']] = parsed[f['key']]
        if defs:
            validate_limits(defs, rules_by_channel)
        # A recovery margin is meaningful only when a limit is explicitly proposed.
        for rules in rules_by_channel.values():
            if 'hysteresis' in rules and not any(k.startswith(('warning_', 'critical_')) for k in rules):
                raise ValueError('A recovery margin requires an explicit proposed numeric limit.')
        group = []
        for f in schema:
            if f['capability'] == key:
                value = parsed[f['key']]
                group.append(dict(f, saved='Not recorded', proposed=value,
                                  change='Proposal only' if value is not None else 'Unspecified'))
        rows.append({'capability': key, 'label': template_catalog.CAPABILITIES[key][0],
                     'binding': BLOCKED.get(key, template_catalog.CAPABILITIES[key][1]),
                     'fields': group, 'status': 'Unresolved profile' if key in BLOCKED else 'Unbound — not deployable'})
    return rows
