"""CFG-02 full-text search over the saved configuration archive.

Read-only and bounded. Results are always shown redacted, line-aligned with
the saved file. Roles without ``reveal_secrets`` match only against the
redacted text, so a search can never confirm a secret value that the user
could not read in the results. No regular expressions (no backtracking cost
from user input); plain substring, optionally case-sensitive.
"""
from __future__ import annotations

import datetime
import os
import re

from .scrub import scrub
from .users import can

MIN_QUERY = 2
MAX_QUERY = 200
MAX_RESULTS = 200
MAX_PER_FILE = 20
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_FILES = 2000
MAX_LINE = 300

_STAMP = re.compile(r'^(\d{8}T\d{6}Z)(?:-\d+)?\.cfg$')
_KEY_BEGIN = re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')
_KEY_END = re.compile(r'-----END [A-Z ]*PRIVATE KEY-----')


def _day(value, field):
    if not value:
        return None
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError(f'Use YYYY-MM-DD for the {field} date.')
    try:
        return datetime.datetime.strptime(value, '%Y-%m-%d').replace(tzinfo=datetime.UTC)
    except ValueError:
        raise ValueError(f'Invalid {field} date.') from None


def _stamp_time(stamp):
    m = _STAMP.match(stamp or '')
    if not m:
        return None
    return datetime.datetime.strptime(m.group(1), '%Y%m%dT%H%M%SZ').replace(tzinfo=datetime.UTC)


def redacted_lines(lines):
    """Line-aligned redacted view: per-line masking plus whole private-key blocks."""
    out, in_key = [], False
    for line in lines:
        if in_key:
            if _KEY_END.search(line):
                in_key = False
                out.append(line[_KEY_END.search(line).start():])
            else:
                out.append('<scrubbed:privkey>')
            continue
        begin = _KEY_BEGIN.search(line)
        if begin and not _KEY_END.search(line, begin.end()):
            in_key = True
            out.append(line[:begin.end()] + '<scrubbed:privkey>')
            continue
        out.append(scrub(line)[0])
    return out


def _versions(store, device, history, since, until):
    """Newest first: (stamp, time) pairs inside the date range."""
    from .store import _safe_name
    # Never create an archive directory just by searching (store._dir does).
    if not os.path.isfile(os.path.join(store.root, _safe_name(device), 'meta.json')):
        return []
    picked = []
    versions = store.versions(device)
    for v in reversed(versions if history else versions[-1:]):
        stamp = v.get('stamp') if isinstance(v, dict) else None
        when = _stamp_time(stamp)
        if when is None:
            continue
        if since and when < since:
            continue
        if until and when >= until + datetime.timedelta(days=1):
            continue
        picked.append((stamp, when))
    return picked


def search(manager, role, query, *, device='', since='', until='', history=False, case_sensitive=False):
    if not can(role, 'view'):
        raise PermissionError('Not permitted.')
    if not isinstance(query, str) or not MIN_QUERY <= len(query.strip()) <= MAX_QUERY:
        raise ValueError(f'Enter {MIN_QUERY}–{MAX_QUERY} characters to search for.')
    if any(ord(c) < 32 for c in query):
        raise ValueError('The search text cannot contain control characters.')
    start, end = _day(since, 'from'), _day(until, 'to')
    if start and end and end < start:
        raise ValueError('The “to” date is before the “from” date.')
    reveal = can(role, 'reveal_secrets')
    needle = query if case_sensitive else query.lower()
    names = sorted(d['name'] for d in manager.inv.all())
    if device:
        if device not in names:
            raise ValueError('Choose a device from the inventory.')
        names = [device]
    store = manager.store
    results, notes = [], []
    scanned = budget = 0
    truncated = False
    for name in names:
        for stamp, when in _versions(store, name, history, start, end):
            if scanned >= MAX_FILES or budget >= MAX_TOTAL_BYTES or len(results) >= MAX_RESULTS:
                truncated = True
                break
            try:
                path = os.path.join(store._dir(name), stamp)
                size = os.path.getsize(path)
                if size > MAX_FILE_BYTES:
                    notes.append(f'{name} {stamp}: larger than {MAX_FILE_BYTES // (1024 * 1024)} MiB, not searched.')
                    continue
                raw = store.read_version(name, stamp)
            except (OSError, FileNotFoundError):
                notes.append(f'{name} {stamp}: saved file unreadable, not searched.')
                continue
            scanned += 1
            budget += size
            lines = raw.splitlines()
            shown = redacted_lines(lines)
            haystack = lines if reveal else shown
            hits = 0
            for number, (line, display) in enumerate(zip(haystack, shown, strict=False), 1):
                if needle in (line if case_sensitive else line.lower()):
                    if hits >= MAX_PER_FILE or len(results) >= MAX_RESULTS:
                        truncated = True
                        break
                    hits += 1
                    results.append({'device': name, 'version': stamp, 'when': when.strftime('%Y-%m-%d %H:%M:%SZ'),
                                    'line_no': number, 'line': display[:MAX_LINE]})
        if truncated and (scanned >= MAX_FILES or budget >= MAX_TOTAL_BYTES or len(results) >= MAX_RESULTS):
            break
    return {'results': results, 'files_scanned': scanned, 'truncated': truncated,
            'notes': notes[:20], 'matched_redacted_only': not reveal}


# ---- shared masked views for the web console ----

def viewable_text(role, text):
    """Saved config as a role may see it: as saved for reveal_secrets, else masked."""
    if text is None or can(role, 'reveal_secrets'):
        return text
    masked = '\n'.join(redacted_lines(text.splitlines()))
    return masked + '\n' if text.endswith('\n') else masked


def viewable_diff(role, diff):
    """Unified diff as a role may see it; masks each side's content, keeps +/- markers.

    A changed secret still shows as a changed line, but never its value.
    """
    if not diff or can(role, 'reveal_secrets'):
        return diff
    lines = diff.splitlines()
    body = [i for i, line in enumerate(lines)
            if not line.startswith(('--- ', '+++ ', '@@')) and line[:1] in (' ', '+', '-')]
    masked = redacted_lines([lines[i][1:] for i in body])
    for i, text in zip(body, masked, strict=False):
        lines[i] = lines[i][:1] + text
    return '\n'.join(lines) + ('\n' if diff.endswith('\n') else '')
