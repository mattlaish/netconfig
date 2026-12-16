"""Read-only primary display regressions; only synthetic saved evidence."""
import copy
import json
import pytest
from netconfig.web_evidence import (_render_status_groups, _measurement_detail_table,
                                    _chart_groups, _render_telemetry_chart)
from netconfig.sensor import SensorEngine
from netconfig.apitokens import ApiTokens
from test_snmp_channels import console, setup, save, CPU


def measurement(kind='firmware', value='previous', unit='', primary_value=None, fresh=False):
    return {'sensor_type': 'vendor.example.'+kind, 'device':'fixture', 'resource':'sample',
            'value':value, 'unit':unit, 'status':'OK', 'updated_at':1700000000,
            'primary_result':{'id':'selected','label':'Selected <value>', 'unit':'ms',
                              'value':primary_value,'fresh':fresh,'status':'OK' if fresh else 'UNKNOWN',
                              'observed_at':1700000000 if fresh else None,'revision':2}}


@pytest.mark.parametrize('value,fresh,expected', [(0,True,'0 ms'),(False,True,'False'),(None,False,'Unknown'),(123,False,'Unknown')])
def test_card_and_detail_use_selected_primary(value,fresh,expected):
    item=measurement(primary_value=value,fresh=fresh)
    if isinstance(value,bool):
        item["primary_result"]["unit"]=""
    before=copy.deepcopy(item)
    card=_render_status_groups([item]); detail=_measurement_detail_table('fixture',[item])
    for markup in (card,detail):
        assert 'Primary · Selected &lt;value&gt;: '+expected in markup
        assert 'Saved scalar: previous' in markup
    assert item==before


def test_group_chart_legend_separates_saved_series_from_current_primary():
    item=measurement('cpu','17','%',0,True)
    key=SensorEngine.sensor_key(item['sensor_type'],'fixture','sample')
    histories={key:[{'value':'17','unit':'%','status':'OK','observed_at':1700000000}]}
    before=copy.deepcopy((item,histories))
    group=_chart_groups('fixture',[item],histories)[0]
    assert group['series'][0]['points']==[(1700000000.,17.)]
    html=_render_telemetry_chart(group)
    assert 'Last plotted scalar: 17 %' in html and 'Primary · Selected &lt;value&gt;: 0 ms' in html
    assert 'tabindex="0"' in html
    assert (item,histories)==before
    group['resolution']='daily'
    daily=_render_telemetry_chart(group)
    assert 'Last plotted daily average: 17 %' in daily and 'Primary ·' not in daily


def test_real_saved_web_and_api_primary_after_revision(console,monkeypatch):
    m,_=setup(console)
    save(m,[(CPU,40)])
    item=m.channels.for_device('fg','vendor.fortigate.cpu','')
    m.channels.save_policy(item['id'],item['revision'],'value',{'value':{'warning_above':80}},'test')
    monkeypatch.setattr(m,'snmp_poll',lambda *a,**k: pytest.fail('read must not poll'))
    token=console.session()
    bearer=ApiTokens(m.db.conn).create('reader',{'analytics:read'},created_by='test',role='viewer')[1]
    tables=('sensor_channel_samples','sensor_observations','channel_sensors','sensors')
    def saved():
        return {t:[dict(r) for r in m.db.conn.execute('SELECT * FROM '+t)] for t in tables}
    before=saved()
    scalar=m.sensors.list(device='fg',sensor_type='vendor.fortigate.cpu')[0]
    primary=scalar['primary_result']
    assert primary['value'] is None and not primary['fresh']
    code,_,data=console.request('GET','/api/v1/sensors?device=fg&type=vendor.fortigate.cpu',headers={'Authorization':'Bearer '+bearer})
    assert code==200 and json.loads(data)[0]['primary_result']==primary
    code,_,body=console.request('GET','/snmp?device=fg',token=token)
    assert code==200 and 'Primary · '+primary['label']+': Unknown' in body
    assert 'Last plotted scalar: 40 %' in body and 'Saved scalar: 40 %' in body
    code,_,fragment=console.request('GET','/device-monitoring-trends?name=fg',token=token)
    assert code==200 and 'Primary · '+primary['label']+': Unknown' in fragment
    assert saved()==before
