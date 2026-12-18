"""Offline, administrator-supplied RFC documentation data only."""
import pytest
from netconfig.ipam_local import LocalIPAM
from netconfig.ipam_offline_review import parse_review, MAX_BYTES
from netconfig.users import Users
from test_inv04_local_ipam import local, sub, record, row
from test_web_ux import console as _ux_console


@pytest.fixture
def console(_ux_console):
    """Local IPAM is an optional feature (default off); these tests exercise it on."""
    _ux_console.m.settings["optional_ipam"] = True
    return _ux_console

STAMP='2026-01-01T00:00:00Z'
SOURCE='Manual export'
HEADER='kind,address,hostname\n'


def review(svc,sid,rev,body,actor='admin',source=SOURCE,captured=STAMP):
    return svc.offline_review(actor,sid,rev,HEADER+body,captured,source)


def test_compare_supplied_only_no_write(local):
    db,svc=local;sid,rev=sub(svc)
    record(svc,sid,rev,'192.0.2.1');record(svc,sid,rev,'192.0.2.2',kind='reported_use')
    before=db.conn.total_changes;audit=db.recent_audit()
    result=review(svc,sid,rev,'DHCP,192.0.2.1,Host.Example.\nA,192.0.2.1,host.example\nA,192.0.2.3,other.example')
    rows=result['rows'];assert len(rows)==2
    assert rows[0]['local_state']=='Reserved' and rows[0]['relationship']=='Supplied names agree — not live verification'
    assert rows[1]['local_state']=='Unknown (no local record)' and 'Unknown' in rows[1]['relationship']
    assert all(r['actual_use']=='Unknown' for r in rows)
    assert result['source']==SOURCE and result['captured']==STAMP
    assert db.conn.total_changes==before and db.recent_audit()==audit


def test_differ_and_multiple_names(local):
    _,svc=local;sid,rev=sub(svc)
    rows=review(svc,sid,rev,'DHCP,192.0.2.1,a.example\nA,192.0.2.1,b.example\nDHCP,192.0.2.2,a.example\nDHCP,192.0.2.2,b.example')['rows']
    assert rows[0]['relationship']=='Supplied names differ — review'
    assert rows[1]['relationship']=='Multiple supplied DHCP names — review'


def test_ipv6_normalizes(local):
    _,svc=local;sid,rev=sub(svc,'2001:db8::/64');record(svc,sid,rev,'2001:db8::1')
    result=review(svc,sid,rev,'DHCP,2001:0db8:0:0::1,host.example\nAAAA,2001:db8::1,HOST.EXAMPLE.')
    assert len(result['rows'])==1 and result['rows'][0]['address']=='2001:db8::1' and result['rows'][0]['local_state']=='Reserved'


def test_cancelled_history_expired_not_available(local,monkeypatch):
    db,svc=local;sid,rev=sub(svc);rid=record(svc,sid,rev);r=row(svc,sid,rid)
    monkeypatch.setattr('netconfig.ipam_local.time.time',lambda:r['expires']+1)
    assert review(svc,sid,rev,'A,192.0.2.1,a.example')['rows'][0]['local_state']=='Reservation expired'
    svc.cancel_record('admin',rid,r['revision'])
    assert review(svc,sid,rev,'A,192.0.2.1,a.example')['rows'][0]['local_state']=='Cancelled history only'


@pytest.mark.parametrize('body',[
    '', 'DHCP,192.0.3.1,a.example','A,192.0.2.0,a.example','A,192.0.2.255,a.example',
    'AAAA,192.0.2.1,a.example','A,2001:db8::1,a.example','DHCP,::ffff:192.0.2.1,a.example',
    'DHCP,192.0.2.1,<script>','DHCP,192.0.2.1,=1+1','TXT,192.0.2.1,a.example',
    'A,192.0.2.1,a.example,extra','A,192.0.2.1,a.example\nA,192.0.2.1,A.EXAMPLE.',
    'A,192.0.2.1,"a.example','A,192.0.2.1,a.example\x00','A,192.0.2.1,a.example\n\n',
])
def test_reject_invalid_input_no_partial_result(local,body):
    db,svc=local;sid,rev=sub(svc);before=db.conn.total_changes
    with pytest.raises(ValueError):
        review(svc,sid,rev,body)
    assert db.conn.total_changes==before


