"""Explicit, bounded Sensor alert dependencies, separate from evidence graphs.

Rules refer to existing channel UUIDs. Only canonical bundle alert identities
are affected. No implicit dependency, new probe, pause of collection, or active
alert resolution. Decisions use current adapter evidence, not historic events.
"""
from __future__ import annotations

import json
import math
import time
import uuid

from .storage_transactions import write_transaction

MAX_RULES = 250
MAX_MASTERS = 8
MAX_EDGES = 1000
MAX_DEPTH = 8
MAX_RECOVERY = 3600
HEALTH_CHANNELS = {
    'network.ping': 'reachable', 'service.port_state': 'state',
    'application.http_status': 'availability', 'application.tls_valid': 'valid',
    'interface.status': 'oper',
}


def condition(mode, states):
    """AND = all masters failed; OR = at least one master failed.

    Unknown/paused inputs never count as failed. An indeterminate expression
    cannot suppress; a definite healthy expression can begin recovery dwell.
    """
    if not states or mode not in {'AND', 'OR'}:
        return 'UNKNOWN'
    if mode == 'AND':
        if all(s == 'DOWN' for s in states):
            return 'DOWN'
        if 'UP' in states:
            return 'UP'
    else:
        if 'DOWN' in states:
            return 'DOWN'
        if all(s == 'UP' for s in states):
            return 'UP'
    return 'UNKNOWN'


def validate_graph(graph):
    if len(graph) > MAX_RULES or sum(map(len, graph.values())) > MAX_EDGES:
        raise ValueError('Sensor dependency graph exceeds its budget.')
    memo, visiting = {}, set()

    def depth(node, level):
        if level > MAX_DEPTH:
            raise ValueError('Sensor dependency depth exceeds its budget.')
        if node in visiting:
            raise ValueError('Sensor dependency cycle is not allowed.')
        if node in memo:
            if level + memo[node] > MAX_DEPTH:
                raise ValueError('Sensor dependency depth exceeds its budget.')
            return memo[node]
        visiting.add(node)
        n = max((1 + depth(master, level + 1) for master in graph.get(node, [])), default=0)
        visiting.remove(node)
        memo[node] = n
        return n

    for child in graph:
        depth(child, 0)


