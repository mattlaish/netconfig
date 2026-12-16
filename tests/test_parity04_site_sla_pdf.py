"""PDF export and scheduling on the existing authenticated Site report route."""
import hashlib
import http.client
import re
import time
from types import SimpleNamespace

import pytest

from netconfig import site_sla_contracts as c, site_sla_contract_web as web
from netconfig import site_sla_export as export, site_sla_schedule as schedule
from netconfig import site_sla_pdf as pdf
from netconfig.history_rollup import day_start
from test_parity04_site_sla_contracts import console, _start, _save, _observations, RULE


def _binary(console,path,token):
    conn=http.client.HTTPConnection('127.0.0.1',console.server.server_address[1],timeout=10)
    try:
        conn.request('GET',path,headers={'Cookie':f'ncsid={token}'})
        response=conn.getresponse()
        return response.status,dict(response.getheaders()),response.read()
    finally:
        conn.close()


def _assert_pdf(body):
    assert body.startswith(b'%PDF-1.4\n') and body.endswith(b'%%EOF\n')
    assert body.isascii()
    xref=int(body.rsplit(b'startxref\n',1)[1].splitlines()[0])
    assert body[xref:].startswith(b'xref\n0 ')
    entries=body[xref:].splitlines()
    count=int(entries[1].split()[1])
    for i,entry in enumerate(entries[3:count+2],1):
        offset=int(entry.split()[0])
        assert body[offset:].startswith(f'{i} 0 obj\n'.encode())
    assert b'/OpenAction' not in body and b'/JavaScript' not in body


def test_pdf_revision_and_history_exact_binary(console,monkeypatch):
    m,site,cfg,job,ident=_start(console)
    rid,_=_save(m,ident,goal=99);_observations(site,cfg,job)
    now=time.time()
    monkeypatch.setattr(web,'time',SimpleNamespace(time=lambda:now))
    token=console.session()
    for query,result,revision in (
        (f'id={rid}',c.report(m,'branch',rid,now=now),rid),
        ('history_days=1',c.history(m,'branch',day_start(now),now,now=now),None),
    ):
        path=f'/site-sla-contracts?site=branch&{query}&export=pdf'
        status,headers,body=_binary(console,path,token)
        assert status==200 and headers['Content-Type']=='application/pdf'
        assert headers['Content-Disposition']=='attachment; filename="site-sla.pdf"'
        assert headers['Cache-Control']=='no-store' and int(headers['Content-Length'])==len(body)
        assert body==export.render('branch',result,revision,format='pdf')[0]
        _assert_pdf(body)
        assert b'unknown_seconds:' in body and b'availability_target_pct: 99' in body
        assert b'incomplete: True' in body
        assert _binary(console,path,console.session('viewer'))[0]==403
    assert 'export=pdf' in console.request('GET',f'/site-sla-contracts?site=branch&id={rid}',token=token)[2]


def test_pdf_literal_safety_pagination_and_budgets(monkeypatch):
    label='測試 (x) \\\\ literal\\n /JavaScript'
    rows=[{'label':label,'up_seconds':0,'incomplete':False} for _ in range(80)]
    # The Unicode case requires the optional OS font; the independent ASCII
    # path remains tested by the existing route/schedule tests.
    try:
        font=pdf._open_font()
    except ValueError as exc:
        pytest.skip(str(exc))
    else:
        font.close()
    body=pdf.render_rows(rows,('label','up_seconds','incomplete'),export.MAX_BYTES)
    assert body==pdf.render_rows(rows,('label','up_seconds','incomplete'),export.MAX_BYTES)
    # Injection-like text is rendered as a literal; no executable object is created.
    ascii_body=pdf.render_rows([{'label':'(x) \\ literal\n /JavaScript','up_seconds':0,'incomplete':False}],
                               ('label','up_seconds','incomplete'),export.MAX_BYTES)
    assert b'\\(x\\)' in ascii_body and b'up_seconds: 0' in ascii_body and b'incomplete: False' in ascii_body
    assert b'/OpenAction' not in body and b'/JS ' not in body
    assert b'/ToUnicode' in body and b'<6E2C>' in body and b'<8A66>' in body
    assert b'\\\\u6e2c' not in body
    assert len(re.findall(rb'/Type /Page /Parent',body))>1
    with pytest.raises(ValueError,match='byte budget'):
        pdf.render_rows(rows,('label',),100)
    monkeypatch.setattr(pdf,'MAX_PAGES',1)
    with pytest.raises(ValueError,match='page budget'):
        pdf.render_rows(rows,('label',),export.MAX_BYTES)


def test_pdf_schedule_digest_download_and_expiry(console,monkeypatch):
    m,site,cfg,job,ident=_start(console)
    _save(m,ident);_observations(site,cfg,job)
    now=time.time();midnight=day_start(now)+86400
    token=console.session()
    path='/site-sla-contracts'
    form=dict(site='branch',action='report_schedule_save',report_days='1',report_format='pdf',csrf='ux-csrf')
    assert console.request('POST',path,form,token=token)[0] in (302,303)
    assert schedule.run_due(m,now=midnight+1)==[('branch','GENERATED')]
    assert schedule.run_due(m,now=midnight+2)==[]
    row=m.db.conn.execute('SELECT content,digest FROM site_sla_report_schedules').fetchone()
    data,fmt=schedule.download(m,'branch',now=midnight+1)
    assert fmt=='pdf' and row['content'].encode('ascii')==data
    assert row['digest']==hashlib.sha256(data).hexdigest()
    _assert_pdf(data)
    monkeypatch.setattr(schedule,'time',SimpleNamespace(time=lambda:midnight+1))
    status,headers,body=_binary(console,path+'?site=branch&scheduled_export=1',token)
    assert status==200 and headers['Content-Type']=='application/pdf' and body==data
    assert headers['Content-Disposition']=='attachment; filename="site-sla-scheduled.pdf"'
    assert _binary(console,path+'?site=branch&scheduled_export=1',console.session('viewer'))[0]==403
    m.db.conn.execute("UPDATE site_sla_report_schedules SET content='bad'");m.db.conn.commit()
    with pytest.raises(ValueError,match='integrity'):
        schedule.download(m,'branch',now=midnight+1)
    expires=schedule.status(m,'branch',now=midnight+1)['expires_at']
    assert not schedule.status(m,'branch',now=expires)['available']
    with pytest.raises(ValueError,match='No retained'):
        schedule.download(m,'branch',now=expires)


def test_pdf_schedule_page_budget_fails_closed(console,monkeypatch):
    m,site,cfg,job,ident=_start(console)
    _save(m,ident);_observations(site,cfg,job)
    now=time.time();midnight=day_start(now)+86400
    schedule.configure(m,'branch',1,'pdf','tester',now=now)
    monkeypatch.setattr(pdf,'MAX_PAGES',1)
    assert schedule.run_due(m,now=midnight+1)==[('branch','FAILED')]
    assert not schedule.status(m,'branch',now=midnight+1)['available']
    assert tuple(m.db.conn.execute('SELECT content,digest FROM site_sla_report_schedules').fetchone())==(None,None)
