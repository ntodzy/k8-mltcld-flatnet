#!/usr/bin/env python3
"""Prepare isolated testbed workspaces and run one complete design block per bed."""
import argparse,copy,json,os,shutil,subprocess,sys,time
from pathlib import Path
if __package__ in (None,''):sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from experiments.shared.common import ROOT,save_json
BEDS={'current':(1,None),'cluster1':(2,['ms0934.utah.cloudlab.us','ms0923.utah.cloudlab.us']),
      'cluster2':(3,['ms1041.utah.cloudlab.us','ms1025.utah.cloudlab.us'])}

def prepare(directory,parent,clusters=None):
    directory=directory.resolve();directory.mkdir(parents=True,exist_ok=False)
    source=json.loads((ROOT/'infrastructure/config.json').read_text())
    parent=parent.resolve();prior=json.loads((parent/'collection.json').read_text())
    if prior['status'] in ('running','starting'):raise ValueError('Stop and restore the old collector before preparing distributed workspaces')
    if prior.get('restoration',{}).get('status')!='passed':raise ValueError('Previous cleanup must be verified')
    completed=[s['name'] for s in prior['plan'] if s['status']=='passed']
    spec=dict(campaign=directory.name,source_root=str(ROOT),parent=str(parent),completed_parent_cases=completed,
              samples=3,duration=30,guest_kernel='6.8.0-151-generic',host_kernel='6.8.0-149-generic',testbeds={})
    beds=dict(BEDS)
    for name,addresses in (clusters or {}).items():beds[name]=(BEDS[name][0],addresses)
    for name,(block,addresses) in beds.items():
        workspace=directory/'workspaces'/name
        shutil.copytree(ROOT,workspace,ignore=shutil.ignore_patterns('.git','.aws','.codex','.agents','results','__pycache__','.terraform','state','generated'))
        cfg=copy.deepcopy(source)
        if addresses:
            for host,address in zip(cfg['hypervisors'],addresses):host['address']=address
        # Key paths are deployment credentials, shared read-only across testbeds.
        for key in ('private_key_file','public_key_file'):
            p=Path(cfg['ssh'][key]).expanduser()
            cfg['ssh'][key]=str(p if p.is_absolute() else (ROOT/'infrastructure'/p).resolve())
        save_json(workspace/'infrastructure/config.json',cfg)
        (workspace/'infrastructure/config.json').chmod(0o600)
        if name=='current':
            for folder in ('generated','terraform/state'):
                shutil.copytree(ROOT/'infrastructure'/folder,workspace/'infrastructure'/folder)
            for p in (workspace/'infrastructure/generated').rglob('*'):
                if p.is_file():
                    try:p.write_text(p.read_text().replace(str(ROOT),str(workspace)))
                    except UnicodeDecodeError:pass
        subprocess.run(['git','init','-q',str(workspace)],check=True)
        subprocess.run(['git','-C',str(workspace),'add','.'],check=True)
        subprocess.run(['git','-C',str(workspace),'-c','user.name=CS740 snapshot','-c','user.email=snapshot@localhost','commit','-qm','snapshot distributed study sources'],check=True)
        spec['testbeds'][name]=dict(block=block,workspace=str(workspace),status='prepared',hosts=[h['address'] for h in cfg['hypervisors']])
    save_json(directory/'campaign.json',spec);return directory/'campaign.json'