@pytest.mark.parametrize('captured',['2026-01-01','2026-02-30T00:00:00Z','2099-01-01T00:00:00Z','1999-01-01T00:00:00Z'])
def test_bad_capture_time(local,captured):
    _,svc=local;sid,rev=sub(svc)
    with pytest.raises(ValueError):
        review(svc,sid,rev,'A,192.0.2.1,a.example',captured=captured)


def test_input_bounds_and_header():
    with pytest.raises(ValueError,match='size'):
        parse_review('x'*(MAX_BYTES+1),STAMP,SOURCE,1800000000)
    with pytest.raises(ValueError,match='100'):
        parse_review(HEADER+'\n'.join(f'A,192.0.2.1,h{i}.example' for i in range(101)),STAMP,SOURCE,1800000000)
    with pytest.raises(ValueError,match='header'):
        parse_review('ip,name\n192.0.2.1,a.example',STAMP,SOURCE,1800000000)
    with pytest.raises(ValueError,match='source'):
        parse_review(HEADER+'A,192.0.2.1,a.example',STAMP,'<script>',1800000000)


def test_stale_archived_unauthorized_and_integrity(local):
    db,svc=local;sid,rev=sub(svc);data='A,192.0.2.1,a.example'
    Users(db.conn).create('viewer','fixture',role='viewer')
    with pytest.raises(PermissionError):
        review(svc,sid,rev,data,actor='viewer')
    with pytest.raises(ValueError):
        review(svc,sid,'0'*32,data)
    svc.subnet_lifecycle('admin',sid,rev,True);archived=svc.snapshot('admin',sid)['selected']
    with pytest.raises(ValueError,match='Archived'):
        review(svc,sid,archived['revision'],data)
    svc.subnet_lifecycle('admin',sid,archived['revision'],False);rev=svc.snapshot('admin',sid)['selected']['revision']
    db.conn.execute('DROP INDEX ipam_local_one_current');db.conn.commit()
    with pytest.raises(ValueError):
        review(svc,sid,rev,data)


def test_web_review_admin_csrf_and_no_side_effect(console,monkeypatch):
    svc=LocalIPAM(console.m.db);sid=svc.add_subnet('tester','192.0.2.0/24','fixture');rev=svc.snapshot('tester',sid)['selected']['revision']
    monkeypatch.setattr(console.m,'_connect',lambda *a,**k:pytest.fail('Unexpected device access'))
    token=console.session();form={'action':'offline-review','csrf':'ux-csrf','subnet':sid,'revision':rev,'source':SOURCE,'captured':STAMP,'records':HEADER+'A,192.0.2.1,a.example'}
    assert 'Offline DHCP / DNS review' in console.request('GET','/ipam?subnet='+sid,token=token)[2]
    assert console.request('POST','/ipam',form)[0]==303
    assert console.request('POST','/ipam',dict(form,csrf='bad'),token=token)[0]==403
    assert console.request('POST','/ipam',dict(form,records=['a','b']),token=token)[0]==400
    assert console.request('POST','/ipam',dict(form,records=HEADER+'A,192.0.2.1,<script>'),token=token)[0]==400
    before=console.m.db.conn.total_changes
    code,headers,body=console.request('POST','/ipam',form,token=token)
    assert code==200 and headers['Cache-Control']=='no-store' and 'a.example' in body and 'not saved' in body and 'Actual use' in body
    assert console.m.db.conn.total_changes==before
    console.m.settings['core_db_backend']='postgres'
    try:
        assert console.request('POST','/ipam',form,token=token)[0]==403
    finally:console.m.settings['core_db_backend']='sqlite'
    console.m.users.set_role('tester','viewer')
    assert console.request('POST','/ipam',form,token=token)[0] in (303,403)
