"""Approved R6 transport/admission; synthetic device and actual loopback TLS.
No test claims native FX3/ASIC or device AAA qualification.
"""
import base64
import hashlib
import http.server
import json
import shutil
import ssl
import subprocess
import threading
import time

import pytest

from netconfig import site_nxapi as nx, trusted_https as https, site_snmp_controller as controller
from netconfig.site_agent import Spool, _validate_assignment_jobs
from netconfig.monitor_worker import collect as worker_collect
from test_site_snmp_controller import setup, send

PASSWORD='synthetic-secret-not-retained'
PIN='a'*64
SERIAL='SYNTHETIC123'


def enroll(setup,monkeypatch,*,pin=PIN):
    m,s,cfg=setup
    monkeypatch.setenv(nx.ENV,'1')
    return nx.enroll(m,'branch','sw',serial=SERIAL,pin=pin,username='fixture-reader',password=PASSWORD,
                  scopes=[dict(vrf='red',prefix='192.0.2.0/24')])


def job(setup,**options):
    m,s,cfg=setup
    return next(j for j in s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_nxapi=True,**options)['jobs'] if j['kind']=='nxapi')


def version(seconds=100,**changes):
    return dict(chassis_id='Nexus9000 C93180YC-FX3 Chassis',nxos_ver_str=nx.RELEASE,proc_board_id=SERIAL,
                kern_uptm_days=0,kern_uptm_hrs=0,kern_uptm_mins=seconds//60,kern_uptm_secs=seconds%60)|changes


def envelope(payload,*,mode='good',index=0):
    api=payload['ins_api']; cmd=api['input']
    if cmd=='show version':
        b=version(100 if mode!='reboot' or index==0 else 2)
        if mode=='model':
            b['chassis_id']='Nexus7000'
        if mode=='serial':
            b['proc_board_id']='WRONG'
        if mode=='release':
            b['nxos_ver_str']='unknown'
    elif cmd=='show module':
        b={'TABLE_modinfo':{'ROW_modinfo':{'modinf':1,'model':nx.MODEL}}}
        if mode=='module':
            b['TABLE_modinfo']['ROW_modinfo']['modinf']=True
    else:
        b='SYNTHETIC report, not equipment fixture: '+PASSWORD
    response={'ins_api':{'version':'1.0','type':api['type'],'sid':'eoc',
                         'outputs':{'output':{'input':cmd,'code':'200','body':b}}}}
    if mode=='wrong_input':
        response['ins_api']['outputs']['output']['input']='show other'
    if mode=='error':
        response['ins_api']['outputs']['output']['code']='400'
    if mode=='chunked':
        response['ins_api']['sid']='123'
    if mode=='multiple':
        response['ins_api']['outputs']['output']=[response['ins_api']['outputs']['output']]
    return response


def fake_wire(monkeypatch,mode='good'):
    calls=[]
    def post(host,port,path,payload,**kw):
        assert port==443 and path=='/ins'
        assert kw['pin']==PIN
        assert kw['headers']['Authorization']=='Basic '+base64.b64encode(('fixture-reader:'+PASSWORD).encode()).decode()
        assert payload['ins_api']['chunk']=='0'
        response=envelope(payload,mode=mode,index=len(calls));calls.append(payload)
        return response,hashlib.sha256(json.dumps(response).encode()).hexdigest()
    monkeypatch.setattr(nx,'post',post)
    return calls


def upload(setup,j,rows,seq=1,ts=None,**kw):
    m,s,cfg=setup
    return send(s,cfg,[dict(seq=seq,key=j['key'],observed_at=time.time() if ts is None else ts,rows=rows)],allow_nxapi=True,**kw)


def archived(setup):
    m,s,cfg=setup
    return [dict(r) for r in m.db.conn.execute("SELECT * FROM site_snmp_history WHERE category='nxapi_report'").fetchall()]


def test_assignment_spool_history(setup,monkeypatch,tmp_path):
    m,s,cfg=setup;ref=enroll(setup,monkeypatch)
    ordinary=s.assignment(cfg['site'],cfg['token'],cfg['instance'])
    assert not any(j['kind']=='nxapi' for j in ordinary['jobs'])
    assert not any(j['kind']=='nxapi' for j in s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_snmp=False,allow_nxapi=True)['jobs'])
    j=job(setup);assert _validate_assignment_jobs([j])=={j['key']:j}
    assert j['host']=='192.0.2.1' and j['site']=='branch' and j['device']=='sw'
    assert PASSWORD not in json.dumps(ordinary)
    assert m.vault.list_secrets()[ref]==['nxapi_enrollment']
    calls=fake_wire(monkeypatch)
    rows=worker_collect(dict(j,hard_deadline=30))
    assert rows[0]['status']=='observed' and rows[0]['evidence']['reported_slots']==[1]
    assert len(calls)==6 and [c['ins_api']['input'] for c in calls]==[nx.command(o,j['scope']) for o in nx.OPERATIONS]
    assert PASSWORD not in json.dumps(rows) and rows[0]['evidence']['hardware_fib']=='unverified'
    path=tmp_path/'spool.db';spool=Spool(path,cfg['generation']);assert spool.append(j['key'],rows,time.time());spool.conn.close()
    spool=Spool(path,cfg['generation']);samples=spool.batch();assert PASSWORD not in json.dumps(samples)
    assert send(s,cfg,samples,allow_nxapi=True)=={'ack':1};spool.acknowledge(1);assert spool.pending()==0;spool.conn.close()
    assert len(archived(setup))==1 and PASSWORD not in archived(setup)[0]['body']
    assert controller.topology_history(m,'branch')==[]
    timeline=controller.topology_history(m,'branch',all_categories=True);assert len(timeline)==1 and timeline[0]['category']==nx.CATEGORY
    detail=controller.topology_history_detail(m,'branch',cfg['generation'],1,all_categories=True)
    assert detail['body']==rows and detail['disposition']=='nxapi_diagnostic_only'
    assert not m.db.get_ip_neighbors('sw')
    assert upload(setup,j,rows,2)=={'ack':2}
    assert len(archived(setup))==1


