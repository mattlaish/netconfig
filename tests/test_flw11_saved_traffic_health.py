"""Synthetic local history only; no acquisition, external data, or actual devices."""
from datetime import datetime
from types import SimpleNamespace
import sqlite3
import time
from urllib.parse import urlencode

import pytest
from netconfig.db import Database
from netconfig import web_traffic_health as review
from test_web_ux import console

NOW = datetime.fromisoformat('2026-12-13T12:30:00+08:00').timestamp()
HOUR = '2026-12-13T11:00'
START = review._window(HOUR,NOW)


@pytest.fixture
def local(tmp_path):
    db = Database(str(tmp_path/'saved.db'))
    c = db.conn
    for name in ('a','b'):
        c.execute('INSERT INTO devices(name,host) VALUES (?,?)',(name,'192.0.2.1'))
    c.commit()
    yield SimpleNamespace(db=db)
    db.close()


def rate(c,ts=START,device='a',idx='1',i=10,o=20):
    c.execute('INSERT INTO interface_samples(device,ifindex,ts,in_bps,out_bps) VALUES (?,?,?,?,?)',(device,idx,ts,i,o))


def health(c,ts=START,device='a',kind='http',status='200'):
    c.execute('INSERT INTO monitor_results(ts,device,kind,target,status,detail) VALUES (?,?,?,?,?,?)',(ts,device,kind,'private-target',status,'private-detail'))


def test_exact_scope_and_half_open_bins(local):
    c=local.db.conn
    for ts in (START-1,START,START+599,START+600,START+3599,START+3600):
        rate(c,ts);health(c,ts)
    rate(c,idx='2',i=1000);rate(c,device='b',i=2000);health(c,device='b',status='500');c.commit()
    rows=review.compare(local,'a','1',HOUR,now=NOW)
    assert [r['rate_count'] for r in rows]==[2,1,0,0,0,1]
    assert [r['health_count'] for r in rows]==[2,1,0,0,0,1]
    assert rows[0]['in']=='10 (2/2 numeric)' and rows[0]['states']=='http/200: 2'
    assert rows[0]['rate_span']=='11:00:00 – 11:09:59'
    assert rows[-1]['end']=='12:00:00'


def test_missing_zero_partial_and_device_wide_health(local):
    c=local.db.conn;rate(c,i=0,o=None);rate(c,START+2,i=-1,o=20);health(c,START+500,status='down');c.commit()
    r=review.compare(local,'a','1',HOUR,now=NOW)
    assert r[0]['in']=='0 (1/2 numeric)' and r[0]['out']=='20 (1/2 numeric)'
    assert r[0]['health_span']=='11:08:20 – 11:08:20'
    assert r[1]['in']==r[1]['states']=='Unknown' and r[1]['health_count']==0
    assert review.compare(local,'a','2',HOUR,now=NOW)[0]['states']=='http/down: 1'


@pytest.mark.parametrize('hour',['2026-12-13T11:01','2026-12-13T12:00','2026-12-06T11:00','2026-02-30T11:00','2026-12-13T11:00Z',''])
def test_invalid_hour(local,hour):
    with pytest.raises(review.ReviewError):
        review.compare(local,'a','1',hour,now=NOW)


@pytest.mark.parametrize('idx',['0','01','-1','1 OR 1=1','2147483648',''])
def test_invalid_ifindex(local,idx):
    with pytest.raises(review.ReviewError):
        review.compare(local,'a',idx,HOUR,now=NOW)


def test_projection_and_read_only_snapshot(local):
    c=local.db.conn;rate(c);health(c);c.commit();before=tuple(c._c.iterdump())
    allowed={'devices':{'name'},'interface_samples':{'device','ifindex','ts','in_bps','out_bps'},'monitor_results':{'device','ts','kind','status'}}
    def authorizer(action,table,col,*args):
        if action==sqlite3.SQLITE_READ and col not in allowed.get(table,set()):
            return sqlite3.SQLITE_DENY
        if action in (sqlite3.SQLITE_INSERT,sqlite3.SQLITE_UPDATE,sqlite3.SQLITE_DELETE):
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    c._c.set_authorizer(authorizer)
    try:
        assert review.compare(local,'a','1',HOUR,now=NOW)[0]['health_count']==1
    finally:
        c._c.set_authorizer(None)
    assert tuple(c._c.iterdump())==before