class SensorDependencies:
    def __init__(self, manager):
        self.manager = manager
        self.conn = manager.db.conn

    @staticmethod
    def _decode(row):
        if not row:
            return None
        out = dict(row)
        out['masters'] = json.loads(out.pop('masters_json'))
        return out

    def list(self):
        return [self._decode(r) for r in self.conn.execute(
            'SELECT * FROM sensor_dependency_rules ORDER BY child_id LIMIT ?', (MAX_RULES + 1,)).fetchall()]

    def get(self, child_id):
        return self._decode(self.conn.execute(
            'SELECT * FROM sensor_dependency_rules WHERE child_id=?', (child_id,)).fetchone())

    def _scope(self, item):
        from .site_roster import owner
        if not self.manager.inv.get(item['device']):
            return None
        site = owner(self.conn, item['device'])
        return 'site:' + site if site else 'central'

    def _key(self, item):
        return self.manager.sensors.sensor_key(item['sensor_type'], item['device'], item['resource'])

    def save(self, child_id, masters, mode, recovery_seconds, revision, actor):
        if (not isinstance(child_id, str) or len(child_id) > 64 or not isinstance(masters, list)
                or not 1 <= len(masters) <= MAX_MASTERS
                or any(not isinstance(x, str) or len(x) > 64 for x in masters)
                or len(set(masters)) != len(masters) or child_id in masters
                or mode not in {'AND', 'OR'} or type(recovery_seconds) is not int
                or not 0 <= recovery_seconds <= MAX_RECOVERY):
            raise ValueError('Invalid Sensor dependency rule.')
        with write_transaction(self.conn):
            # Existing shared PG mutation fence serializes graph edits with
            # inventory/site ownership and guarded projections. SQLite owns a
            # BEGIN IMMEDIATE transaction. No independent graph authority.
            child = self.manager.channels.get(child_id)
            items = [self.manager.channels.get(x) for x in masters]
            if not child or len(self._key(child)) > 500 or '\x00' in self._key(child) or any(
                    not x or x['sensor_type'] not in HEALTH_CHANNELS for x in items):
                raise ValueError('Select existing Sensor UUIDs and supported availability masters.')
            scope = self._scope(child)
            if scope is None or any(self._scope(x) != scope for x in items):
                raise ValueError('Cross-site Sensor dependencies are not allowed.')
            old = self.get(child_id)
            if (old['revision'] if old else '') != revision:
                raise ValueError('Dependency changed; reload before saving.')
            graph = {r['child_id']: r['masters'] for r in self.list()}
            graph[child_id] = masters
            validate_graph(graph)
            new_revision = uuid.uuid4().hex
            self.conn.execute(
                'INSERT INTO sensor_dependency_rules(child_id,masters_json,scope_key,mode,recovery_seconds,revision) '
                'VALUES(?,?,?,?,?,?) ON CONFLICT(child_id) DO UPDATE SET masters_json=excluded.masters_json,'
                'scope_key=excluded.scope_key,mode=excluded.mode,recovery_seconds=excluded.recovery_seconds,'
                "revision=excluded.revision,phase='CLEAR',changed_at=0,ready_after=0",
                (child_id, json.dumps(sorted(masters)), scope, mode, recovery_seconds, new_revision))
            self.manager.db.audit(actor, 'sensor_dependency_save', child_id, f'{mode}; masters={json.dumps(sorted(masters))}; recovery={recovery_seconds}; scope={scope}; revision={new_revision}')
            return self.get(child_id)

    def delete(self, child_id, revision, actor):
        with write_transaction(self.conn):
            cur = self.conn.execute('DELETE FROM sensor_dependency_rules WHERE child_id=? AND revision=?',
                                    (child_id, revision))
            if cur.rowcount != 1:
                raise ValueError('Dependency changed; reload before removing.')
            self.manager.db.audit(actor, 'sensor_dependency_remove', child_id)

    def _current(self, item, now):
        return self.manager.channels.presentation(item, now)

    def _health(self, item, now):
        if self.manager.db.active_maintenance_window(item['device'], now):
            return 'PAUSED'
        p = self._current(item, now)
        if p.get('availability') == 'paused':
            return 'PAUSED'
        if (p.get('availability') not in {'up', 'down'} or item['result_revision'] != item['revision']
                or not 0 <= now - item['observed_at']):
            return 'UNKNOWN'
        kind = item['sensor_type']
        channel = HEALTH_CHANNELS.get(kind)
        state = item.get('evaluation', {}).get('states', {}).get(channel)
        if kind == 'interface.status':
            if 'oper' not in item['limits'] or item['values'].get('admin') == 'down':
                return 'PAUSED'
            if item['values'].get('admin') != 'up' or item['values'].get('oper') not in {'up', 'down'}:
                return 'UNKNOWN'
        if p['availability'] == 'down' and state in {'WARNING', 'CRITICAL'}:
            return 'DOWN'
        if p['availability'] == 'up' and state == 'OK':
            return 'UP'
        return 'UNKNOWN'

    def master_states(self, rule, now=None):
        now = time.time() if now is None else float(now)
        child = self.manager.channels.get(rule['child_id'])
        valid = bool(child and self._scope(child) == rule['scope_key'])
        states = {}
        for ident in rule['masters']:
            item = self.manager.channels.get(ident)
            if not item:
                states[ident] = 'MISSING'
                valid = False
            elif self._scope(item) != rule['scope_key']:
                states[ident] = 'OUT_OF_SCOPE'
                valid = False
            else:
                states[ident] = self._health(item, now)
        return states, condition(rule['mode'], list(states.values())) if valid else 'UNKNOWN'

    def _for_key(self, key, device):
        # Exact canonical alert identity, never alias a latency/expiry/error
        # metric to a parent bundle by guessing from a partial string.
        if not isinstance(key, str) or len(key) > 507 or '\x00' in key:
            return None
        if key.startswith('sensor:'):
            key = key[7:]
        kind = key.split('|', 1)[0]
        prefix = kind + '|' + device + '|'
        if not key.startswith(prefix):
            return None
        row = self.conn.execute(
            'SELECT r.child_id FROM sensor_dependency_rules r JOIN channel_sensors s ON s.id=r.child_id '
            'WHERE s.device=? AND s.sensor_type=? AND s.resource=?', (device, kind, key[len(prefix):])).fetchone()
        return row['child_id'] if row else None

    def decision(self, key, device, now=None):
        """Return a suppression reason or None; persist only phase transitions.

        Unknown/paused or changed scope never grants suppression. Recovery dwell
        starts at first definite recovery evaluation, then needs a fresh child
        acquisition at/after the deadline. No background extra polling.
        """
        now = time.time() if now is None else float(now)
        if not math.isfinite(now) or now < 0:
            raise ValueError('Invalid dependency evaluation time.')
        child_id = self._for_key(key, device)
        if not child_id:
            return None
        with write_transaction(self.conn):
            # Re-resolve after taking the write fence: rename/reassignment or
            # replacement between lookup and lock cannot grant old authority.
            if self._for_key(key, device) != child_id:
                return None
            rule = self.get(child_id)
            if not rule:
                return None
            child = self.manager.channels.get(child_id)
            _, result = self.master_states(rule, now)
            phase, changed, ready = rule['phase'], rule['changed_at'], rule['ready_after']
            if now < changed:
                # Do not move persisted dwell backwards when replaying old data.
                return None
            if result == 'DOWN':
                if phase != 'BLOCKED':
                    self._phase(rule, 'BLOCKED', now, 0)
                return 'sensor_dependency_' + rule['mode'].lower() + '_down:' + rule['revision']
            if result == 'UNKNOWN':
                if phase != 'CLEAR':
                    self._phase(rule, 'CLEAR', now, 0)
                return None
            if phase == 'BLOCKED':
                ready = now + rule['recovery_seconds']
                self._phase(rule, 'WAIT', now, ready)
                phase = 'WAIT'
            if phase == 'WAIT':
                p = self._current(child, now)
                if (now < ready or child['observed_at'] < ready or
                        p.get('availability') not in {'up', 'down'} or child['result_revision'] != child['revision']):
                    return 'sensor_dependency_recovery_wait:' + rule['revision']
                self._phase(rule, 'CLEAR', now, 0)
            return None

    def _phase(self, rule, phase, now, ready):
        before=self.get(rule['child_id'])
        if not before or before['revision']!=rule['revision']:
            raise ValueError('Dependency changed during evaluation.')
        self.conn.execute('UPDATE sensor_dependency_rules SET phase=?,changed_at=?,ready_after=? '
                          'WHERE child_id=? AND revision=?', (phase, now, ready, rule['child_id'], rule['revision']))
        if before['phase']!=phase:
            self.manager.db.audit('sensor-dependency','sensor_dependency_phase',rule['child_id'],
                json.dumps({'revision':rule['revision'],'from':before['phase'],'to':phase,'evaluated_at':now,
                            'ready_after':ready,'scope':rule['scope_key'],'masters':rule['masters']},sort_keys=True))