@pytest.mark.parametrize('mode',['model','serial','release','module','wrong_input','error','chunked','multiple','reboot'])
def test_invalid_or_changed_reports_are_unknown(setup,monkeypatch,mode):
    enroll(setup,monkeypatch);j=job(setup);fake_wire(monkeypatch,mode)
    assert nx.collect(j)==nx.unknown(j)


@pytest.mark.parametrize('field,value',[('hardware_fib','verified'),('import_origin','verified'),('scope',{'vrf':'blue','prefix':'192.0.2.0/24'}),('reported_slots',[1,1]),('uptime_seconds',[90,80]),('certificate_sha256','b'*64),('managed_id','f'*32)])
def test_admission_rejects_forged_scope_and_authority(setup,monkeypatch,field,value):
    enroll(setup,monkeypatch);j=job(setup);fake_wire(monkeypatch);rows=nx.collect(j);rows[0]['evidence'][field]=value
    with pytest.raises(ValueError):
        upload(setup,j,rows)
    assert not archived(setup)
    assert upload(setup,j,nx.unknown(j))=={'ack':1}


def test_rotation_and_https_refusal(setup,monkeypatch):
    m,s,cfg=setup;ref=enroll(setup,monkeypatch);j=job(setup);fake_wire(monkeypatch);rows=nx.collect(j)
    with pytest.raises(PermissionError):
        send(s,cfg,[dict(seq=1,key=j['key'],observed_at=time.time(),rows=rows)],allow_nxapi=True,allow_snmp=False)
    with pytest.raises(PermissionError):
        send(s,cfg,[dict(seq=1,key=j['key'],observed_at=time.time(),rows=rows)],allow_nxapi=False)
    secret=m.vault.get_secret(ref);m.vault.set_secret(ref,**secret)
    assert job(setup)['key']!=j['key'];assert upload(setup,j,rows)=={'ack':1};assert not archived(setup)
    monkeypatch.delenv(nx.ENV);assert not any(j['kind']=='nxapi' for j in s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_nxapi=True)['jobs'])


@pytest.mark.parametrize('vrf,prefix',[('all','192.0.2.0/24'),('red; show run','192.0.2.0/24'),('red|bash','192.0.2.0/24'),('-bad','192.0.2.0/24'),('red','192.0.2.1/24'),('red','2001:db8::/32'),('red','192.0.2.0/24;show')])
def test_command_arguments(vrf,prefix):
    with pytest.raises(ValueError):
        nx.scope(vrf,prefix)


