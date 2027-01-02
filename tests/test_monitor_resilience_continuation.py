"""Local durable queue, provider hold and central Ping degradation contracts."""
import copy
import json
import time
from datetime import datetime, timezone, UTC
from email.utils import format_datetime

import pytest
from netconfig import cloud_read_adapter as c, monitor, monitor_persistence as p, icmp
from netconfig.manager import Manager
from netconfig.monitor_diagnostics import retry_after_seconds
from test_monitor_resilience import m, count
from test_adp21_cloud_read import setup, oauth
from test_sensor_channels_ping import WIN, DOWN
from test_web_ux import _device


def test_waiters_persist_and_manual_cannot_jump(m,tmp_path):
    now=time.time()
    dev={'created':1,'updated':1}
    def attempt(manager, key, buckets, ts, scheduled=True):
        with manager.db.conn.transaction():
            return c.reserve_ordered(manager.db.conn,buckets,ts,{'key':key},dev,scheduled=scheduled)
    assert attempt(m,'initial',['aws'],now) is None
    assert attempt(m,'first',['aws'],now+1).retry_at==now+15
    assert attempt(m,'second',['aws'],now+2).retry_at==now+15
    other=Manager(str(tmp_path/'home'))
    assert other is not None
    try:
        assert count(other,'cloud_budget_waiters')==2
        assert attempt(other,'manual',['aws'],now+15,False) is not None
        assert attempt(other,'unrelated',['azure'],now+15) is None
        assert attempt(other,'second',['aws'],now+15) is not None
        assert attempt(m,'first',['aws'],now+15) is None
        assert attempt(other,'second',['aws'],now+30) is None
        assert count(other,'cloud_budget_waiters')==0
        assert attempt(m,'stopped',['aws'],now+31) is not None
        assert attempt(other,'manual',['aws'],now+152,False) is None
        assert count(m,'cloud_budget_waiters')==0
    finally:
        other.close()

@pytest.mark.parametrize('raw,expected',[('45',45),('0',1),('86401',None),('-1',None),('SECRET',None),(True,None)])
def test_retry_after_numeric(raw,expected):
    assert retry_after_seconds(raw,1700000000)==expected


def test_retry_after_http_date():
    now=1700000000
    header=format_datetime(datetime.fromtimestamp(now+120,UTC),usegmt=True)
    assert retry_after_seconds(header,now)==120


def test_actual_throttled_worker_persists_safe_shared_hold(m,monkeypatch):
    m.vault.create('fixture-master-password',iters=10000);m.unlock_vault('fixture-master-password')
    j=setup(m,monkeypatch); material=c.reserve(m,j);monkeypatch.setenv(c.ENV,material)
    responses=[(200,oauth()),(429,{'secret':'DO-NOT-STORE'})]
    class Conn:
        def __init__(self,*a,**kw):
            pass
        def request(self,*a,**kw):
            pass
        def getresponse(self):
            status,body=responses.pop(0)
            class R:
                def getheader(self,k,default=None):
                    return '90' if k=='Retry-After' else 'application/json'
                def read(self,n):
                    return json.dumps(body).encode()
            r=R();r.status=status;return r
        def close(self):
            pass
    monkeypatch.setattr(c.http.client,'HTTPSConnection',Conn)
    row=c.collect(j)
    assert row['detail']=='PROVIDER_THROTTLED' and row['retry_after_seconds']==90
    assert 'DO-NOT-STORE' not in str(row)
    dev=m.inv.get(j['device']);monitor.persist_results(m,dev,[row])
    deadline=row['observed_at']+90
    assert {x['provider']:x['next_ts'] for x in m.db.conn.execute('SELECT * FROM cloud_read_budget')}=={'azure':deadline,'microsoft_identity':deadline}
    current=m.db.latest_monitor_results(j['device'],[(c.KIND,j['target'])])[(c.KIND,j['target'])]
    assert current['quality']=='unknown' and current['retry_at']==deadline
    m.db.conn.execute('UPDATE cloud_read_budget SET next_ts=?',(deadline+60,));m.db.conn.commit()
    assert monitor.persist_results(m,dev,[copy.deepcopy(row)])==[]
    assert all(x['next_ts']==deadline+60 for x in m.db.conn.execute('SELECT * FROM cloud_read_budget'))
    with pytest.raises(ValueError,match='Invalid provider retry delay'):
        monitor.persist_results(m,dev,[dict(row,retry_after_seconds=True)])


def test_low_space_ping_cycle_and_old_replay(m,monkeypatch):
    m.settings['optional_icmp_checks']=True
    _device(m,'router','192.0.2.1');m.ping.configure('router',enabled=True)
    job=m.ping.jobs()[0];dev=m.inv.get('router')
    def save(text,code):
        row=icmp.parse_output(text,code,4);p.persist_ping(m,dev,job,row);return row
    save(WIN,0); ident=m.channels.for_device('router')['id']
    tables=['sensor_channel_samples','sensor_observations','monitor_results']; before=[count(m,t) for t in tables]
    monkeypatch.setattr(p,'history_space_available',lambda _:False)
    down=save(DOWN,1)
    assert m.ping.current('router')['state']=='down'
    assert any(x['state']=='OPEN' for x in m.alert_lifecycle.list())
    save(WIN,0)
    assert m.ping.current('router')['state']=='up' and m.channels.for_device('router')['id']==ident
    assert all(x['state']=='RESOLVED' for x in m.alert_lifecycle.list())
    assert [count(m,t) for t in tables]==before
    assert p.persist_ping(m,dev,job,copy.deepcopy(down))==[]
    assert count(m,'monitor_skipped_receipts')==3  # normal Ping also retains its compact identity
    with pytest.raises(ValueError,match='Conflicting'):
        p.persist_ping(m,dev,job,dict(down,observed_at=time.time()))
    current=m.db.latest_monitor_results('router',[('ping','icmp')])[('ping','icmp')]
    assert current['gap_skipped']==2 and current['history_paused']
