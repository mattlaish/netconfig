"""Bounded Dashboard presentation and local preference contract; synthetic fixtures only."""
import json
import re
import shutil
import subprocess
import time
from html.parser import HTMLParser

import pytest
import netconfig.web as web
from netconfig.web_noc_layout import WIDGETS, NOC_JS, dashboard_content, dashboard_shell, widget
from test_web_ux import console, _device


REFRESH = {"X-NetConfig-Dashboard": "refresh"}


def test_fixed_widget_ids_and_escaped_identity():
    assert WIDGETS == ('overview', 'changes', 'traffic', 'correlation', 'analysis')
    with pytest.raises(ValueError):
        widget('required', 'must not enter optional layout')
    assert widget('traffic', '') == ''
    content = dashboard_content({'username': 'a"<b>', 'role': 'viewer'}, 'tabs', 'required', widget('overview', 'optional'))
    assert 'data-noc-user="a&quot;&lt;b&gt;"' in content
    assert '<div id="noc-required">required</div><div id="noc-widgets">' in content
    assert 'data-noc-widget="overview"' in content
    assert 'data-noc-widget="required"' not in content


@pytest.mark.parametrize('mode', ['on', 'hidden', 'off'])
def test_pending_approval_remains_outside_optional_widgets(console, mode, monkeypatch):
    from netconfig.workflow import Workflow
    m = console.m
    _device(m, 'fixture', '192.0.2.10')
    Workflow(m.db, m).submit(title='Fixture approval', body='show version', target_kind='device',
                             target_value='fixture', mode='command', requested_by='tester')
    m.settings['workspace_changes'] = mode
    m.settings['workspace_alerts'] = 'off'
    m.settings['workspace_incidents'] = 'off'
    m.settings['netflow_enabled'] = False
    monkeypatch.setattr(m, '_connect', lambda *a, **kw: pytest.fail('Must not contact equipment'))
    token = console.session('viewer', 'viewer-fixture')
    for headers in ({}, REFRESH):
        code, h, body = console.request('GET', '/dashboard', token=token, headers=headers)
        assert code == 200 and h['Cache-Control'] == 'no-store'
        required = body.split('<div id="noc-required">', 1)[1].split('<div id="noc-widgets">', 1)[0]
        assert 'Waiting for approval' in required and 'Needs attention' in required
        assert '<div class="sensor-value">1</div>' in required
        assert 'data-noc-widget=' not in required
        if mode == 'off':
            assert 'Requests are retained' in required and '/requests' not in required and 'Fixture approval' not in required
        else:
            assert 'Fixture approval' in required and '/requests' in required
        assert 'data-noc-widget="traffic"' not in body
        if headers:
            assert '<script' not in body and '<!doctype' not in body and 'noc-editor' not in body
        else:
            assert 'id="noc-editor"' in body and re.search(r'<script nonce="[^"]+">\s*\(function\(\)\{\s*\'use strict\';', body)
    if mode == 'off':
        assert console.request('GET', '/requests', token=token)[0] == 403


def test_same_existing_content_and_query_contract(console, monkeypatch):
    m = console.m
    m.settings['netflow_enabled'] = True
    collector = object()
    monkeypatch.setattr(web.Console, 'netflow', collector)
    dashboard = m.operations_console.dashboard
    calls = []
    def record_dashboard(*a, **kw):
        calls.append(('dashboard', a, kw)); return dashboard(*a, **kw)
    def record_traffic(*a, **kw):
        calls.append(('traffic', a, kw)); return None
    monkeypatch.setattr(m.operations_console, 'dashboard', record_dashboard)
    monkeypatch.setattr(m.operations_console, 'traffic', record_traffic)
    monkeypatch.setattr(m, '_connect', lambda *a, **kw: pytest.fail('Must not connect'))
    token = console.session('viewer')
    initial_changes = m.db.conn.total_changes
    for headers in ({}, REFRESH):
        calls.clear()
        code, _, body = console.request('GET', '/dashboard', token=token, headers=headers)
        assert code == 200 and 'Unknown — traffic evidence unavailable' in body
        assert calls == [('dashboard', (), {}), ('traffic', (collector,), {'window_seconds':3600, 'bucket_seconds':300, 'view_limit':5})]
    assert m.db.conn.total_changes == initial_changes