def test_wrong_site_and_disabled_device(setup,monkeypatch):
    m,s,cfg=setup;ref=enroll(setup,monkeypatch);j=job(setup)
    secret=m.vault.get_secret(ref);secret['nxapi_enrollment']['site']='different';m.vault.set_secret(ref,**secret)
    assert not any(j['kind']=='nxapi' for j in s.assignment(cfg['site'],cfg['token'],cfg['instance'],allow_nxapi=True)['jobs'])
    with pytest.raises(ValueError):
        nx.enroll(m,'branch','central',serial=SERIAL,pin=PIN,username='reader',password=PASSWORD,scopes=[j['scope']])


@pytest.fixture
def tls_fixture(tmp_path):
    openssl=shutil.which('openssl')
    assert openssl, 'openssl needed for actual TLS fixture'
    def run(*args):
        subprocess.run([openssl,*args],cwd=tmp_path,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    run('req','-x509','-newkey','rsa:2048','-nodes','-keyout','ca.key','-out','ca.pem','-subj','/CN=Synthetic Test CA','-days','1','-addext','basicConstraints=critical,CA:TRUE','-addext','keyUsage=critical,keyCertSign,cRLSign')
    for role in ('server','client'):
        run('req','-newkey','rsa:2048','-nodes','-keyout',role+'.key','-out',role+'.csr','-subj','/CN='+('localhost' if role=='server' else 'fixture-reader'))
        ext=tmp_path/(role+'.ext');ext.write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n'+('subjectAltName=DNS:localhost,IP:127.0.0.1\nextendedKeyUsage=serverAuth\n' if role=='server' else 'extendedKeyUsage=clientAuth\n'))
        run('x509','-req','-in',role+'.csr','-CA','ca.pem','-CAkey','ca.key','-CAcreateserial','-out',role+'.pem','-days','1','-extfile',ext.name)
    der=ssl.PEM_cert_to_DER_cert((tmp_path/'server.pem').read_text());pin=hashlib.sha256(der).hexdigest()
    return tmp_path,pin


class Server:
    def __init__(self,tls_fixture,handler,*,mtls=False):
        root,self.pin=tls_fixture; self.root=root; self.calls=[]
        calls=self.calls
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass
            def do_POST(self):
                payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                calls.append((self.path,payload,self.headers.get('Authorization'),bool(self.connection.getpeercert())))
                status,body=handler(payload)
                body=body if isinstance(body,bytes) else json.dumps(body).encode()
                self.send_response(status);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        self.http=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(root/'server.pem',root/'server.key')
        if mtls:
            ctx.load_verify_locations(root/'ca.pem');ctx.verify_mode=ssl.CERT_REQUIRED
        self.http.socket=ctx.wrap_socket(self.http.socket,server_side=True)
        self.thread=threading.Thread(target=self.http.serve_forever,daemon=True);self.thread.start()
    def __enter__(self):
        return self
    def __exit__(self,*exc):
        self.http.shutdown();self.http.server_close();self.thread.join()
    @property
    def port(self):
        return self.http.server_address[1]


def test_real_tls_nxapi_and_pin_before_auth(setup,monkeypatch,tls_fixture):
    root,pin=tls_fixture;enroll(setup,monkeypatch,pin=pin);j=job(setup)
    with Server(tls_fixture,lambda payload:(200,envelope(payload))) as server:
        def local(host,port,path,payload,**kwargs):
            return https.post('127.0.0.1',server.port,path,payload,cafile=str(root/'ca.pem'),**kwargs)
        monkeypatch.setattr(nx,'post',local)
        result=nx.collect(j);assert result[0]['status']=='observed';assert len(server.calls)==6
        assert upload(setup,j,result)=={'ack':1}
        bad=dict(j,pin='0'*64);assert nx.collect(bad)==nx.unknown(bad);assert len(server.calls)==6
        assert PASSWORD not in archived(setup)[0]['body']


@pytest.mark.parametrize('response',[(302,b''),(200,b'{"a":1,"a":2}'),(200,b'x'*65537)])
def test_real_tls_invalid_envelopes_refused(tls_fixture,response):
    root,pin=tls_fixture
    with Server(tls_fixture,lambda _payload:response) as server:
        with pytest.raises(ValueError):
            https.post('127.0.0.1',server.port,'/ins',{},pin=pin,cafile=str(root/'ca.pem'))
