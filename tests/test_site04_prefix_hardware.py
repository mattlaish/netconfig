"""Offline line-card parser tests; not device or trusted ingest qualification."""
import hashlib
import json
import os
import subprocess
import sys
import pytest
from netconfig import site_prefix_hardware as fib

PREFIX = '192.0.2.0/24'
VRF = 'BLUE'


def table(slot=1, vrf=VRF, rows=None):
    if rows is None:
        rows = [f'{PREFIX} Attached Ethernet2/1']
    return ('\n'.join([f'slot  {slot}', '=======', '', f'IPv4 routes for table {vrf}/base', '',
                      "'*' denotes recursive route", '-----+-----+-----+-----',
                      'Prefix | Next-hop | Interface | Labels', '-----+-----+-----+-----', *rows])+'\n').encode()


def decode(raw):
    return fib.decode(raw, prefix=PREFIX, vrf=VRF)


def test_exact_positive_not_trusted():
    raw = table()
    result = decode(raw)
    assert result['report_sha256'] == hashlib.sha256(raw).hexdigest()
    assert result['rows'] == [dict(slot=1, destination_prefix=PREFIX, next_hop='Attached', interface='Ethernet2/1')]
    assert result['hardware_fib'] == result['packet_forwarding'] == 'unverified'
    assert result['source_authentication'] == 'not_verified'
    assert result['coverage'] == 'reported_slots_only'


def test_multi_slot_and_path():
    result = decode(table(rows=[f'{PREFIX} 192.0.2.1 Eth2/1', f'{PREFIX} 192.0.2.2 Eth2/2']) + table(slot=2))
    assert [r['slot'] for r in result['rows']] == [1,1,2]
    assert result['packet_forwarding'] == 'unverified'


@pytest.mark.parametrize('raw', [b'', b'\x1b[31m'+table(), table(vrf='RED'), table(rows=[]),
    table(rows=['192.0.0.0/16 Attached Ethernet2/1']), table(rows=['192.0.2.1/32 Attached Ethernet2/1']),
    table(rows=[f'{PREFIX} *192.0.2.1 Eth2/1']), table(rows=[f'{PREFIX} 192.0.2.1 Eth2/1 100']),
    table(rows=[f'{PREFIX} 999.0.0.1 Eth2/1']), table(rows=[f'{PREFIX} Attached Null0']),
    table(rows=[f'{PREFIX} Attached Ethernet2/1']*2), table()+table(), table()+b'Nexus#\n',
    table().replace(b'Labels',b'Unknown'), table().replace(b'/base',b'/other'),
    table()[:40], table()+b' '*fib.MAX_BYTES, table()+b'\x00', table().replace(b'slot  1',b'slot\r  1'),
    b''.join(table(slot=i) for i in range(1, fib.MAX_SLOTS+2)),
    table(rows=[f'{PREFIX} Attached Ethernet2/{i}' for i in range(1,fib.MAX_ROWS+2)])])
def test_fail_closed(raw):
    with pytest.raises(ValueError):
        decode(raw)


@pytest.mark.parametrize('prefix,vrf', [('192.0.2.1/24',VRF), ('192.0.2.0',VRF), ('2001:db8::/32',VRF), (PREFIX,'BLUE;show'), (PREFIX,'')])
def test_bad_request(prefix,vrf):
    with pytest.raises(ValueError):
        fib.decode(table(),prefix=prefix,vrf=vrf)


def test_cli_positive_and_refusal():
    cmd=[sys.executable,'-m','netconfig.site_prefix_hardware','--prefix',PREFIX,'--vrf',VRF]
    env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    ok=subprocess.run(cmd,input=table(),capture_output=True,env=env,timeout=10)
    assert ok.returncode==0 and json.loads(ok.stdout)['hardware_fib']=='unverified'
    bad=subprocess.run(cmd,input=table(vrf='RED'),capture_output=True,env=env,timeout=10)
    assert bad.returncode==2 and not bad.stdout and b'no hardware assertion' in bad.stderr


def test_crlf_and_documented_layout():
    raw = table(vrf='default', rows=['192.0.2.0/24       Attached                                 Ethernet2/1']).replace(b'\n', b'\r\n')
    result = fib.decode(raw, prefix=PREFIX, vrf='default')
    assert result['reported_vrf'] == 'default' and result['rows'][0]['interface'] == 'Ethernet2/1'
    assert result['report_sha256'] == hashlib.sha256(raw).hexdigest()