def run_bed(campaign,name):
    manifest=campaign.parent/(name+'-status.json');spec=json.loads(campaign.read_text());bed=spec['testbeds'][name]
    root=Path(bed['workspace']);block=bed['block'];env=dict(os.environ,ANSIBLE_SSH_ARGS='-F /dev/null -o ControlMaster=auto -o ControlPersist=60s -o BatchMode=yes -o StrictHostKeyChecking=accept-new')
    # Private control sockets prevent identical guest IPs on separate beds sharing SSH sessions.
    env['ANSIBLE_SSH_CONTROL_PATH_DIR']=str(Path('/tmp')/('cs740-ssh-'+str(os.getpid())))
    status=dict(testbed=name,block=block,status='running',phase='preparing',pid=os.getpid(),stages={})
    def run(label,args):
        status['phase']=label;save_json(manifest,status)
        print(label,repr(args),flush=True)
        subprocess.run(args,cwd=root,env=env,check=True)
    def stage(label,args):
        out=root/'results/final/primary'/label
        if (out/'collection.json').exists():
            s=json.loads((out/'collection.json').read_text())
            if s['status']=='passed':status['stages'][label]=str(out);return
            args=['experiments/cli.py','run', 'isolation' if label=='isolation' else 'placement','--resume',str(out)]
        else:args += ['--output',str(out)]
        run(label,[sys.executable,*args]);status['stages'][label]=str(out);save_json(manifest,status)
    try:
        cfg=json.loads((root/'infrastructure/config.json').read_text())
        # Provisioning preserves the existing credentials and direct base attachments.
        run('deploy',['./infrastructure/deploy.sh','--auto-approve','apply'])
        ssh=['ssh','-F',str(root/'infrastructure/generated/ssh_config')]
        audit={}
        for h in cfg['hypervisors']:
            target='cs740-'+h['name']+'-jump'
            audit[h['name']]=subprocess.check_output(ssh+[target,'uname -r; lscpu; ip -brief link'],cwd=root,text=True)
            if audit[h['name']].splitlines()[0]!=spec['host_kernel']:raise ValueError('Host kernel mismatch: '+target)
            run('host-tools',ssh+[target,'sudo -n env DEBIAN_FRONTEND=noninteractive apt-get install -y bpftrace netperf'])
        save_json(campaign.parent/(name+'-hardware.json'),audit)
        for guest in ('control-1','worker-1','worker-2','worker-3'):
            deadline=time.monotonic()+600
            while True:
                try:subprocess.run(ssh+['-o','ConnectTimeout=10',guest,'true'],cwd=root,check=True,timeout=25,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);break
                except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
                    if time.monotonic()>deadline:raise RuntimeError('Guest SSH did not become ready: '+guest)
                    time.sleep(5)
        if name!='current':
            for guest in ('control-1','worker-1','worker-2','worker-3'):
                run('finish-configured-guest-updates',ssh+[guest,'while systemctl is-active --quiet apt-daily-upgrade.service || sudo -n fuser /var/lib/dpkg/lock-frontend >/dev/null 2>&1; do sleep 5; done; sudo -n unattended-upgrade'])
        run('baseline-setup',[sys.executable,'experiments/controls/setup.py','host-vxlan-1450','--reset'])
        for guest in ('control-1','worker-1','worker-2','worker-3'):
            kernel=subprocess.check_output(ssh+[guest,'uname -r'],cwd=root,text=True).strip()
            if kernel!=spec['guest_kernel']:raise ValueError('Guest kernel mismatch: '+guest+' '+kernel)
        common=['--blocks','3','--block-ids',str(block),'--samples','3','--duration','30','--testbed',name,'--campaign',spec['campaign']]
        stage('isolation',['experiments/cli.py','run','isolation',*common,'--guest-kernel',spec['guest_kernel'],'--host-kernel',spec['host_kernel']])
        # Prioritize architectures absent from the historical head-to-head.
        missing=['native-bridge','guest-vxlan','guest-vxlan-bridge']
        repeated=['native-macvtap','host-vxlan-macvtap','cilium-macvtap','cilium-bridge','host-vxlan']
        excluded=spec['completed_parent_cases']
        for label,architectures in (('missing',missing),('historical',repeated)):
            # Pass only exclusions belonging to this architecture selection.
            from experiments.studies.head_to_head import plan
            names={x['name'] for x in plan(3,20261125,architectures)}
            skip=[x for x in excluded if x in names]
            flags=['--exclude-cases',*skip] if skip else []
            if block==1:
                stage('diagnostics-'+label,['experiments/cli.py','run','placement',*common,'--architectures',*architectures,*flags,'--scopes','cross-host','--traces','--trace-blocks','1','--trace-scopes','cross-host','--diagnostics-only'])
        for label,architectures in (('missing',missing),('historical',repeated)):
            from experiments.studies.head_to_head import plan
            names={x['name'] for x in plan(3,20261125,architectures)};skip=[x for x in excluded if x in names]
            flags=['--exclude-cases',*skip] if skip else []
            stage('placement-'+label,['experiments/cli.py','run','placement',*common,'--architectures',*architectures,*flags])
        status.update(status='passed',phase='complete')
    except BaseException as exc:
        status.update(status='failed',error=str(exc));raise
    finally:save_json(manifest,status)

def launch(campaign,names):
    for name in names:
        status=campaign.parent/(name+'-status.json')
        if status.exists():
            s=json.loads(status.read_text())
            if s['status']=='passed':continue
            if s['status']=='running':
                try:os.kill(s['pid'],0)
                except ProcessLookupError:pass
                else:raise ValueError('Testbed is already running: '+name)
        pid=os.fork()
        if pid:print(name,'PID',pid,flush=True);continue
        os.setsid()
        with (campaign.parent/(name+'.log')).open('a') as log,open(os.devnull) as null:
            os.dup2(log.fileno(),1);os.dup2(log.fileno(),2);os.dup2(null.fileno(),0)
            try:run_bed(campaign,name)
            except BaseException:__import__('traceback').print_exc();os._exit(1)
        os._exit(0)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','run','status'));p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--parent',type=Path);p.add_argument('--cluster1',nargs=2);p.add_argument('--cluster2',nargs=2);p.add_argument('--testbeds',nargs='+',choices=tuple(BEDS),default=list(BEDS));a=p.parse_args()
    campaign=a.directory.resolve()/'campaign.json'
    if a.action=='prepare':
        if a.parent is None:p.error('prepare requires --parent')
        print(prepare(a.directory,a.parent,{k:getattr(a,k) for k in ('cluster1','cluster2') if getattr(a,k)}))
    elif a.action=='run':launch(campaign,a.testbeds)
    else:
        for name in a.testbeds:
            f=campaign.parent/(name+'-status.json');print(name,json.loads(f.read_text()) if f.exists() else 'not started')
if __name__=='__main__':main()
