#!/usr/bin/env python3
"""Pin managed endpoint VM GRUB selection to an installed kernel, with restoration."""

# Allow grouped scripts to be invoked directly as well as with python -m.
import sys as _sys
from pathlib import Path as _Path
if __package__ in (None, ""):
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse
import fcntl
import json
from pathlib import Path
import re
import shlex

from experiments.shared.common import GENERATED, ROOT, guests, remote, save_json


def grub_selection(text, version):
    if not re.fullmatch(r'[A-Za-z0-9.+_-]+',version):raise ValueError('Invalid kernel version')
    title='Ubuntu, with Linux '+version
    entries=re.findall(r"^\s*menuentry\s+['\"]([^'\"]+)['\"]",text,re.M)
    submenus=re.findall(r"^\s*submenu\s+['\"]([^'\"]+)['\"]",text,re.M)
    if title not in entries or submenus!=['Advanced options for Ubuntu']:
        raise ValueError('Unsupported or ambiguous GRUB layout; no changes applied')
    return "GRUB_DEFAULT="+shlex.quote(submenus[0]+'>'+title)+"\nGRUB_SAVEDEFAULT=false\n"


AGENT=r'''
import json,os,subprocess,sys
from pathlib import Path
version,content,action=sys.argv[1:]
config=Path('/etc/default/grub.d/99-cs740-kernel.cfg')
backup=Path('/var/lib/cs740-network/kernel-guard.json')
def run(*args):subprocess.run(args,check=True,stdout=sys.stderr,stderr=sys.stderr)
def save(data):
 backup.parent.mkdir(parents=True,exist_ok=True)
 temp=backup.with_suffix('.tmp');temp.write_text(json.dumps(data,indent=2));temp.chmod(0o600);temp.replace(backup)
state=json.loads(backup.read_text()) if backup.exists() else None
if action=='pin':
 if not Path('/boot/vmlinuz-'+version).exists() or not Path('/boot/initrd.img-'+version).exists():
  raise RuntimeError('Requested kernel/initrd not installed; refusing to install or reboot automatically')
 if state and state.get('active'):
  if state['applied']!=content or not config.exists() or config.read_text()!=content:
   raise RuntimeError('Existing kernel guard differs; restore before repinning')
 else:
  if config.exists():raise RuntimeError('Refusing to overwrite an unowned kernel configuration')
  state=dict(active=True,applied=content,version=version,previous=None)
  save(state) # retain recovery record even if update-grub fails
 config.parent.mkdir(parents=True,exist_ok=True)
 config.write_text(content);config.chmod(0o644)
 run('update-grub')
elif action=='restore':
 if not state or not state.get('active'):raise RuntimeError('No active kernel guard backup')
 if not config.exists() or config.read_text()!=state['applied']:
  raise RuntimeError('Managed boot configuration changed; refusing unsafe restoration')
 config.unlink();run('update-grub');state['active']=False;save(state)
else:raise RuntimeError('Unknown action')
print(json.dumps(dict(status='passed',action=action,state=state,rebooted=False)))
'''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--pin');g.add_argument('--restore',action='store_true')
    p.add_argument('--vms',nargs='+',default=['worker-1','worker-2']);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--dry-run',action='store_true');args=p.parse_args()
    if args.dry_run:
        print(json.dumps(dict(vms=args.vms,pin=args.pin,restore=args.restore,reboot=False)));return
    if args.output.exists():raise ValueError('Output must be new')
    inventory=guests(GENERATED/'guest_inventory.json')
    if not args.vms or len(set(args.vms))!=len(args.vms) or any(v not in inventory or inventory[v]['cs740_role']!='worker' for v in args.vms):
        raise ValueError('Only distinct managed worker VMs are accepted')
    records=[]
    with (GENERATED/'collection.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            # Validate all GRUB layouts before changing any worker.
            settings={vm:grub_selection(remote(GENERATED/'ssh_config',vm,['sudo','-n','cat','/boot/grub/grub.cfg']),args.pin)
                      for vm in args.vms} if args.pin else {vm:'' for vm in args.vms}
            for vm in args.vms:
                record=json.loads(remote(GENERATED/'ssh_config',vm,['sudo','-n','python3','-c',AGENT,args.pin or '',settings[vm],'pin' if args.pin else 'restore']))
                records.append(dict(vm=vm,**record))
        finally:
            args.output.parent.mkdir(parents=True,exist_ok=True);save_json(args.output,records)
    print('Kernel boot-selection audit:',args.output)


if __name__=='__main__':main()
