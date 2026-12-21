#!/usr/bin/env python3
"""Exercise the IPv6 topology in an otherwise empty Linux guest. See README.md."""
from pathlib import Path
import re
import json
import os
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from design_v6 import (ROOT,SITES,BACKENDS,TENANTS,AS,LO,RID,
                       ORIGINS,BASE,SERVER,OOB,WIRES,PEER,external,verify)

def command(*args,check=True,timeout=20):
    p=sp.run(args,stdout=sp.PIPE,stderr=sp.PIPE,text=True,timeout=timeout)
    if p.returncode and check:
        raise RuntimeError(f'{args} returned {p.returncode}\n{p.stdout[-800:]}\n{p.stderr[-1200:]}')
    return p.stdout.strip()

class Exercise:
    def __init__(self,base,diag):
        self.base=base
        self.diag=diag
        self.ns={r:'m6-'+r for r in [*SITES,*['h'+h for h in TENANTS],'oob']}
        self.created=[]
        self.procs=[]
        self.etc=None
        self.logpath=base/'events.log'
        self.log=self.logpath.open('w')
        self.trust=base/'trust'
        self.trust.mkdir(mode=0o700)

    def wrap(self,n,*args):
        return ('ip','netns','exec',self.ns[n],*args)

    def run(self,n,*args,**kw):
        return command(*self.wrap(n,*args),**kw)

    def start(self,n,*args,**kw):
        p=sp.Popen(self.wrap(n,*args),stdout=kw.get('stdout',self.log),stderr=self.log,
                   cwd='/',env=kw.get('env',None),start_new_session=True)
        self.procs.append(p)
        return p

    def ip(self,n,*args,**kw):
        return command('ip','-n',self.ns[n],*args,**kw)

    def vty(self,n,daemon,cmd,**kw):
        return self.run(n,'vtysh','--vty_socket',self.base/n,'-d',daemon,'-c',cmd,**kw)

    def wait(self,test,label,timeout=90,delay=.25):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            for p in self.procs:
                if p.poll() is not None:
                    raise RuntimeError(f'Premature exit {p.returncode} from {p.args[:5]}')
            if test():return
            time.sleep(delay)
        raise TimeoutError('Timed out waiting for '+label)

    def setup(self):
        for ns in self.ns.values():
            if (Path('/run/netns')/ns).exists() or (Path('/etc/netns')/ns).exists():
                raise RuntimeError('Reserved namespace already exists '+ns)
        for n,ns in self.ns.items():
            command('ip','netns','add',ns)
            self.created.append(ns)
            self.ip(n,'link','set','lo','up')
            self.run(n,'sysctl','-qw','net.ipv6.conf.default.accept_dad=0',
                     'net.ipv6.conf.default.keep_addr_on_down=1','net.ipv6.conf.default.accept_ra=0','net.ipv6.conf.default.accept_redirects=0',
                     'net.ipv4.ip_forward=0','net.ipv6.conf.all.forwarding='+('1' if n in AS else '0'))
        etc=Path('/etc/netns')/self.ns['oob']
        etc.mkdir(parents=True)
        self.etc=etc
        (etc/'hosts').write_text('127.0.0.1 localhost rpki.metro.test\n::1 localhost\n')
        self.ip('oob','link','add','mgmt','type','bridge','stp_state','0')
        self.ip('oob','link','set','mgmt','up')
        for addr in OOB:self.ip('oob','addr','add',addr+'/24','dev','mgmt')
        for r in SITES:
            self.ip('oob','link','add','to'+r,'type','veth','peer','name','mgmt','netns',self.ns[r])
            self.ip('oob','link','set','to'+r,'master','mgmt')
            self.ip('oob','link','set','to'+r,'up')
            self.ip(r,'addr','add',RID[r]+'/24','dev','mgmt')
            self.ip(r,'link','set','mgmt','up')
            self.ip(r,'-6','addr','add',LO[r]+'/128','dev','lo')
            self.ip(r,'-6','route','add','blackhole',ORIGINS[AS[r]],'metric','999')
        for k,(a,p,x,b,q,y)in WIRES.items():
            self.ip(a,'link','add',p,'type','veth','peer','name',q,'netns',self.ns[b])
            for n,port,addr in [(a,p,x),(b,q,y)]:
                self.ip(n,'-6','addr','add',addr,'dev',port,'nodad')
                self.ip(n,'link','set',port,'up')
        for h in TENANTS:
            self.ip('h'+h,'-6','route','add','default','via',BASE[h]+'1')
        for h in BACKENDS:
            for no in ('53','54','55'):
                self.ip('h'+h,'-6','addr','add',BASE[h]+no+'/64','dev','lan','nodad')
        for r in SITES:self.run(r,'ping','-n','-c1','-W1',OOB[0])
        print('Eleven isolated namespaces. Fourteen IPv6 links, six management links, no external interface.',flush=True)

    def trust_start(self):
        self.start('oob',sys.executable,'-I','-u',ROOT/'authority.py',self.trust,
                   *(['--diagnose'] if self.diag else []))
    def trust_ready(self):
        self.wait(lambda:(self.trust/'ready').exists(),'private RRDP and two independent Routinator caches',300)
        for i in [10,11]:
            data=json.loads((self.trust/('vrps'+str(i)+'.json')).read_text())
            got={(v['prefix'],v['maxLength'],v['asn'],v['ta'])for v in data['roas']}
            if got!={(v,48,'AS'+str(k),'metro')for k,v in ORIGINS.items()}:raise ValueError(got)
        print('Krill private trust anchor, HTTPS RRDP and two Routinator processes. Both return the exact four VRPs.',flush=True)

    def daemon(self,r,name):
        folder=self.base/r
        config=ROOT/('frr/'+r+'-'+name+'.conf' if name!='zebra' else 'zebra.conf')
        dest=folder/(name+'.conf')
        shutil.copyfile(config,dest)
        dest.chmod(0o644)
        args=[Path('/usr/lib/frr')/name,'-f',dest,'-i',folder/(name+'.pid'),
              '-z',folder/'zserv.api','--vty_socket',folder,'-P','0']
        if name=='bgpd':args+=['-M','rpki']
        check=sp.run(self.wrap(r,*args,'-C'),stdout=sp.PIPE,stderr=sp.STDOUT,text=True,timeout=10)
        if check.returncode or 'Error' in check.stdout or 'unknown command' in check.stdout.lower():
            raise RuntimeError(f'{config} configuration parser\n{check.stdout}')
        self.start(r,*args)
        if name=='zebra':self.wait(lambda:(folder/'zserv.api').is_socket(),'ZAPI '+r,15,.04)

    def igp(self):
        for r in SITES:
            d=self.base/r
            d.mkdir(mode=0o750)
            shutil.chown(d,user='frr',group='frr')
            self.daemon(r,'zebra')
            if r in TENANTS:self.daemon(r,'isisd')
        def ready():
            for n in TENANTS:
                entries=json.loads(self.ip(n,'-j','-6','route','show',LO[PEER[n]]+'/128'))
                if not any(row.get('protocol')in [187,'isis']for row in entries):return False
            return True
        self.wait(ready,'IS-IS IPv6 loopback reachability',100)
        for r in TENANTS:
            self.run(r,'ping','-6','-n','-I',LO[r],'-c1','-W2',LO[PEER[r]])
        print('IS-IS level 2. All four remote loopbacks installed and reachable.',flush=True)

    def bgp(self):
        for n in SITES:self.daemon(n,'bgpd')
        def synced(n):
            data=self.vty(n,'bgpd','show rpki prefix-table',check=False)
            got={(ip+'/48',int(asn))for ip,asn in re.findall(r'([a-f0-9:]+)\s+48 -\s+48\s+(\d+)',data)}
            return got=={(v,k)for k,v in ORIGINS.items()}
        for n in SITES:self.wait(lambda:synced(n),'four RTR payloads on '+n,110)
        print('Exact RTR payloads on all six routers before admitting BGP sessions.',flush=True)
        for n in SITES:
            peers=[peer for *_,peer in external(n)]
            if n in PEER:peers.append(LO[PEER[n]])
            cmds=['configure terminal','router bgp '+str(AS[n])]+['no neighbor '+p+' shutdown'for p in peers]+['end']
            self.run(n,'vtysh','--vty_socket',self.base/n,'-d','bgpd',*[a for c in cmds for a in ('-c',c)])
        self.wait(lambda:all(self.has_all(n) for n in SITES),'all IPv6 aggregates in all BGP RIBs',100)
        print('All four aggregates visible on each router.',flush=True)

    def has_all(self,n):
        s=self.vty(n,'bgpd','show bgp ipv6 unicast json',check=False)
        if not s.startswith('{'):return False
        return set(json.loads(s).get('routes',{}))==set(ORIGINS.values())

    def diagnostics(self):
        print(self.logpath.read_text(errors='replace')[-3200:],flush=True)
        for n in 'ax':
            if self.ns[n]not in self.created:continue
            print('Routing at',n,self.ip(n,'-6','route',check=False)[:1300])
            for daemon,cmd in [('isisd','show isis neighbor'),('bgpd','show bgp ipv6 unicast summary'),('bgpd','show rpki cache-connection')]:
                if (self.base/n/(daemon+'.vty')).exists():
                    print(self.vty(n,daemon,cmd,check=False)[:1150])

    def cleanup(self):
        for p in reversed(self.procs):
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
        for p in self.procs:
            try:p.wait(timeout=3)
            except sp.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL)
                p.wait()
        if self.etc:
            (self.etc/'hosts').unlink(missing_ok=True)
            self.etc.rmdir()
        for name in reversed(self.created):command('ip','netns','delete',name)
        self.log.close()

