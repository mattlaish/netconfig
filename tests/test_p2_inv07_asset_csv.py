"""Bounded local CSV of existing display rows, using only synthetic fixtures."""
import csv
import io
import json
import re
import shutil
import subprocess
from html import unescape

import pytest

from netconfig.web_ui import (_ASSET_EXPORT_COLUMNS, _ASSET_EXPORT_JS,
                              _asset_csv_export_panel, _managed_identity_table)
from test_web_ux import console, _device


def payload(body):
    value = re.search(r'data-asset-csv="([^"]+)"', body)
    assert value
    return json.loads(unescape(value.group(1)))


def decoded(row):
    return next(csv.reader(io.StringIO(','.join(row))))


def test_fixed_projection_and_unknown_utc():
    body = _managed_identity_table([{'device': 'fixture', 'chassis_serial': 'SER-001',
        'source': 'saved-fixture', 'ts': 1, 'interfaces': [{'name': 'not exported'}],
        'password': 'EXTRA-FIXTURE', 'secret_ref': 'REF-FIXTURE', 'sys_descr': 'RAW-FIXTURE'}])
    p = payload(body)
    assert decoded(p['headers']) == list(_ASSET_EXPORT_COLUMNS)
    assert decoded(p['rows'][0]) == ['fixture', 'Unknown', 'SER-001', 'Unknown', 'Unknown',
        'Unknown', 'Unknown', 'saved-fixture', '1970-01-01 00:00:01 UTC', '1']
    assert all(v not in body for v in ['EXTRA-FIXTURE', 'REF-FIXTURE', 'RAW-FIXTURE', 'not exported'])
    assert 'No fresh data or session check' in body
    assert 'not a general secret scanner' in body


def test_unicode_comma_quote_and_formula_defense():
    values = ['交換器,"北"', '=1+1', '  +1', '-1', '@sum', '＝1', 'ＡＢＣ', 'source', 'Unknown', '0']
    p = payload(_asset_csv_export_panel([values]))
    assert decoded(p['rows'][0]) == ['交換器,"北"', "'=1+1", "'  +1", "'-1", "'@sum", "'＝1", 'ＡＢＣ', 'source', 'Unknown', '0']


@pytest.mark.parametrize('value', ['password fixture', 'SNMP community fixture', 'private key fixture',
    'authorization fixture', 'https://fixture.invalid', 'line\nline', 'a\x00b', 'a\u200bb', '<fixture>', 'x'*257])
def test_unsafe_text_excluded_from_export_only(value):
    p = payload(_managed_identity_table([{'device': 'fixture', 'chassis_model': value}]))
    assert decoded(p['rows'][0])[5] == 'Excluded (unsafe text)'
    assert value not in json.dumps(p, ensure_ascii=False)


def test_empty_and_inconsistent_rows_refuse():
    assert 'data-asset-csv=' not in _managed_identity_table([])
    assert 'data-asset-csv=' not in _asset_csv_export_panel([['invalid']])


def test_existing_view_admission_no_mutation_or_extra_identity_read(console, monkeypatch):
    from netconfig.web_security_runtime import create_managed_session
    m = console.m
    _device(m, 'fixture-a', '192.0.2.10', secret_ref='NEVER-EXPORT-REF', notes='NEVER-EXPORT-NOTE')
    _device(m, 'fixture-b', '192.0.2.11')
    m.db.set_topology_device_identity('fixture-a', {'chassis_serial':'SER-ONE', 'source':'saved-fixture'}, observed_at=1)
    before = m.db.get_topology_device_identities()
    changes = m.db.conn.total_changes
    original = m.physical_topology_context
    reads = []
    def context():
        reads.append(1)
        return original()
    monkeypatch.setattr(m, 'physical_topology_context', context)
    monkeypatch.setattr(m, '_connect', lambda *a, **kw: pytest.fail('must not connect'))
    monkeypatch.setattr(m, 'snmp_poll', lambda *a, **kw: pytest.fail('must not poll'))
    code, headers, body = console.request('GET', '/topology', token=console.session('viewer'))
    assert code == 200 and headers['Cache-Control'] == 'no-store'
    p = payload(body)
    assert [decoded(r)[0] for r in p['rows']] == ['fixture-a', 'fixture-b']
    assert decoded(p['rows'][0])[2] == 'SER-ONE'
    assert decoded(p['rows'][1])[2] == 'Unknown'
    assert 'NEVER-EXPORT' not in json.dumps(p)
    assert len(reads) == 1
    assert m.db.get_topology_device_identities() == before and m.db.conn.total_changes == changes
    assert re.search(r'<script nonce="[^"]+">\s*\(function\(\)\{\s*const root=document.getElementById\(\'asset-csv-export\'\)', body)
    code, _, body = console.request('GET', '/topology')
    assert code == 303 and 'data-asset-csv=' not in body
    token, _ = create_managed_session(m.users.get('tester'))
    m.users.set_disabled('tester', True)
    code, _, body = console.request('GET', '/topology', token=token)
    assert code == 303 and 'data-asset-csv=' not in body
    assert len(reads) == 1


