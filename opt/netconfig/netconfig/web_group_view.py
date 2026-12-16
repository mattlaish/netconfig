"""Presentation only: existing group, policy and Site records.

No manager, database, collection, policy evaluation or write calls here.
"""
import html
from urllib.parse import urlencode


def _e(value):
    return html.escape(str(value), quote=True)


def _devices(names):
    if not names:
        return '<p class="muted">None</p>'
    return '<ul>' + ''.join(
        f'<li><a href="/device?{_e(urlencode({"name": name}))}">{_e(name)}</a></li>'
        for name in sorted(set(names))
    ) + '</ul>'


def ordinary_unassigned(groups, devices):
    assigned = {name for group in groups for name in group['members']}
    return ('<section><h3>No ordinary group membership</h3>'
            '<p>Classification only; not a polling or Site assignment.</p>'
            + _devices(set(devices) - assigned) + '</section>')


def policy_tree(groups, devices, group_rows, device_rows):
    """Render only a previously validated, configured policy hierarchy.

    Refuse inconsistent input instead of manufacturing a root or membership.
    """
    names = {g['name'] for g in groups}
    members = {g['name']: set(g['members']) for g in groups}
    devices = set(devices)
    parents = {r['name']: r['parent_name'] for r in group_rows}
    selected = {r['device']: r['group_name'] for r in device_rows}
    unavailable = '<p>Configured policy hierarchy unavailable: inconsistent records.</p>'
    if len(parents) != len(group_rows) or len(selected) != len(device_rows):
        return unavailable
    if not parents.keys() <= names or not selected.keys() <= devices:
        return unavailable
    children = {name: [] for name in names}
    attached = {name: [] for name in names}
    roots = []
    for name in sorted(names):
        parent = parents.get(name)
        if parent:
            if parent not in names:
                return unavailable
            children[parent].append(name)
        else:
            roots.append(name)
        seen = {name}
        while parent:
            if parent not in names or parent in seen or len(seen) >= 8:
                return unavailable
            seen.add(parent)
            parent = parents.get(parent)
    for name, group in selected.items():
        if group:
            if group not in names or name not in members[group]:
                return unavailable
            attached[group].append(name)

    def node(name):
        descendants = ''.join(node(child) for child in children[name])
        return (f'<li><details open><summary>Group: {_e(name)}</summary>'
                '<p>Devices selecting this policy parent:</p>' + _devices(attached[name])
                + ('<ul>' + descendants + '</ul>' if descendants else '') + '</details></li>')

    return ('<section><h3>Configured policy hierarchy</h3>'
            '<p>Selected parent only. Ordinary membership, effective policy, Site assignment and Sensor ownership are separate. '
            'Open a device to view its existing monitoring and Sensor pages.</p>'
            + ('<ul>' + ''.join(node(name) for name in roots) + '</ul>' if roots else '<p>No groups</p>')
            + '<h4>No selected policy parent</h4>'
            + _devices({name for name in devices if not selected.get(name)}) + '</section>')


def site_members(names):
    """Render only the membership already visible on the administrator Site page."""
    return _devices(names)


def site_unassigned(sites, devices):
    assigned = {name for site in sites for name in site['devices']}
    return ('<section><h3>No recorded Site assignment</h3>'
            '<p>Saved roster only; does not establish central check ownership or availability.</p>'
            + _devices(set(devices) - assigned) + '</section>')