def main():
    import services, trials
    if sys.argv[1:] not in (['run'],['run','--diagnose'],['check']):
        raise SystemExit('metro.py check | run [--diagnose]')
    verify()
    if sys.argv[1]=='check':return
    if sys.platform!='linux' or os.getuid()!=0 or set(os.listdir('/sys/class/net'))!={'lo'}:
        raise SystemExit('The exercise requires the disposable offline Linux guest.')
    if 'version 8.4.' not in command('/usr/lib/frr/bgpd','--version'):raise SystemExit('Requires FRR 8.4')
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(1))
    with tempfile.TemporaryDirectory(dir='/run',prefix='m6-')as tmp:
        base=Path(tmp)
        base.chmod(0o711)
        env=Exercise(base,'--diagnose'in sys.argv)
        try:
            env.setup()
            env.trust_start()
            services.start(env)
            env.igp()
            env.trust_ready()
            env.bgp()
            services.web_start(env)
            if env.diag:
                print(env.vty('a','bgpd','show bgp ipv6 unicast summary json')[:2100])
                print(env.vty('b','isisd','show isis neighbor'))
                print(env.vty('a','bgpd','show rpki cache-connection'))
                print(env.ip('a','-j','-6','route','show'))
                print(env.run('ha','traceroute','-6','-n','-I','-q','1','-w','0.5','-m','10',SERVER['d']))
            trials.run(env)
        except BaseException:
            env.diagnostics()
            raise
        finally:
            signal.signal(signal.SIGINT,signal.SIG_IGN)
            signal.signal(signal.SIGTERM,signal.SIG_IGN)
            env.cleanup()

if __name__=='__main__':main()
