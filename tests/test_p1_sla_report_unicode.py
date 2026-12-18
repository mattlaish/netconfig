"""SLA-09 saved report rendering only; local synthetic evidence, no devices."""
import csv
import hashlib
import io
import re
import shutil
import subprocess
import time
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace

import pytest

from netconfig import site_sla_export as export, site_sla_pdf as pdf
from netconfig import site_sla_contracts as contracts, site_sla_contract_web as web
from netconfig import site_sla_schedule as schedule
from netconfig.history_rollup import day_start
from test_parity04_site_sla_contracts import console, _start, _observations, RULE
from test_parity04_site_sla_pdf import _binary, _assert_pdf

LABEL = '臺灣台北網路測試中文 日本語 한글 café'


@pytest.fixture
def renderer():
    pytest.importorskip('fontTools')
    if not shutil.which('pdftotext'):
        pytest.skip('Poppler required for rendered text qualification')
    if not any(Path(p).is_file() for p in (
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/google-noto-sans-cjk-ttc/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/google-noto-sans-cjk/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJKtc-Regular.otf',
    )):
        pytest.skip('Provision the approved Noto Sans CJK TC font for Unicode qualification')


def _text(tmp_path, content):
    path=tmp_path/'report.pdf'
    path.write_bytes(content)
    proc=subprocess.run(['pdftotext','-raw','-enc','UTF-8',str(path),'-'],capture_output=True,check=True,timeout=15)
    assert not proc.stderr, proc.stderr.decode(errors='replace')
    return proc.stdout.decode('utf-8')


def test_unicode_pdf_real_text_and_ascii_storage(renderer,tmp_path):
    rows=[{'label':LABEL,'up_seconds':0,'incomplete':False}]
    cols=('label','up_seconds','incomplete')
    body=pdf.render_rows(rows,cols,export.MAX_BYTES)
    _assert_pdf(body)
    assert body==pdf.render_rows(rows,cols,export.MAX_BYTES)
    text=_text(tmp_path,body)
    assert LABEL in text and 'up_seconds: 0' in text and 'incomplete: False' in text
    assert b'/Subtype /Type3' in body and b'/ToUnicode' in body
    assert '\\u81fa' not in text


def test_long_unicode_wrap_and_font_group_rollover(renderer,tmp_path):
    # More than 255 distinct mapped glyphs: no character lost at font boundaries.
    value=''.join(chr(x) for x in range(0x4e00,0x4e00+270))
    body=pdf.render_rows([{'label':value}]*18,('label',),export.MAX_BYTES)
    text=_text(tmp_path,body)
    assert b'/U2 ' in body and len(re.findall(rb'/Type /Page /Parent',body))>1
    compact=re.sub(r'\s+','',re.sub(r'Site SLA report \| Page \d+ / \d+','',text))
    assert compact.count(value)==18
    assert body.isascii() and len(body)<=export.MAX_BYTES


def test_unavailable_font_and_unsupported_glyph_fail_closed(renderer,monkeypatch):
    for value in ('😀', 'e\u0301', 'שלום'):
        with pytest.raises(ValueError,match='faithfully render'):
            pdf.render_rows([{'label':value}],('label',),export.MAX_BYTES)
    monkeypatch.setattr(pdf,'_FONT_PATHS',(),raising=False)
    with pytest.raises(ValueError,match='local Noto'):
        pdf.render_rows([{'label':'臺灣'}],('label',),export.MAX_BYTES)
    # Existing ASCII and separator-only reports need no optional dependency.
    assert pdf.render_rows([{'label':'alpha · beta'}],('label',),export.MAX_BYTES).isascii()


def test_unicode_literal_controls_and_budget(renderer,tmp_path,monkeypatch):
    value='測試 (x) \\ literal\n /JavaScript'
    body=pdf.render_rows([{'label':value}],('label',),export.MAX_BYTES)
    assert '測試 (x)' in _text(tmp_path,body)
    assert r'\n /JavaScript' in _text(tmp_path,body)
    ascii_body=pdf.render_rows([{'label':'(x) \n /JavaScript'}],('label',),export.MAX_BYTES)
    assert b'\\\\n' in ascii_body and b'\\(x\\)' in ascii_body
    assert b'/OpenAction' not in body and b'/JS ' not in body
    with pytest.raises(ValueError,match='byte budget'):
        pdf.render_rows([{'label':value}],('label',),1000)
    monkeypatch.setattr(pdf,'MAX_PAGES',1)
    with pytest.raises(ValueError,match='page budget'):
        pdf.render_rows([{'label':value}]*80,('label',),export.MAX_BYTES)


