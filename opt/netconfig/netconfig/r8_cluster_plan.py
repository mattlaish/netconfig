"""Render the approved R8 central-service ordering as a STOPPED CIB fragment.

This is an offline source integration aid, not a CIB apply or writer admission
interface. No live Pacemaker, storage, systemd or fence command is executed.
It deliberately excludes remote site agents and backup timer/oneshot activation.
The product's external profile remains blocked until actual exclusion, service
configuration, data placement and controlled rejoin are implemented/qualified.
"""
import argparse
import hashlib
from pathlib import PurePosixPath, Path
import re
import sys
import xml.etree.ElementTree as ET

from . import r8_publish as pub, r8_custody as custody, r8_quarantine as quarantine
from .trusted_https import strict_json

PLAN='cluster-resource-plan.json'
GROUP='netconfig-ha-central'
FIELDS={'schema','vg_name','lv_name','vg_uuid','lv_uuid','mountpoint','postgres_unit','state_dir','runtime_dir'}
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.+-]{0,126}')
PATH=re.compile(r'/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*')


def _match(regex,value):
    return isinstance(value,str) and regex.fullmatch(value) is not None


def _path(value):
    if not _match(PATH,value) or any(part in ('.','..') for part in value.split('/')):
        raise ValueError('Expected exact normalized absolute resource path')
    return PurePosixPath(value)


def _overlap(a,b):
    return a.is_relative_to(b) or b.is_relative_to(a)


def parse_plan(raw,confirm):
    if not _match(custody.HEX,confirm) or hashlib.sha256(raw).hexdigest()!=confirm:
        raise ValueError('Exact independently approved cluster resource plan required')
    p=strict_json(raw)
    if (not isinstance(p,dict) or set(p)!=FIELDS or type(p['schema']) is not int or p['schema']!=1
            or pub.canonical(p)!=raw or not all(_match(NAME,p[k]) for k in ('vg_name','lv_name'))
            or not all(_match(quarantine.LVM_ID,p[k]) for k in ('vg_uuid','lv_uuid'))
            or not _match(quarantine.PG_UNIT,p['postgres_unit'])):
        raise ValueError('Invalid cluster resource plan')
    mount,state,runtime=(_path(p[k]) for k in ('mountpoint','state_dir','runtime_dir'))
    # Initial explicit lab profile; reject system roots and restored state paths.
    # This is a syntactic constraint, not proof of actual mount/alias independence.
    if (not mount.is_relative_to('/srv') or mount==PurePosixPath('/srv')
            or not state.is_relative_to('/var/lib') or state==PurePosixPath('/var/lib')
            or not runtime.is_relative_to('/run') or runtime==PurePosixPath('/run')
            or _overlap(state,PurePosixPath('/var/lib/netconfig'))
            or _overlap(state,PurePosixPath('/var/lib/netconfig-site'))
            or _overlap(state,PurePosixPath('/var/lib/pgsql'))
            or any(_overlap(a,b) for a,b in ((mount,state),(mount,runtime),(state,runtime)))):
        raise ValueError('Unexpected shared, independent custody or volatile path')
    return p


def attrs(parent,kind,ident,values):
    elem=ET.SubElement(parent,kind,{'id':ident+'-'+kind})
    for name,value in values.items():
        ET.SubElement(elem,'nvpair',{'id':ident+'-'+kind+'-'+name,'name':name,'value':value})


def primitive(group,suffix,standard,typ,provider=None,parameters=None,monitor_timeout='30s'):
    ident=GROUP+'-'+suffix
    params={'id':ident,'class':standard,'type':typ}
    if provider is not None:
        params['provider']=provider
    element=ET.SubElement(group,'primitive',params)
    if parameters:
        attrs(element,'instance_attributes',ident,parameters)
    # Both group and every primitive are explicitly STOPPED. Never emit Started.
    attrs(element,'meta_attributes',ident,{'target-role':'Stopped','requires':'fencing'})
    ops=ET.SubElement(element,'operations')
    ET.SubElement(ops,'op',{'id':ident+'-monitor-30s','name':'monitor','interval':'30s','timeout':monitor_timeout})
    return element


def render(raw,confirm):
    """Return a deterministic, stopped Pacemaker group fragment for review.

    Default group semantics: colocated, sequential start, reverse stop. This
    fragment alone is not a complete CIB and cannot authorize a live apply.
    The trusted owner must verify names against UUIDs, exact shared data layout,
    placement restrictions, fencing and admission before any future activation.
    """
    p=parse_plan(raw,confirm)
    group=ET.Element('group',{'id':GROUP})
    attrs(group,'meta_attributes',GROUP,{'target-role':'Stopped'})
    primitive(group,'custody','ocf','custody-ready','netconfig',{'state_dir':p['state_dir'],'runtime_dir':p['runtime_dir']},monitor_timeout='25s')
    primitive(group,'lvm','ocf','LVM-activate','heartbeat',{'vgname':p['vg_name'],'vg_access_mode':'system_id'})
    primitive(group,'xfs','ocf','Filesystem','heartbeat',{'device':'/dev/'+p['vg_name']+'/'+p['lv_name'],'directory':p['mountpoint'],'fstype':'xfs'})
    primitive(group,'postgres','systemd',p['postgres_unit'].removesuffix('.service'))
    primitive(group,'web','systemd','netconfig-web')
    ET.indent(group,space='  ')
    return ET.tostring(group,encoding='utf-8',xml_declaration=True)+b'\n'


def main(argv=None):
    parser=argparse.ArgumentParser(description='Offline STOPPED NetConfig central resource group fragment; do not apply')
    parser.add_argument('--state',required=True); parser.add_argument('--confirm-plan-sha256',required=True)
    args=parser.parse_args(argv)
    try:
        if not Path(args.state).is_absolute():
            raise ValueError('Absolute protected plan directory required')
        with pub.locked_state(args.state) as fd:
            xml=render(pub.read_file(fd,PLAN),args.confirm_plan_sha256)
        sys.stdout.buffer.write(xml)
        return 0
    except Exception:
        print('HOLD: resource plan refused; no CIB or service changes',file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())