# Run the exact inline script with a minimal DOM and Blob receiver. This is not a
# browser qualification. No network or storage exists in this synthetic VM.
_NODE = r'''
const fs=require('fs'),vm=require('vm');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
function element(attrs={}) {return {attrs,events:{},value:'',checked:false,disabled:true,textContent:'',
  getAttribute(k){return this.attrs[k]},addEventListener(k,cb){this.events[k]=cb;},
  change(){this.events.change()},click(){this.events.click?.()},remove(){this.removed=true}}}
const cols=Array.from({length:10},(_,i)=>element({'data-asset-column':String(i)}));
cols.forEach((c,i)=>c.checked=input.cols.includes(i));
if(input.invalidIndex)cols[0].attrs['data-asset-column']='99';
const button=element(),range=element(),status=element();range.value=input.range;
const root={getAttribute:()=>JSON.stringify(input.payload),querySelector(s){return {'[data-asset-download]':button,'[data-asset-range]':range,'[data-asset-status]':status}[s]},querySelectorAll:()=>cols};
let blob=null,link=null,revoked=false,downloads=0;
const document={getElementById:()=>root,body:{appendChild(a){link=a}},createElement(){return {click(){downloads++},remove(){this.removed=true}}}};
const context={document,Blob,URL:{createObjectURL(b){blob=b;return 'blob:fixture'},revokeObjectURL(){revoked=true}},setTimeout(cb){cb()}};
vm.runInNewContext(input.script,context);
const disabled=button.disabled;
button.click();
(async()=>console.log(JSON.stringify({disabled,downloads,revoked,removed:link?.removed||false,filename:link?.download||null,bytes:blob?Array.from(new Uint8Array(await blob.arrayBuffer())):null,status:status.textContent})))();
'''


def run_script(cols, scope, invalid=False, malformed=False):
    node=shutil.which('node')
    if not node:
        pytest.skip('Node unavailable for local script fixture')
    p=payload(_managed_identity_table([{'device':'first','source':'source-a','ts':1},
        {'device':'second','source':'source-b','ts':2,'chassis_model':'secret fixture'}]))
    if malformed:
        p['rows'][0].pop()
    req={'cols':cols,'range':scope,'invalidIndex':invalid,'payload':p,
        'script':_ASSET_EXPORT_JS.removeprefix('<script>').removesuffix('</script>')}
    result=subprocess.run([node,'-e',_NODE],input=json.dumps(req),text=True,capture_output=True,check=True,timeout=10)
    return json.loads(result.stdout)


def test_local_script_all_rows_selected_columns():
    result=run_script([0,7,8],'all')
    assert not result['disabled'] and result['downloads']==1 and result['revoked'] and result['removed']
    assert result['filename']=='netconfig-asset-evidence.csv'
    raw=bytes(result['bytes']);assert raw.startswith(b'\xef\xbb\xbf') and raw.endswith(b'\r\n')
    assert list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))==[
        ['Device','Saved identity source','Identity observed (UTC)'],
        ['first','source-a','1970-01-01 00:00:01 UTC'],['second','source-b','1970-01-01 00:00:02 UTC']]


def test_local_script_single_selected_row_and_exclusion():
    result=run_script([0,5,8],'1')
    assert result['downloads']==1
    assert list(csv.reader(io.StringIO(bytes(result['bytes']).decode('utf-8-sig'))))==[
        ['Device','Reported model','Identity observed (UTC)'],['second','Excluded (unsafe text)','1970-01-01 00:00:02 UTC']]


@pytest.mark.parametrize('cols,scope,invalid,malformed', [([], 'all', False, False),
    ([0], '2', False, False), ([0], '-1', False, False), ([0], 'all', True, False),
    ([0], 'all', False, True)])
def test_local_script_invalid_selection_no_download(cols,scope,invalid,malformed):
    result=run_script(cols,scope,invalid,malformed)
    assert result['disabled'] and result['downloads']==0 and result['bytes'] is None
