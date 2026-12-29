"""Static setup-review choices, not device capabilities or executable profiles.

Only fixed IDs are persisted. No targets, credentials, adapter parameters,
thresholds, OIDs, commands, collection or effective policy are represented.
"""
from __future__ import annotations

# Source-level support references, not assertions about a device or installed OS.
# A family is an operator-chosen starter category, not detected hardware.
CAPABILITIES = {
    'cpu': ('CPU', 'Existing resource channels; actual compatible saved source required.'),
    'memory': ('Memory', 'Existing resource channels; actual compatible saved source required.'),
    'interfaces': ('Interfaces', 'Existing interface channels; eligible interface evidence required.'),
    'interface_alerts': ('Interface alert selection', 'Requires separately reviewed existing interface limits; no alert rule is created.'),
    'hardware': ('Hardware health', 'Conditional on an existing matching vendor profile and supported measurements.'),
    'vpn': ('VPN status', 'Conditional on existing matching vendor VPN evidence; generic VPN coverage is not established.'),
    'disk': ('Disk / filesystem', 'Existing HOST-RESOURCES-MIB resource channels; actual matching source required.'),
    'service': ('Service state', 'Existing service-channel configuration must be reviewed separately; no target is supplied.'),
    'http': ('HTTP / HTTPS endpoint', 'Existing application URL configuration must be reviewed separately; no URL is supplied.'),
    'tls': ('TLS certificate', 'Existing TLS channel requires separately reviewed compatible HTTPS configuration.'),
    'ping': ('Ping channels', 'Requires the existing optional ICMP feature and separately reviewed configuration.'),
}
# Order is canonical and intentionally excludes non-applicable families.
FAMILIES = {
    'router': ('cpu', 'memory', 'interfaces', 'interface_alerts', 'hardware', 'ping'),
    'switch': ('cpu', 'memory', 'interfaces', 'interface_alerts', 'hardware', 'ping'),
    'firewall': ('cpu', 'memory', 'interfaces', 'interface_alerts', 'hardware', 'vpn', 'ping'),
    'linux': ('cpu', 'memory', 'disk', 'service', 'ping'),
    'windows': ('cpu', 'memory', 'disk', 'service', 'ping'),
    'application': ('http', 'tls'),
}


def selection(preset, selected):
    """Strict family/shape validation; do not imply operational compatibility."""
    if type(preset) is not str or preset not in FAMILIES:
        raise ValueError('Choose a known review pack family.')
    allowed = FAMILIES[preset]
    if (type(selected) is not list or not selected or len(selected) > len(allowed)
            or any(type(key) is not str or key not in allowed for key in selected)
            or len(set(selected)) != len(selected)):
        raise ValueError('Choose distinct compatible review items for this family.')
    # A selected interface alert requires the matching interface review item.
    if 'interface_alerts' in selected and 'interfaces' not in selected:
        raise ValueError('Interface alert review requires Interfaces in the same pack.')
    if 'tls' in selected and 'http' not in selected:
        raise ValueError('TLS review requires HTTP / HTTPS endpoint in the same pack.')
    return {'version': 1, 'preset': preset, 'selected': [key for key in allowed if key in selected]}


def saved_selection(metadata):
    """Reject unknown schema, foreign IDs and noncanonical persisted metadata."""
    if (type(metadata) is not dict or set(metadata) != {'version', 'preset', 'selected'}
            or type(metadata['version']) is not int or metadata['version'] != 1):
        raise ValueError('Unrecognized saved review pack.')
    canonical = selection(metadata['preset'], metadata['selected'])
    if canonical != metadata:
        raise ValueError('Noncanonical saved review pack.')
    return canonical


DEVICE_TYPES = {
    'router': 'network',
    'switch': 'network',
    'firewall': 'network',
    'linux': 'system',
    'windows': 'system',
    'application': 'application',
}

# Explicit field-isolation rules (DSC-08: classification fields must not cross-contaminate).
_DISALLOWED_FIELDS = {
    'application': frozenset({'snmp_version', 'snmp_community', 'vpn', 'interface_alerts', 'hardware'}),
    'linux': frozenset({'vpn', 'interface_alerts'}),
    'windows': frozenset({'vpn', 'interface_alerts'}),
    'router': frozenset({'http', 'tls'}),
    'switch': frozenset({'vpn', 'http', 'tls'}),
    'firewall': frozenset({'http', 'tls'}),
}


def device_type_for(preset):
    """Return the canonical inventory device_type for a review-pack family."""
    if type(preset) is not str or preset not in DEVICE_TYPES:
        raise ValueError('Choose a known review pack family.')
    return DEVICE_TYPES[preset]


def check_field_isolation(preset, field_names):
    """Reject cross-family fields (e.g. SNMP/VPN fields on an application template)."""
    if type(preset) is not str or preset not in _DISALLOWED_FIELDS:
        raise ValueError('Choose a known review pack family.')
    forbidden = sorted(set(field_names or ()) & _DISALLOWED_FIELDS[preset])
    if forbidden:
        raise ValueError(
            f"Fields not allowed for {preset} templates: {', '.join(forbidden)}."
        )
    return True


def describe_pack(preset, selected):
    """Return canonical pack metadata with human-readable labels for UI/preview."""
    canonical = selection(preset, selected)
    return {
        **canonical,
        'device_type': device_type_for(preset),
        'items': [
            {'id': key, 'label': CAPABILITIES[key][0], 'note': CAPABILITIES[key][1]}
            for key in canonical['selected']
        ],
    }
