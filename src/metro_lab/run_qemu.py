#!/usr/bin/env python3
"""Build a diskless, NIC-less Debian 12 guest from a frozen arm64 file list.

Only the host downloads packages. No maintainer scripts are executed. Initramfs
entries are written as bytes, never extracted over the host filesystem.
"""
import argparse
import concurrent.futures
import gzip
import hashlib
import io
import json
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys
import threading
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parent
LOCK = ROOT / "packages.json"
PACKAGES = json.loads(LOCK.read_bytes())
ARCHIVE = 'https://deb.debian.org/debian/'
BB = ['sh', 'mount', 'umount', 'ls', 'ps', 'poweroff', 'cat', 'echo', 'date',
      'mkdir', 'hostname', 'insmod', 'mknod', 'chmod', 'sleep', 'lsmod', 'grep',
      'awk', 'sed', 'head', 'tail', 'touch', 'readlink', 'ln', 'rm', 'cp', 'mv',
      'env', 'kill', 'dmesg', 'chown', 'id', 'ipcalc', 'find', 'dd', 'cut', 'wc',
      'sort', 'sysctl', 'ipcs', 'test', 'sync','true','false','base64']
USERS = {'root': 0, 'daemon': 1, 'frr': 100, 'unbound': 101, 'bind': 102,
         'dnsmasq': 103, 'tcpdump': 104, 'nobody': 65534}

def get_package(name, cache, offline):
    version, path, digest, size = PACKAGES[name]
    dest = cache / (digest + '.deb')
    def ok(p):
        return p.is_file() and not p.is_symlink() and p.stat().st_size == size and hashlib.sha256(p.read_bytes()).hexdigest() == digest
    if ok(dest):
        return dest
    if offline:
        raise SystemExit('Missing or damaged cache entry for '+name+' '+version)
    if not re.fullmatch(r'pool/main/[\w.+~/-]+', path) or '..' in path:
        raise ValueError(path)
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
        tmp=Path(f.name)
    try:
        sources = (ARCHIVE, 'https://ftp.debian.org/debian/',
                     'https://snapshot.debian.org/archive/debian/20260715T000000Z/')
        if name in ('krill','routinator'):
            sources=('https://packages.nlnetlabs.nl/linux/debian/',)
        for host in sources:
            rc=subprocess.call(['curl','-q','--proto','=https','--proto-redir','=https',
                                '--max-filesize',str(size),'--max-time','180','--retry','2','-fLsS',host+path,'-o',str(tmp)])
            if rc==0 and ok(tmp):
                tmp.replace(dest)
                return dest
        raise RuntimeError(f'No verified copy of {name} {version} available')
    finally:
        tmp.unlink(missing_ok=True)

def deb_tar(path):
    with path.open('rb') as deb:
        if deb.read(8)!=b'!<arch>\n':
            raise ValueError('Invalid Debian package')
        while head:=deb.read(60):
            size=int(head[48:58])
            if head.startswith(b'data.tar'):
                return tarfile.open(fileobj=io.BytesIO(deb.read(size)),mode='r|*')
            deb.seek(size+size%2,1)
    raise ValueError('Missing data member')

class Archive:
    """Small newc writer. Retains modes, symlinks, directory order and alignment."""
    def __init__(self):
        self.items={}
    def add(self,path,data=b'',mode=stat.S_IFREG|0o644):
        path=path.lstrip('/')
        if not path or path=='.': return
        if '..' in path.split('/') or '\0' in path: raise ValueError(path)
        root=path.rpartition('/')[0]
        if root and root not in self.items:self.add(root,mode=stat.S_IFDIR|0o755)
        self.items[path]=(mode,data.encode() if isinstance(data,str) else data)
    def link(self,path,dest):
        self.add(path,dest,stat.S_IFLNK|0o777)
    def output(self,p):
        with p.open('wb') as f:
            entries=[(k,*v)for k,v in sorted(self.items.items())]
            for i,(name,mode,data) in enumerate(entries+[('TRAILER!!!',0,b'')],1):
                name=name.encode()+b'\0'
                header=[i,mode,0,0,2 if stat.S_ISDIR(mode)else 1,0,len(data),0,0,0,0,len(name),0]
                f.write(b'070701'+b''.join(('%08x'%q).encode() for q in header))
                f.write(name)
                f.write(b'\0'*(-f.tell()%4))
                f.write(data)
                f.write(b'\0'*(-f.tell()%4))
            f.write(b'\0'*(-f.tell()%512))

