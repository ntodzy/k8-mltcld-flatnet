#!/usr/bin/env python3
"""Reconcile reserved host VXLAN without deleting active macvtap parents."""
import argparse
import json
from pathlib import Path
import subprocess

TUNNEL='cs740hvx'
BRIDGE='cs740br'


def command(argv):
    return subprocess.check_output(argv,text=True)


def links():
    return {l['ifname']:l for l in json.loads(command(['ip','-j','-d','link','show']))}


def children(name, devices, sysroot=Path('/sys/class/net')):
    result=[]
    for path in (sysroot/name).glob('upper_*'):
        child=path.name.removeprefix('upper_')
        if child not in devices:
            raise ValueError('Upper-device set changed during inspection; retry before changing the tunnel')
        result.append(devices[child])
    return result


def validate_tunnel(link):
    info=link.get('linkinfo',{})
    if info.get('info_kind')!='vxlan' or info.get('info_data',{}).get('id')!=740 or info['info_data'].get('port')!=4789:
        raise ValueError('Refusing to change an unrecognized cs740hvx device')


def cleanup():
    devices=links()
    if TUNNEL not in devices:return dict(removed=False)
    validate_tunnel(devices[TUNNEL])
    upper=children(TUNNEL,devices)
    if any(l.get('linkinfo',{}).get('info_kind')=='macvtap' for l in upper):
        return dict(removed=False,preserved='active macvtap parent')
    if any(l['ifname']!=BRIDGE for l in upper):
        raise ValueError('Unmanaged upper device on reserved VXLAN')
    command(['ip','link','delete',TUNNEL])
    return dict(removed=True)


def reconcile(physical,local,peers,mtu,attachment,phase):
    if attachment not in ('bridge','macvtap') or phase not in ('prepare','finalize'):
        raise ValueError('Invalid attachment or reconciliation phase')
    if mtu not in (1450,1500) or not peers or local in peers or len(set(peers))!=len(peers):
        raise ValueError('Invalid host VXLAN MTU/peer set')
    devices=links()
    if physical not in devices or devices[physical]['mtu']<mtu+50:
        raise ValueError('Host underlay MTU is insufficient')
    if json.loads(command(['ip','-j','-4','route','show','default','dev',physical])):
        raise ValueError('Experiment underlay carries a default route')
    if devices[physical].get('master') is not None:
        raise ValueError('Host underlay must not be enslaved to a bridge')
    if TUNNEL in devices:
        validate_tunnel(devices[TUNNEL])
        data=devices[TUNNEL]['linkinfo']['info_data']
        lower=data.get('link',devices[TUNNEL].get('link_index'))
        if data.get('local')!=local or lower not in (physical,devices[physical]['ifindex']):
            raise ValueError('Live VXLAN endpoint differs; restore a non-macvtap mode before changing underlay endpoints')
    else:
        command(['ip','link','add',TUNNEL,'type','vxlan','id','740','local',local,
                 'dev',physical,'dstport','4789','nolearning'])
        devices=links()
    upper=children(TUNNEL,devices)
    taps=[l for l in upper if l.get('linkinfo',{}).get('info_kind')=='macvtap']
    if any(l['ifname']!=BRIDGE and l not in taps for l in upper):
        raise ValueError('Unmanaged upper device on reserved VXLAN')
    master=devices[TUNNEL].get('master')
    if master is not None and master not in (BRIDGE,devices.get(BRIDGE,{}).get('ifindex')):
        raise ValueError('Reserved VXLAN belongs to an unmanaged master')
    if attachment=='macvtap':
        if master is not None:command(['ip','link','set','dev',TUNNEL,'nomaster'])
    else:
        if BRIDGE not in devices:command(['ip','link','add',BRIDGE,'type','bridge'])
        command(['ip','link','set',BRIDGE,'mtu',str(mtu),'up'])
        if taps:
            if phase=='finalize':raise ValueError('Macvtap children remain; refusing to enslave their parent')
        else:command(['ip','link','set',TUNNEL,'master',BRIDGE])
    command(['ip','link','set',TUNNEL,'mtu',str(mtu),'up'])
    command(['bridge','fdb','flush','dev',TUNNEL,'self'])
    for peer in peers:
        command(['bridge','fdb','append','00:00:00:00:00:00','dev',TUNNEL,'dst',peer,'self','permanent'])
    return dict(attachment=attachment,phase=phase,deferred_bridge=bool(taps and attachment=='bridge'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('cleanup','prepare','finalize'))
    parser.add_argument('--physical');parser.add_argument('--local');parser.add_argument('--peer',action='append',default=[])
    parser.add_argument('--mtu',type=int);parser.add_argument('--attachment',choices=('bridge','macvtap'))
    args=parser.parse_args()
    if args.action=='cleanup':result=cleanup()
    else:result=reconcile(args.physical,args.local,args.peer,args.mtu,args.attachment,args.action)
    print(json.dumps(result))


if __name__=='__main__':main()
