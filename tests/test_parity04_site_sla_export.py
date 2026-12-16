"""Read-only authorized Site report exports using actual accepted samples."""
import csv
import io
import time
from types import SimpleNamespace
from netconfig import site_sla_contracts as c, site_sla_export as export
from netconfig import site_sla_contract_web as web
from test_parity04_site_sla_contracts import console, _start, _save, _observations, RULE
from netconfig.history_rollup import day_start


def test_revision_export_preserves_metrics_and_frozen_targets(console,monkeypatch):
    m,site,cfg,job,ident=_start(console)
    rid,_=_save(m,ident,goal=99)
    _observations(site,cfg,job)
    now=time.time()
    monkeypatch.setattr(web,'time',SimpleNamespace(time=lambda:now))
    r=c.report(m,'branch',rid,now=now)
    status,headers,body=console.request('GET',f'/site-sla-contracts?site=branch&id={rid}&export=csv',token=console.session())
    assert status==200 and headers['Content-Type'].startswith('text/csv')
    assert headers['Cache-Control']=='no-store'
    assert headers['Content-Disposition']=='attachment; filename="site-sla.csv"'
    rows=list(csv.DictReader(io.StringIO(body)))
    a=next(x for x in rows if x['row_type']=='metrics' and x['scope']=='site')
    assert float(a['up_seconds'])==r['site']['seconds']['UP']
    assert float(a['down_seconds'])==r['site']['seconds']['DOWN']
    assert float(a['availability_target_pct'])==99
    assert a['revision']==rid and a['unit']=='sensor-s'
    assert any(x['row_type']=='observed_down' and x['incomplete']=='True' for x in rows)
    assert any(x['scope']=='required_service_business' for x in rows)
    assert len(c.revisions(m,'branch'))==1


def test_history_export_gaps_and_revision_local_targets(console,monkeypatch):
    m,site,cfg,job,ident=_start(console)
    first,_=_save(m,ident,goal=99)
    _observations(site,cfg,job)
    second,_=_save(m,ident,goal=85)
    _observations(site,cfg,job,6)
    now=time.time()
    monkeypatch.setattr(web,'time',SimpleNamespace(time=lambda:now))
    r=c.history(m,'branch',day_start(now),now,now=now)
    status,_,body=console.request('GET','/site-sla-contracts?site=branch&history_days=1&export=csv',token=console.session())
    assert status==200
    rows=list(csv.DictReader(io.StringIO(body)))
    gaps=[x for x in rows if x['row_type']=='uncontracted']
    assert sum(float(x['interval_seconds']) for x in gaps)==r['uncontracted_seconds']
    metrics=[x for x in rows if x['scope']=='site' and x['row_type']=='metrics']
    assert metrics[0]['target_status']=='' and metrics[0]['revision']==''
    assert {x['revision']:float(x['availability_target_pct']) for x in metrics[1:]}=={first:99,second:85}
    assert sum(float(x['up_seconds']) for x in metrics[1:])==float(metrics[0]['up_seconds'])
    assert float(rows[0]['contract_time_coverage_pct'])==r['contract_time_coverage']


def test_html_export_escaping_csv_formula_and_stable_service(console):
    m,site,cfg,job,ident=_start(console)
    args=(m,'branch',30,RULE,[],99,90)
    named=[dict(name='=1+2 <img src=x>',required=[ident],target=99,coverage=90,service_id='new')]
    _,digest=c.preview(*args,services=named)
    rid=c.save(*args,digest,'tester',services=named)
    _observations(site,cfg,job)
    token=console.session()
    status,h,body=console.request('GET',f'/site-sla-contracts?site=branch&id={rid}&export=html',token=token)
    assert status==200 and h['Content-Disposition']=='attachment; filename="site-sla.html"'
    assert '&lt;img src=x&gt;' in body and '<img src=x>' not in body and '<script' not in body
    assert 'Blank values are not available' in body
    status,_,body=console.request('GET','/site-sla-contracts?site=branch&history_days=1&export=csv',token=token)
    assert status==200
    rows=list(csv.DictReader(io.StringIO(body)))
    named_rows=[x for x in rows if x['scope']=='stable_service' and x['row_type']=='metrics']
    assert len(named_rows)==1 and named_rows[0]['service_id']
    assert named_rows[0]['label'].startswith("'=1+2")
    assert export._cell('  @SUM(1)')=="'  @SUM(1)"
    assert export._cell(-5)==-5


def test_export_authority_invalid_parameters_and_links(console):
    m,site,cfg,job,ident=_start(console)
    rid,_=_save(m,ident)
    path='/site-sla-contracts?site=branch&history_days=1'
    assert console.request('GET',path+'&export=csv',token=console.session('viewer'))[0]==403
    token=console.session()
    for suffix in ('&export=xlsx','&export=csv&export=html','&export=csv&id='+rid,
                   '&export=csv&history_days=2','&export=html&site=branch','&export=html&policy_days=1'):
        assert console.request('GET',path+suffix,token=token)[0]==400
    assert console.request('GET','/site-sla-contracts?site=branch&export=csv',token=token)[0]==400
    assert console.request('GET',path.replace('days=1','days=31')+'&export=csv',token=token)[0]==400
    assert 'export=csv' in console.request('GET',path,token=token)[2]
    assert 'export=html' in console.request('GET',f'/site-sla-contracts?site=branch&id={rid}',token=token)[2]
    assert len(c.revisions(m,'branch'))==1
