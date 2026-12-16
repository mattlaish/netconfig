"""Local policy revision retention; no transport or PostgreSQL qualification."""
import json
from types import SimpleNamespace

import pytest
from netconfig import notification_policy as policy
from netconfig.db import Database


@pytest.fixture
def local(tmp_path, monkeypatch):
    raw = json.dumps(dict(repeat_seconds=60, max_repeats=0, escalation_seconds=0,
                          timezone='UTC', shifts=[], fallback=['a@example.test'], escalation_recipients=[]))
    monkeypatch.setenv(policy.ENV, raw)
    monkeypatch.setenv(policy.WEB_ENV, '1')
    db = Database(str(tmp_path/'core.db'))
    try:
        yield SimpleNamespace(db=db, settings={'smtp_to':'a@example.test'}), raw
    finally:
        db.close()


def save(m, raw):
    body, stamp, _ = policy.review(m, raw)
    return policy.save(m, body, stamp, 'fixture-admin')


def retained(m):
    return [r['revision'] for r in m.db.conn.execute('SELECT revision FROM notification_policy_revisions ORDER BY revision').fetchall()]


def seed_rows(m, raw, n):
    body=policy.canonical(json.loads(raw))
    for i in range(n):
        m.db.conn.execute('INSERT INTO notification_policy_revisions(seed_digest,body,body_digest,actor,created_ts) VALUES(?,?,?,?,?)',
                          (policy.digest(raw),body,policy.digest(body),'fixture',i+1))
    m.db.conn.commit()


def pin(m, revision, action='notification_route_authority', target='42', **extra):
    row=m.db.conn.execute('SELECT body_digest FROM notification_policy_revisions WHERE revision=?',(revision,)).fetchone()
    d=row['body_digest']
    m.db.audit('fixture',action,target,policy.canonical(dict(authority=f'revision:{revision}:{d}',policy_digest=d,attempt=1,**extra)))


def test_thousand_reviewed_saves_keep_recent_and_referenced(local):
    m, raw=local
    for i in range(1,1001):
        assert save(m,raw)==i
        if i in (1,12,129):
            pin(m,i)
    assert retained(m)==[1,12,129]+list(range(873,1001))
    rows=m.db.conn.execute("SELECT detail FROM audit WHERE action='notification_policy_prune'").fetchall()
    deleted=[r['revision'] for row in rows for r in json.loads(row['detail'])]
    assert len(deleted)==869 and len(set(deleted))==869
    assert not {1,12,129}.intersection(deleted)
    assert all(len(json.loads(row['detail']))<=32 for row in rows)
    assert m.db.conn.execute("SELECT COUNT(*) AS n FROM audit WHERE action='notification_policy_save'").fetchone()['n']==1000


def test_bounded_prune_batch(local):
    m, raw=local; seed_rows(m,raw,200); pin(m,1)
    assert save(m,raw)==201
    assert len(retained(m))==169 and 1 in retained(m)
    assert retained(m)[-128:]==list(range(74,202))
    assert len(json.loads(m.db.conn.execute("SELECT detail FROM audit WHERE action='notification_policy_prune'").fetchone()['detail']))==32


@pytest.mark.parametrize('kind',['opaque_https','missing_attempt','bad_digest','bad_json','missing_revision'])
def test_unresolved_history_refuses_cleanup_atomically(local,kind):
    m, raw=local; seed_rows(m,raw,128)
    c=m.db.conn
    if kind=='opaque_https':
        c.execute("INSERT INTO notification_https_independent VALUES(42,'S','opaque')")
    elif kind=='missing_attempt':
        c.execute("INSERT INTO notification_deliveries(kind,state,attempts,created_ts,next_attempt_ts) VALUES('ALERT_OPEN','SENT',2,1,1)")
        pin(m,1,target='1')
    elif kind=='bad_digest':
        m.db.audit('fixture','notification_route_authority','42',policy.canonical({'authority':'revision:1:'+'a'*64,'policy_digest':'a'*64,'attempt':1}))
    elif kind=='missing_revision':
        m.db.audit('fixture','notification_route_authority','42',policy.canonical({'authority':'revision:999:'+'a'*64,'policy_digest':'a'*64,'attempt':1}))
    else:
        m.db.audit('fixture','notification_route_authority','42','{bad')
    c.commit(); before=retained(m)
    with pytest.raises(ValueError,match='retention blocked|historical reference'):
        save(m,raw)
    assert retained(m)==before
    assert not c.execute("SELECT 1 FROM audit WHERE action IN ('notification_policy_save','notification_policy_prune')").fetchone()


def test_prune_audit_failure_rolls_back_save_and_deletions(local,monkeypatch):
    m,raw=local; seed_rows(m,raw,128); original=m.db.audit
    def fail(actor,action,*args):
        original(actor,action,*args)
        if action=='notification_policy_prune':
            raise RuntimeError('fixture audit failure')
    monkeypatch.setattr(m.db,'audit',fail)
    with pytest.raises(RuntimeError,match='fixture audit failure'):
        save(m,raw)
    assert retained(m)==list(range(1,129))
    assert not m.db.conn.execute('SELECT 1 FROM audit').fetchone()


def test_explicit_independent_reference_retained(local):
    m,raw=local; seed_rows(m,raw,128)
    c=m.db.conn
    c.execute("INSERT INTO notification_deliveries(kind,state,attempts,created_ts,next_attempt_ts) VALUES('ALERT_OPEN','SENT',1,1,1)")
    c.execute("INSERT INTO notification_https_independent VALUES(1,'S','opaque')")
    c.execute("INSERT INTO notification_https_deliveries VALUES(1,'S','slack','route','proof','alert','ACCEPTED',1,1,1)")
    c.commit(); pin(m,1,action='notification_https_policy_reference',target='1')
    assert save(m,raw)==129 and save(m,raw)==130
    assert retained(m)==[1]+list(range(3,131))


def test_legacy_intent_pins_exact_revision_and_refuses_missing(local):
    from netconfig import notification_reconciliation as reconciliation
    m,raw=local
    seed_rows(m,raw,128)
    old=m.db.conn.execute('SELECT * FROM notification_policy_revisions WHERE revision=1').fetchone()
    ident='revision:1:'+old['body_digest']
    reconciliation.legacy_intent(m,{'id':42,'kind':'ALERT_OPEN'},1,m.settings,old['body'],ident,None,None)
    assert save(m,raw)==129 and 1 in retained(m)
    assert save(m,raw)==130 and 1 in retained(m)
    assert 2 not in retained(m)
    with pytest.raises(ValueError,match='historical reference'):
        reconciliation.legacy_intent(m,{'id':43,'kind':'ALERT_OPEN'},1,m.settings,old['body'],
                                     'revision:2:'+old['body_digest'],None,None)
    assert not m.db.conn.execute("SELECT 1 FROM audit WHERE action='notification_legacy_route_intent' AND target='43'").fetchone()