def base_image(cache,packages):
    key=hashlib.sha256(LOCK.read_bytes()+Path(__file__).read_bytes().split(b'\ndef boot(')[0]).hexdigest()[:14]
    kernel,initrd=cache/('linux-'+key),cache/('root-'+key+'.cpio')
    # A previous boot image in the package cache is never trusted.
    a=Archive()
    modules={}
    for name,p in packages.items():
        with deb_tar(p) as tar:
            for t in tar:
                f=t.name.removeprefix('./')
                if t.isdir() or f.startswith(('usr/share/doc/','usr/share/man/','usr/share/locale/','etc/init.d/')):
                    continue
                if name=='qemu-user-static' and f!='usr/bin/qemu-x86_64-static':continue
                if name.startswith('amd64-'):
                    if not f.startswith(('lib/','lib64/','usr/lib/')):continue
                    f='x86/'+f
                if name.startswith('linux-image-'):
                    if f.startswith('boot/vmlinuz-'):
                        code=tar.extractfile(t).read()
                        kernel.write_bytes(gzip.decompress(code) if code[:2]==b'\x1f\x8b' else code)
                    elif f.endswith('.ko'):
                        modules[Path(f).stem.replace('-','_')]=tar.extractfile(t).read()
                    continue
                if t.issym():a.link(f,t.linkname)
                elif t.isfile():a.add(f,tar.extractfile(t).read(),stat.S_IFREG|(t.mode&0o777))
                elif t.islnk() and t.linkname.removeprefix('./') in a.items:
                    a.items[f]=a.items[t.linkname.removeprefix('./')]
    order=[]
    def include(mod):
        if mod in order or mod not in modules:return
        src=modules[mod]
        match=re.search(rb'\0depends=([^\0]*)',src)
        if match:
            for dep in match[1].decode().split(','):include(dep.replace('-','_'))
        a.add('/modules/'+mod+'.ko',src)
        order.append(mod)
    for m in ['crc32c_generic','veth','bridge','8021q','vrf','tcp_diag','unix_diag','mpls_router',
              'mpls_iptunnel','ip_tables','nf_tables','nft_counter','sch_netem','ipv6','af_packet']:
        include(m)
    if not {'veth','bridge'}<=set(order):raise RuntimeError('Required kernel modules missing')
    a.add('/load-modules','\n'.join('insmod /modules/'+m+'.ko || exit 1' for m in order)+'\n')
    for path in 'proc sys dev root run tmp var/tmp etc/netns var/log var/cache/bind var/lib/unbound'.split():
        a.add(path,mode=stat.S_IFDIR|(0o1777 if path in ['tmp','var/tmp'] else 0o755))
    # Debian's amd64 Krill runs under user-mode emulation inside this guest.
    a.link('x86/lib64/ld-linux-x86-64.so.2','../lib/x86_64-linux-gnu/ld-linux-x86-64.so.2')
    a.link('/var/run','/run')
    for bb in BB:a.link('bin/'+bb,'busybox')
    a.link('usr/bin/python3','python3.11')
    a.link('usr/bin/traceroute','traceroute.db')
    a.add('/etc/passwd',''.join(f'{u}:x:{n}:{n}:{u}:/tmp:/bin/sh\n'for u,n in USERS.items()))
    a.add('/etc/group',''.join(f'{u}:x:{n}:\n'for u,n in USERS.items())+'frrvty:x:105:frr\nnogroup:x:65533:\n')
    a.add('/etc/hosts','127.0.0.1 localhost\n::1 localhost ip6-localhost\n')
    a.add('/etc/nsswitch.conf','hosts: files dns\ngroup: files\npasswd: files\n')
    a.add('/etc/resolv.conf','')
    a.add('/etc/hostname','atlas\n')
    # Only the guest's root user may inspect FRR over the local VTY sockets.
    a.add('/etc/pam.d/frr','auth required pam_rootok.so\naccount required pam_succeed_if.so uid = 0\n')
    a.add('/etc/frr/vtysh.conf','service integrated-vtysh-config\n')
    if not kernel.exists():raise RuntimeError('Missing kernel')
    tmp=initrd.with_suffix('.tmp')
    a.output(tmp)
    tmp.replace(initrd)
    return kernel,initrd