@pytest.mark.parametrize('stream',['rate','health'])
def test_cap_refuses_incomplete(local,monkeypatch,stream):
    monkeypatch.setattr(review,'_LIMIT',2)
    c=local.db.conn
    for i in range(3):
        (rate if stream=='rate' else health)(c,START+i)
    c.commit()
    body=review.render(SimpleNamespace(manager=local),'a',{'ifindex':['1'],'hour':[HOUR]},now=NOW)
    assert 'limit exceeded' in body and '<th>Peak in bps' not in body


def test_form_and_escaping(local):
    c=local.db.conn;rate(c);health(c,status='<script>secret</script>');c.commit()
    h=SimpleNamespace(manager=local)
    body=review.render(h,'a',{},now=NOW)
    assert 'Select an interface and hour' in body and '<th>Peak in bps' not in body
    body=review.render(h,'a',{'ifindex':['1'],'hour':[HOUR]},now=NOW)
    assert 'Other/unknown: 1' in body and 'private-target' not in body and 'private-detail' not in body
    assert '<script>secret' not in body and 'not simultaneous measurements' in body
    assert 'exactly one' in review.render(h,'a',{'ifindex':['1','2'],'hour':[HOUR]},now=NOW)
    assert '&lt;' in review.link('<a>') or '%3Ca%3E' in review.link('<a>')


def test_deleted_device_and_backend_refusal(local):
    with pytest.raises(review.ReviewError,match='no longer exists'):
        review.compare(local,'missing','1',HOUR,now=NOW)
    with pytest.raises(review.ReviewError,match='SQLite'):
        review.compare(SimpleNamespace(db=SimpleNamespace(dialect='postgres')),'a','1',HOUR,now=NOW)


def test_internal_read_error_sanitized(local,monkeypatch):
    def broken(*args,**kwargs):
        raise ValueError('private database error')
    monkeypatch.setattr(review,'compare',broken)
    body=review.render(SimpleNamespace(manager=local),'a',{'ifindex':['1'],'hour':[HOUR]},now=NOW)
    assert 'comparison unavailable' in body and 'private database error' not in body


def test_real_existing_http_route(console):
    # Reuses the existing local-only Web test fixture and authenticated device history route.
    m=console.m;now=time.time();start=int(now//3600)*3600-3600
    hour=datetime.fromtimestamp(start,review._ZONE).strftime('%Y-%m-%dT%H:%M')
    c=m.db.conn;c.execute('INSERT INTO devices(name,host) VALUES (?,?)',('a','192.0.2.1'));rate(c,start);health(c,start);c.commit()
    path='/device-history?'+urlencode({'name':'a','kind':'traffic_health','ifindex':'1','hour':hour})
    status,_,_=console.request('GET',path);assert status==303
    status,headers,body=console.request('GET',path,token=console.session());assert status==200
    assert 'no-store' in headers.get('Cache-Control','') and 'http/200: 1' in body and '10 (1/1 numeric)' in body
    assert 'private-target' not in body



def test_exact_cap_and_hour_crossing_midnight(local,monkeypatch):
    monkeypatch.setattr(review,'_LIMIT',2)
    hour='2026-12-12T23:00';start=review._window(hour,NOW)
    c=local.db.conn
    rate(c,start);rate(c,start+3599);health(c,start+3599);c.commit()
    rows=review.compare(local,'a','1',hour,now=NOW)
    assert rows[0]['start']=='23:00:00' and rows[-1]['end']=='00:00:00'
    assert sum(r['rate_count'] for r in rows)==2
    assert rows[-1]['health_count']==1


def test_existing_entry_points():
    from netconfig.web_ui import render_netflow_section
    handler=SimpleNamespace(manager=SimpleNamespace(settings={'netflow_enabled':False}))
    html=render_netflow_section(handler,{'name':'a & b','host':'192.0.2.1'},None)
    assert '/device-history?name=a+%26+b&amp;kind=traffic_health' in html
    assert 'Compare saved interface traffic and health' in html