def test_passive_dashboard_does_not_touch_idle_or_absolute_expiry(console):
    token, rec = web._create_managed_session(console.m.users.get('tester'))
    rec['last_seen'] -= 60
    old, absolute = rec['last_seen'], rec['absolute_expires']
    for _ in range(3):
        code, h, body = console.request('GET', '/dashboard', token=token, headers=REFRESH)
        assert code == 200 and h['Cache-Control'] == 'no-store' and 'id="noc-content"' in body
        assert rec['last_seen'] == old and rec['absolute_expires'] == absolute
    assert console.request('GET', '/dashboard', token=token)[0] == 200
    assert rec['last_seen'] > old and rec['absolute_expires'] == absolute
    rec['last_seen'] = time.time() - web.SESSION_IDLE_SECONDS - 1
    assert console.request('GET', '/dashboard', token=token, headers=REFRESH)[0] == 303
    assert token not in web._SESSIONS


def test_passive_dashboard_absolute_expiry(console):
    token, rec = web._create_managed_session(console.m.users.get('tester'))
    rec['absolute_expires'] = time.time() - 1
    assert console.request('GET', '/dashboard', token=token, headers=REFRESH)[0] == 303
    assert token not in web._SESSIONS


def test_unauthenticated_disabled_password_reset_and_role_change(console, monkeypatch):
    m = console.m
    read = m.operations_console.dashboard
    calls = []
    def dashboard():
        calls.append(1); return read()
    monkeypatch.setattr(m.operations_console, 'dashboard', dashboard)
    assert console.request('GET', '/dashboard', headers=REFRESH)[0] == 303
    assert not calls
    token, rec = web._create_managed_session(m.users.get('tester'))
    last = rec['last_seen']
    m.users.set_role('tester', 'viewer')
    code, _, body = console.request('GET', '/dashboard', headers=REFRESH, token=token)
    assert code == 200 and 'data-noc-role="viewer"' in body and rec['last_seen'] == last
    assert len(calls) == 1
    m.users.set_password('tester', 'changed-password-123')
    assert console.request('GET', '/dashboard', headers=REFRESH, token=token)[0] == 303
    token, _ = web._create_managed_session(m.users.get('tester'))
    m.users.set_disabled('tester', True)
    assert console.request('GET', '/dashboard', headers=REFRESH, token=token)[0] == 303
    assert len(calls) == 1


def test_workspace_access_rechecked_each_refresh(console):
    from test_web_ux import _open_alert
    m = console.m
    m.settings['workspace_alerts'] = 'on'
    _open_alert(m, 'fixture', message='Synthetic alert')
    token = console.session('viewer')
    code, _, body = console.request('GET', '/dashboard', headers=REFRESH, token=token)
    assert code == 200 and 'Synthetic alert' in body and 'href="/alerts?view=maintenance"' in body
    m.settings['workspace_alerts'] = 'off'
    code, _, body = console.request('GET', '/dashboard', headers=REFRESH, token=token)
    assert code == 200 and 'Synthetic alert' not in body and 'href="/alerts?view=maintenance"' not in body
    assert console.request('GET', '/alerts', token=token)[0] == 403