class Table(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.rows=[];self.cell=None;self.row=None
    def handle_starttag(self,tag,attrs):
        if tag=='tr':
            self.row=[]
        if tag in ('td','th'):
            self.cell=''
    def handle_data(self,data):
        if self.cell is not None:
            self.cell+=data
    def handle_endtag(self,tag):
        if tag in ('td','th'):
            self.row.append(self.cell);self.cell=None
        if tag=='tr':
            self.rows.append(self.row);self.row=None


def test_three_formats_preserve_existing_rows_and_completeness(renderer,tmp_path,monkeypatch):
    data=[{'row_type':'period','site':'branch','retention_clipped':True},
          {'row_type':'metrics','site':'branch','label':LABEL,'up_seconds':0,'unknown_seconds':12,
           'down_list_truncated':True,'availability_pct':None,'target_status':'INDETERMINATE'},
          {'row_type':'observed_down','label':'=1+2 <測試>','incomplete':True,'start_clipped':False},
          {'row_type':'uncontracted','interval_seconds':15}]
    before=[dict(row) for row in data]
    monkeypatch.setattr(export,'rows',lambda *args:data)
    csv_text,_=export.render('branch',{},format='csv')
    html,_=export.render('branch',{},format='html')
    body,_=export.render('branch',{},format='pdf')
    expected=[[str(row[k]) if row.get(k) is not None else '' for k in export.COLUMNS] for row in data]
    parser=Table();parser.feed(html)
    assert parser.rows==[list(export.COLUMNS)]+expected
    csv_rows=list(csv.reader(io.StringIO(csv_text)))
    assert csv_rows[0]==list(export.COLUMNS)
    expected[2][export.COLUMNS.index('label')]="'=1+2 <測試>"
    assert csv_rows[1:]==expected
    text=_text(tmp_path,body)
    for key in ('Retention clipped: True.','Metric rows reporting unknown seconds: 1.',
                'Metric rows with truncated Down lists: 1.','Incomplete observed Down rows: 1.',
                'Uncontracted interval rows: 1.'):
        assert key in html and key in text
    for value in (LABEL,'=1+2 <測試>','up_seconds: 0','unknown_seconds: 12','interval_seconds: 15',
                  'start_clipped: False','target_status: INDETERMINATE'):
        assert value in text
    assert 'availability_pct:' not in text and data==before


def test_missing_retention_flag_not_claimed_complete(renderer,tmp_path,monkeypatch):
    monkeypatch.setattr(export,'rows',lambda *args:[{'row_type':'period'}])
    html,_=export.render('branch',{},format='html')
    body,_=export.render('branch',{},format='pdf')
    assert 'Retention clipped: Not reported.' in html
    assert 'Retention clipped: Not reported.' in _text(tmp_path,body)


def test_unicode_real_authorized_download_and_scheduled_digest(renderer,console,monkeypatch,tmp_path):
    m,site,cfg,job,ident=_start(console)
    args=(m,'branch',30,RULE,[],99,90)
    named=[dict(name='臺灣台北網路測試中文',required=[ident],target=99,coverage=90,service_id='new')]
    _,digest=contracts.preview(*args,services=named)
    rid=contracts.save(*args,digest,'tester',services=named)
    _observations(site,cfg,job)
    now=time.time();midnight=day_start(now)+86400
    monkeypatch.setattr(web,'time',SimpleNamespace(time=lambda:now))
    token=console.session();path=f'/site-sla-contracts?site=branch&id={rid}&export=pdf'
    before=[tuple(r) for r in m.db.conn.execute('SELECT * FROM site_sla_contracts')]
    status,h,body=_binary(console,path,token)
    assert status==200 and h['Content-Type']=='application/pdf' and h['Cache-Control']=='no-store'
    assert '臺灣台北網路測試中文' in _text(tmp_path,body)
    assert _binary(console,path,console.session('viewer'))[0]==403
    assert [tuple(r) for r in m.db.conn.execute('SELECT * FROM site_sla_contracts')]==before
    schedule.configure(m,'branch',1,'pdf','tester',now=now)
    assert schedule.run_due(m,now=midnight+1)==[('branch','GENERATED')]
    assert schedule.run_due(m,now=midnight+2)==[]
    stored=m.db.conn.execute('SELECT content,digest FROM site_sla_report_schedules').fetchone()
    data,fmt=schedule.download(m,'branch',now=midnight+1)
    assert fmt=='pdf' and stored['content'].encode('ascii')==data
    assert stored['digest']==hashlib.sha256(data).hexdigest()
    assert '臺灣台北網路測試中文' in _text(tmp_path,data)
    assert [tuple(r) for r in m.db.conn.execute('SELECT * FROM site_sla_contracts')]==before
    assert not schedule.status(m,'branch',now=schedule.status(m,'branch',now=midnight+1)['expires_at'])['available']
