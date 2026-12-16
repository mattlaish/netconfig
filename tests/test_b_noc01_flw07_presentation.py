"""Synthetic saved-result presentation; no live equipment or new acquisition."""
import copy
import re
import pytest
from netconfig import monitor, web_traffic
from test_web_ux import console, _device
from test_p1_flw040509_report_scope import fixture_data, render


@pytest.mark.parametrize('states,extra,css,value,detail', [
    ([], 0, 'dim', '0', 'Reachability: Unknown.'),
    ([], 2, 'dim', '2', 'Reachability: Unknown.'),
    (['not polled'], 0, 'dim', 'Unknown', '1 not polled · 0 out of date · 0 unknown'),
    (['out of date'], 0, 'dim', 'Unknown', '0 not polled · 1 out of date · 0 unknown'),
    (['unknown'], 0, 'dim', 'Unknown', '0 not polled · 0 out of date · 1 unknown'),
    (['unexpected'], 0, 'dim', 'Unknown', '0 not polled · 0 out of date · 1 unknown'),
    (['up','out of date','unknown','not polled'], 1, 'dim', '1 / 4', '1 reachable · 0 unreachable · 1 not polled · 1 out of date · 1 unknown'),
    (['up','up'], 0, 'ok', '2 / 2', '2 reachable · 0 unreachable'),
    (['unreachable'], 0, 'bad', '0 / 1', '0 reachable · 1 unreachable'),
    (['up','unreachable','unknown'], 0, 'bad', '1 / 3', '1 reachable · 1 unreachable'),
])
def test_dashboard_saved_health(console, monkeypatch, states, extra, css, value, detail):
    m=console.m
    expected={f'fixture-{i}':v for i,v in enumerate(states)}
    for i,name in enumerate(expected):
        _device(m,name,f'192.0.2.{i+1}',snmp_version='v2c')
    for i in range(extra):
        _device(m,f'other-{i}',f'198.51.100.{i+1}')
    seen=[]
    def state(facts,settings,now,*,manager,device):
        assert manager is m and settings is m.settings
        seen.append(device)
        return expected[device]
    monkeypatch.setattr(monitor,'snmp_availability',state)
    monkeypatch.setattr(m,'_connect',lambda *a,**k: pytest.fail('GET must not connect to equipment'))
    assert console.request('GET','/dashboard')[0]==303 and not seen
    token=console.session('viewer'); before=m.db.conn.total_changes
    for headers in ({},{'X-NetConfig-Dashboard':'refresh'}):
        status,h,body=console.request('GET','/dashboard',token=token,headers=headers)
        assert status==200 and h['Cache-Control']=='no-store'
        title='Devices reachable (saved SNMP status)' if states else 'Inventory devices'
        pattern=rf'<div class="sensor-card {css}"><div class="sensor-head"><span class="sensor-dot"></span>{re.escape(title)}</div><div class="sensor-value">{re.escape(value)}</div><div class="sensor-detail">(.*?)</div>'
        match=re.search(pattern,body); assert match and detail in match.group(1)
        if states:
            assert f'{len(states)} SNMP-configured / {len(states)+extra} inventory devices' in match.group(1)
        assert sorted(seen)==sorted(expected);seen.clear()
    assert m.db.conn.total_changes==before


@pytest.mark.parametrize('view',['sources','services','raw'])
def test_traffic_same_read_and_writer_counts(monkeypatch,view):
    status={'enabled':True,'configured':True,'pending':12,'written':3456,'dropped':8,'expired':2}
    data=fixture_data(storage={'source':'postgres','status':status},query='https')
    before=copy.deepcopy(data)
    body=render(monkeypatch,data,view=view,query='https')
    notice=web_traffic.history_notice(data['storage'])
    for text in (body,notice):
        assert 'pending now: 12' in text and 'Saved this run: 3,456' in text
        assert 'Not admitted to save queue: 8' in text and 'Expired before saving: 2' in text
        assert 'invalid records and capacity rejection' in text
        assert 'not the selected time range or exporter' in text
        assert 'History is incomplete' in text and 'could not be queued' not in text
        assert 'UDP packet loss, sequence gaps, parser failure and template expiry counts are Unknown here' in text
    assert data==before


@pytest.mark.parametrize('value',[None,False,-1,1.5,'<fixture>',float('inf')])
def test_invalid_counter_not_zero_or_raw(value):
    text=web_traffic._history_completeness(dict.fromkeys(('pending','written','dropped','expired'),value))
    assert text.count('Unknown')>=4 and 'History is incomplete' not in text and '<fixture>' not in text


def test_real_zero_not_complete_coverage():
    text=web_traffic._history_completeness(dict.fromkeys(('pending','written','dropped','expired'),0))
    assert 'pending now: 0' in text and 'Not admitted to save queue: 0' in text
    assert 'Zero counters do not establish complete coverage.' in text and 'History is incomplete' not in text


def test_unconfigured_writer_does_not_invent_counts(monkeypatch):
    storage={'source':'memory','status':{'enabled':True,'configured':False,'dropped':0}}
    body=render(monkeypatch,fixture_data(storage=storage))
    assert 'History writer counters unavailable here; completeness is Unknown.' in body
    notice=web_traffic.history_notice(storage)
    assert 'Database settings' in notice and 'Not admitted to save queue' not in notice


def test_write_problem_not_count_of_lost_records(monkeypatch):
    status={'enabled':True,'configured':True,'write_error':'fixture diagnostic','pending':2,'dropped':0,'expired':0}
    body=render(monkeypatch,fixture_data(storage={'source':'memory','status':status}))
    assert 'History reports a write problem; pending records may remain buffered' in body
    assert 'Write errors are status, not a count of lost records.' in body
    assert 'History is incomplete' not in body and 'fixture diagnostic' not in body