# Exact first-party JS exercised with a small synthetic DOM/storage/fetch VM. No
# real browser, network, credentials, or external storage. The VM assertions
# cover observable behavior; native fullscreen/download/rendering are deferred.
_NODE = r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const registry=new Map(),docEvents={},store=new Map(Object.entries(input.store||{}));
let ticks=[],reads=0,writeKeys=[],fetches=[],pending=[],scrolls=[],created=[],confirm=true;
const ids=['overview','changes','traffic','correlation','analysis'];
class E {
  constructor(tag='div',id=''){this.tag=tag;this.id=id;this.children=[];this.parentElement=null;this.dataset={};this.events={};this.attrs={};this.hidden=false;this.open=false;this.checked=false;this.disabled=false;this.value='';this.textContent='';this.scrollLeft=0;this.scrollTop=0;}
  addEventListener(k,cb){this.events[k]=cb;}
  async fire(k){if(!this.disabled&&this.events[k])await this.events[k]({target:this});}
  setAttribute(k,v){this.attrs[k]=v;}
  append(...nodes){for(const n of nodes){if(n.parentElement)n.parentElement.children=n.parentElement.children.filter(x=>x!==n);n.parentElement=this;this.children.push(n);}}
  replaceChildren(...nodes){for(const c of this.children)c.parentElement=null;this.children=[];this.append(...nodes);}
  contains(n){return this===n||this.children.some(c=>c.contains(n));}
  find(f){if(f(this))return this;for(const n of this.children){const r=n.find(f);if(r)return r;}return null;}
  querySelector(s){if(s.startsWith('#'))return this.find(n=>n.id===s.slice(1));return this.find(n=>s.split(',').includes(n.tag));}
  replaceWith(n){const parent=this.parentElement;parent.children[parent.children.indexOf(this)]=n;n.parentElement=parent;this.parentElement=null;}
  focus(){document.activeElement=this;}
}
const body=new E('body');const root=new E('div','noc-console');body.append(root);
for(const id of ['noc-layout-status','noc-editor','noc-profile','noc-name','noc-widget-controls','noc-auto','noc-refresh-status','noc-sign-in','noc-refresh','noc-fullscreen','noc-delete','noc-save','noc-reset'])root.append(new E('div',id));
function content(user=input.user||'alice',role='viewer',keys=ids,mark='first'){
  const r=new E('div','noc-content');r.dataset={nocUser:user,nocRole:role};
  const req=new E('div','noc-required');req.textContent='Required '+mark;
  const box=new E('div','noc-widgets');
  for(const k of keys){const w=new E('section');w.dataset.nocWidget=k;w.textContent=mark+' '+k;if(k==='analysis')w.append(new E('details'));box.append(w);}
  r.append(req,box);return r;
}
root.append(content());
const $=id=>body.find(n=>n.id===id);
const document={activeElement:body,hidden:false,fullscreenElement:null,getElementById:$,
  createElement(tag){const e=new E(tag);created.push(e);return e;},createTextNode(text){const e=new E('#text');e.textContent=text;return e;},
  addEventListener(k,cb){docEvents[k]=cb;},importNode(n){return n;},
  async exitFullscreen(){document.fullscreenElement=null;docEvents.fullscreenchange?.();}};
root.requestFullscreen=async()=>{document.fullscreenElement=root;docEvents.fullscreenchange?.();};
const window={scrollX:14,scrollY:234,scrollTo(x,y){scrolls.push([x,y]);},confirm:()=>confirm};
const localStorage={getItem(k){reads++;if(input.storageFail)throw Error('blocked');return store.get(k)||null;},setItem(k,v){if(input.storageFail)throw Error('blocked');writeKeys.push(k);store.set(k,v);}};
function fetch(url,opts){fetches.push([url,opts]);return new Promise(resolve=>pending.push(resolve));}
let nextDoc=null;
class DOMParser {parseFromString(){return {getElementById:()=>nextDoc};}}
const context={document,window,localStorage,fetch,DOMParser,setInterval(fn,ms){ticks.push([fn,ms]);}};
vm.runInNewContext(input.js,context);
const order=()=> $('noc-widgets').children.map(n=>n.dataset.nocWidget);
const hidden=()=> $('noc-widgets').children.filter(n=>n.hidden).map(n=>n.dataset.nocWidget);
const flush=()=>new Promise(resolve=>setImmediate(resolve));
const toggle=async(id,value)=>{$(id).checked=value;await $(id).fire('change');};
function finish(opts={}){nextDoc=opts.noContent?null:content(opts.user||input.user||'alice',opts.role||'viewer',opts.keys||ids,'second');
  pending.shift()({ok:opts.ok!==false,status:opts.status||200,type:opts.type||'basic',redirected:!!opts.redirected,text:async()=>'<fixture>'});}