def boot(cache,packages,mode,allow_extra,timeout,accel):
    if allow_extra and mode!='ipv6':
        raise ValueError('--diagnose applies only to ipv6')
    if not shutil.which('qemu-system-aarch64'):
        raise SystemExit('Install qemu-system-aarch64 to run the diskless exercise.')
    print('Host',platform.system(),platform.machine(),sys.version.split()[0],accel,
          subprocess.check_output(['qemu-system-aarch64','--version'],text=True).splitlines()[0],flush=True)
    a=Archive()
    # No generic login stack or password database is installed on the guest.
    a.add('/etc/pam.d/other',''.join(k+' required pam_deny.so\n' for k in ('auth','account','session','password')))
    lab=ROOT.parent/'lab' if mode=='ipv4' else ROOT
    if not (lab/('lab.py' if mode=='ipv4' else 'metro.py')).is_file():
        raise SystemExit('Exercise files missing in '+str(lab))
    if mode=='ipv4':
        inputs=['lab.py','client.py','east.conf','host.conf','reg.conf','up.conf','west.conf','zebra.conf']
    else:
        inputs=['metro.py','services.py','capture.py','trials.py','authority.py','design_v6.py',
                'krill.conf.in','named.conf.in','unbound.conf.in','zebra.conf','roas.txt','topology.json',
                *('frr/'+r+'-bgpd.conf' for r in 'abcdxy'),*('frr/'+r+'-isisd.conf' for r in 'abcd')]
    manifest={}
    for rel in inputs:
        f=lab/rel
        if not f.is_file() or f.is_symlink() or f.resolve()!=f or f.stat().st_size>5000000:
            raise ValueError('Missing or unsafe exercise input '+rel)
        data=f.read_bytes()
        manifest[rel]=hashlib.sha256(data).hexdigest()
        a.add('exercise/'+rel,data)
    for f in [LOCK,Path(__file__)]:
        manifest[f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
    print('MANIFEST',json.dumps(manifest,sort_keys=True,separators=(',',':')),flush=True)
    task={'ipv4':'python3 -I -u lab.py run','ipv6':'python3 -I -u metro.py run',
          'smoke':'python3 -I -u -c "import ssl,ipaddress,socket,subprocess,hashlib,struct,statistics,concurrent.futures"; for i in /usr/lib/frr/bgpd /usr/lib/frr/zebra /usr/lib/frr/isisd; do $i --version || exit 2; done; /bin/ip -V && named -v && dig -v && unbound -V && openssl version && iperf3 -v && tcpdump --version && routinator --version && qemu-x86_64-static -L /x86 /usr/bin/krill --version && qemu-x86_64-static -L /x86 /usr/bin/krillc --version'}[mode]
    if allow_extra:task+=' --diagnose'
    a.add('init','''#!/bin/sh
export PATH=/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
mount -t proc proc /proc
mount -t sysfs sys /sys
mount -t devtmpfs devtmpfs /dev
exec </dev/console >/dev/console 2>&1
mkdir -p /dev/pts /dev/shm /run/frr
mount -t devpts devpts /dev/pts
mount -t tmpfs tmpfs /run
mkdir -p /run/frr /run/krill
hostname atlas
echo '=== Atlas guest start ==='
(
set -e
sh /load-modules
cd /exercise
/bin/ip -brief link
'''+task+'''
)
rc=$?
/bin/ip -brief link
if test -n "$(/bin/ip netns list)"; then /bin/ip netns list; rc=3; fi
echo "=== Atlas guest exit $rc ==="
sync
poweroff -f
''',stat.S_IFREG|0o755)
    with tempfile.TemporaryDirectory(dir=cache)as d:
        kernel,root=base_image(Path(d),packages)
        path=Path(d)/'guest.cpio'
        extra=Path(d)/'scenario.cpio'
        a.output(extra)
        with path.open('wb')as out:
            for f in (root,extra):
                with f.open('rb')as a:shutil.copyfileobj(a,out)
        for label,f in [('Linux',kernel),('Initramfs',path)]:
            print(label,'SHA-256',hashlib.sha256(f.read_bytes()).hexdigest(),flush=True)
        cmd=['qemu-system-aarch64','-machine','virt','-accel',accel,
             '-cpu','host' if accel in ['hvf','kvm']else 'max','-m','2048','-smp','2',
             '-nic','none','-nodefaults','-display','none','-monitor','none',
             '-no-reboot','-serial','stdio','-kernel',str(kernel),'-initrd',str(path),
             '-append','console=ttyAMA0 rdinit=/init quiet panic=1 random.trust_cpu=on']
        proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        timer=threading.Timer(timeout,proc.kill)
        timer.start()
        passed=False
        try:
            for line in proc.stdout:
                s=line.decode(errors='replace').rstrip()
                print(s,flush=True)
                passed|=s=='=== Atlas guest exit 0 ==='
            rc=proc.wait()
        finally:
            timer.cancel()
            if proc.poll() is None:proc.kill();proc.wait()
        if rc!=0 or not passed:raise SystemExit('The guest failed or timed out')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['fetch','smoke','ipv4','ipv6'])
    parser.add_argument('--cache',type=Path,default=Path.home()/'.cache/internet-atlas/bookworm-arm64')
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--diagnose',action='store_true')
    parser.add_argument('--timeout',type=int,default=900)
    default='hvf' if sys.platform=='darwin' and platform.machine()=='arm64' else 'tcg'
    parser.add_argument('--accel',choices=('hvf','kvm','tcg'),default=default)
    args=parser.parse_args()
    if args.timeout<1:parser.error('Choose a positive timeout.')
    args.cache=args.cache.expanduser().resolve()
    args.cache.mkdir(mode=0o700,parents=True,exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(5)as pool:
        packages=dict(zip(PACKAGES,pool.map(lambda name:get_package(name,args.cache,args.offline),PACKAGES)))
    print('Verified',len(packages),'package files against packages.json',flush=True)
    if args.mode!='fetch':
        boot(args.cache,packages,args.mode,args.diagnose,args.timeout,args.accel)
