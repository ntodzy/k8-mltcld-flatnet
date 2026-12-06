"""Live attachment proof for VM macvtap children of the host VXLAN device."""
import json
import xml.etree.ElementTree as ET

from experiments.shared.common import GENERATED, ROOT, guests, remote


def validate(data, vm, mtu=1450):
    links={l['ifname']:l for l in data['links']}
    if 'cs740br' in links:
        raise ValueError('Host macvtap mode must not retain the experiment bridge: '+vm)
    physical=links[data['physical_interface']]
    tunnel=links.get('cs740hvx',{})
    info=tunnel.get('linkinfo',{})
    detail=info.get('info_data',{})
    if (physical['mtu']!=1500 or physical.get('master') is not None or
        tunnel.get('mtu')!=mtu or tunnel.get('master') is not None or
        info.get('info_kind')!='vxlan' or detail.get('id')!=740 or detail.get('port')!=4789 or
        detail.get('link',tunnel.get('link_index')) not in (data['physical_interface'],physical['ifindex']) or
        detail.get('local')!=data['vtep'] or 'UP' not in tunnel.get('flags',[])):
        raise ValueError('Wrong host VXLAN underlay, identity, attachment or MTU: '+vm)
    matches=[i for i in ET.fromstring(data['xml']).findall('./devices/interface')
             if i.find('mac') is not None and i.find('mac').get('address','').lower()==data['experiment_mac'].lower()]
    if len(matches)!=1:raise ValueError('Cannot identify managed experiment NIC: '+vm)
    nic=matches[0];source=nic.find('source');target=nic.find('target');model=nic.find('model')
    if (nic.get('type')!='direct' or source is None or source.get('dev')!='cs740hvx' or
            source.get('mode')!='bridge' or target is None or nic.find('mtu') is not None or
            model is None or model.get('type')!='virtio'):
        raise ValueError('Expected direct macvtap over cs740hvx without unsupported MTU XML: '+vm)
    child=links.get(target.get('dev'),{})
    if (child.get('linkinfo',{}).get('info_kind')!='macvtap' or child.get('mtu')!=mtu or
        child.get('link_index',child.get('link')) not in ('cs740hvx',tunnel['ifindex']) or
        child.get('linkinfo',{}).get('info_data',{}).get('mode')!='bridge' or
        child.get('address','').lower()!=data['experiment_mac'].lower() or 'UP' not in child.get('flags',[])):
        raise ValueError('Live macvtap parent, mode, MAC or MTU differs: '+vm)
    # Flood entries implement remote unknown-unicast and broadcast delivery.
    destinations={row.get('dst') for row in data['fdb'] if row.get('mac')=='00:00:00:00:00:00'}
    if not data['peers'] or not set(data['peers']).issubset(destinations):
        raise ValueError('Missing remote VTEP flood destination: '+vm)
    return dict(status='passed',domain=vm,parent='cs740hvx',target=target.get('dev'),mtu=mtu)


def validate_guest(snapshot,vm):
    links=json.loads(snapshot['links'])
    interface=next((l for l in links if l['ifname']=='experiment'),{})
    if interface.get('mtu')!=1450 or 'UP' not in interface.get('flags',[]):
        raise ValueError('Guest experiment NIC must be up with MTU 1450: '+vm)
    if any(l.get('linkinfo',{}).get('info_kind') in ('vxlan','geneve') for l in links):
        raise ValueError('Host macvtap mode must not have a guest tunnel: '+vm)


def enrich(data,vm):
    inventory=guests(GENERATED/'guest_inventory.json')
    config=json.loads((ROOT/'infrastructure/config.json').read_text())
    host=next(h for h in config['hypervisors'] if h['name']==inventory[vm]['hypervisor'])
    settings=next(v for v in host['vms'] if v['name']==vm)
    hypervisors=json.loads((GENERATED/'experiment_hypervisors.json').read_text())['all']['children']['hypervisors']['hosts']
    data.update(physical_interface=host['network']['source'],experiment_mac=settings['mac_address'],
                vtep=hypervisors[host['name']]['vxlan_underlay_ipv4'],
                peers=[v['vxlan_underlay_ipv4'] for name,v in hypervisors.items() if name!=host['name']])
    return data


def audit(vm):
    inventory=guests(GENERATED/'guest_inventory.json')
    host='cs740-'+inventory[vm]['hypervisor']+'-jump'
    data=dict(xml=remote(GENERATED/'ssh_config',host,['sudo','-n','virsh','dumpxml',vm]),
              links=json.loads(remote(GENERATED/'ssh_config',host,['ip','-j','-d','link','show'])),
              fdb=json.loads(remote(GENERATED/'ssh_config',host,['bridge','-j','fdb','show','dev','cs740hvx'])))
    return enrich(data,vm)