(async()=>{
  switch(input.case){
  case 'layout': {
    assert.deepEqual(order(),ids);assert.deepEqual(hidden(),[]);
    await toggle('noc-show-traffic',false);await $('noc-move-analysis-up').fire('click');
    assert.deepEqual(order(),['overview','changes','traffic','analysis','correlation']);assert.deepEqual(hidden(),['traffic']);
    assert.equal($('noc-required').textContent,'Required first');
    $('noc-name').value='Night shift';await $('noc-save').fire('click');
    const key='netconfig-noc-layout-v1:alice';assert.deepEqual(writeKeys,[key]);
    const stored=JSON.parse(store.get(key));assert.equal(stored.active,'Night shift');assert.deepEqual(stored.profiles[1].layout.hidden,['traffic']);
    assert(!store.get(key).includes('Required first'));assert(!store.get(key).includes('first traffic'));
    $('noc-profile').value='Default';await $('noc-profile').fire('change');assert.deepEqual(order(),ids);assert.deepEqual(hidden(),[]);
    $('noc-profile').value='Night shift';await $('noc-profile').fire('change');assert.deepEqual(hidden(),['traffic']);
    await $('noc-reset').fire('click');assert.deepEqual(hidden(),[]);assert.deepEqual(order(),ids);
    confirm=false;await $('noc-delete').fire('click');assert.equal($('noc-profile').value,'Night shift');
    confirm=true;await $('noc-delete').fire('click');assert.equal($('noc-profile').value,'Default');
    assert.equal(JSON.parse(store.get(key)).profiles.length,1);break;
  }
  case 'malformed':assert.deepEqual(order(),['analysis','overview','changes','traffic','correlation']);assert.deepEqual(hidden(),['traffic']);assert.equal($('noc-required').hidden,false);assert.equal($('noc-profile').value,'Shift');break;
  case 'isolation':assert.deepEqual(order(),ids);assert.deepEqual(hidden(),[]);assert.equal($('noc-profile').value,'Default');$('noc-name').value='Bob';await $('noc-save').fire('click');assert.deepEqual(writeKeys,['netconfig-noc-layout-v1:bob']);break;
  case 'storageFail':await toggle('noc-show-changes',false);$('noc-name').value='Test';await $('noc-save').fire('click');assert.match($('noc-layout-status').textContent,/local storage unavailable/);assert.deepEqual(hidden(),['changes']);break;
  case 'bound':$('noc-name').value='Too many';await $('noc-save').fire('click');assert.match($('noc-layout-status').textContent,/At most 12/);assert.equal(writeKeys.length,0);break;
  case 'fullscreen':await $('noc-fullscreen').fire('click');assert.equal(document.fullscreenElement,root);assert.equal($('noc-fullscreen').textContent,'Exit fullscreen');await $('noc-fullscreen').fire('click');assert.equal(document.fullscreenElement,null);break;
  case 'refresh':{
    assert.equal(ticks.length,1);assert.equal(ticks[0][1],30000);ticks[0][0]();assert.equal(fetches.length,0);
    await toggle('noc-show-traffic',false);await $('noc-move-analysis-up').fire('click');
    $('noc-widgets').children.find(n=>n.dataset.nocWidget==='analysis').querySelector('details').open=true;
    root.scrollLeft=12;root.scrollTop=345;
    document.activeElement=body;
    await toggle('noc-auto',true);await flush();assert.equal(fetches.length,1);
    assert.equal(fetches[0][0],'/dashboard');assert.equal(fetches[0][1].headers['X-NetConfig-Dashboard'],'refresh');assert.equal(fetches[0][1].redirect,'manual');assert.equal(fetches[0][1].cache,'no-store');
    ticks[0][0]();assert.equal(fetches.length,1);
    finish();await flush();assert.equal($('noc-required').textContent,'Required second');assert.deepEqual(hidden(),['traffic']);
    assert.deepEqual(order(),['overview','changes','traffic','analysis','correlation']);
    assert.equal($('noc-widgets').children.find(n=>n.dataset.nocWidget==='analysis').querySelector('details').open,true);
    assert.deepEqual(scrolls,[[14,234]]);assert.equal(root.scrollLeft,12);assert.equal(root.scrollTop,345);break;
  }
  case 'pause':{
    $('noc-editor').open=true;await toggle('noc-auto',true);assert.equal(fetches.length,0);
    $('noc-editor').open=false;document.hidden=true;ticks[0][0]();assert.equal(fetches.length,0);
    document.hidden=false;document.activeElement=$('noc-required');ticks[0][0]();assert.equal(fetches.length,0);
    document.activeElement=body;ticks[0][0]();assert.equal(fetches.length,1);
    await toggle('noc-auto',false);finish();await flush();assert.equal($('noc-required').textContent,'Required first');break;
  }
  case 'scopeChange':{
    await toggle('noc-auto',true);finish({keys:['overview','changes','analysis']});await flush();assert.deepEqual(order(),['overview','changes','analysis']);assert.equal($('noc-show-traffic'),null);assert.equal($('noc-required').textContent,'Required second');break;
  }
  case 'redirect':case 'role':case 'user':case 'missing':case 'forbidden':{
    await toggle('noc-auto',true);
    if(input.case==='redirect')finish({type:'opaqueredirect',status:303,ok:false});
    if(input.case==='forbidden')finish({status:403,ok:false});
    if(input.case==='role')finish({role:'admin'});
    if(input.case==='user')finish({user:'someone-else'});
    if(input.case==='missing')finish({noContent:true});
    await flush();assert.equal($('noc-content').children.length,0);assert.equal($('noc-auto').checked,false);assert.equal($('noc-auto').disabled,true);assert.equal($('noc-refresh').disabled,true);assert.equal($('noc-sign-in').hidden,false);assert.equal($('noc-editor').hidden,true);
    ticks[0][0]();assert.equal(fetches.length,1);break;
  }
  case 'error':await toggle('noc-auto',true);finish({status:500,ok:false});await flush();assert.equal($('noc-required').textContent,'Required first');assert.equal($('noc-auto').checked,false);assert.match($('noc-refresh-status').textContent,/may be stale/);break;
  default:throw Error('unknown case');
  }
  console.log('PASS '+input.case);
})().catch(e=>{console.error(e);process.exitCode=1;});
'''


def run_js(case, **extra):
    node = shutil.which('node')
    if not node:
        pytest.skip('Node unavailable for synthetic DOM fixture')
    result = subprocess.run([node, '-e', _NODE], input=json.dumps({'js':NOC_JS, 'case':case, **extra}),
                            text=True, capture_output=True, timeout=12)
    assert result.returncode == 0, result.stderr + result.stdout
    assert result.stdout.strip() == 'PASS '+case


@pytest.mark.parametrize('case', ['layout','fullscreen','refresh','pause','scopeChange','redirect','role','user','missing','forbidden','error'])
def test_actual_client_script(case):
    run_js(case)


def test_malformed_preferences_cannot_hide_mandatory_or_create_widget():
    stored = {'active':'Shift','profiles':[{'name':'Shift','layout':{'order':['analysis','required','analysis','overview'], 'hidden':['required','traffic','invented']}}]}
    run_js('malformed', store={'netconfig-noc-layout-v1:alice':json.dumps(stored)})


def test_preference_user_isolation():
    stored = {'active':'Shift','profiles':[{'name':'Shift','layout':{'order':['analysis'], 'hidden':['traffic']}}]}
    run_js('isolation', user='bob', store={'netconfig-noc-layout-v1:alice':json.dumps(stored)})


def test_storage_unavailable_safe_fallback():
    run_js('storageFail', storageFail=True)


def test_named_layout_bound():
    stored = {'active':'Default','profiles':[{'name':n,'layout':{}} for n in ['Default']+[f'Shift-{i}' for i in range(11)]]}
    run_js('bound', store={'netconfig-noc-layout-v1:alice':json.dumps(stored)})
