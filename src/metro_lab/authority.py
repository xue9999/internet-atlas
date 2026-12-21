"""Generate disposable trust material inside the isolated management namespace."""
import json
import os
from pathlib import Path
import secrets
import ssl
import subprocess as sp
import sys
import time
import urllib.request

X86 = ['/usr/bin/qemu-x86_64-static', '-L', '/x86']
ROOT = Path(__file__).resolve().parent

def run(*a,timeout=40,**kwargs):
    r=sp.run(a,stdout=sp.PIPE,stderr=sp.PIPE,timeout=timeout,text=True,**kwargs)
    if r.returncode:
        raise RuntimeError(f'{a[0]} failed: {r.stdout[-800:]} {r.stderr[-1200:]}')
    return r.stdout

def issue(base):
    """The test CA stays in the guest. The trust store on the host is untouched."""
    run('openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1',
        '-noenc','-days','2','-keyout',base/'ca.key','-out',base/'ca.crt',
        '-subj','/CN=Metro isolated exercise CA','-addext','basicConstraints=critical,CA:TRUE',
        '-addext','keyUsage=critical,keyCertSign,cRLSign')
    for folder,name,alt in [('ssl','rpki.metro.test','DNS:rpki.metro.test,DNS:localhost,IP:127.0.0.1'),
                            ('c','www.metro.test','DNS:www.metro.test'),
                            ('d','www.metro.test','DNS:www.metro.test')]:
        p=base/folder
        p.mkdir(exist_ok=True)
        run('openssl','req','-new','-newkey','rsa:2048','-noenc','-subj','/CN='+name,
            '-keyout',p/'key.pem','-out',p/'cert.csr')
        (p/'ext').write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName='+alt+'\n')
        run('openssl','x509','-req','-in',p/'cert.csr','-CA',base/'ca.crt','-CAkey',base/'ca.key',
            '-CAcreateserial','-out',p/'cert.pem','-days','1','-extfile',p/'ext')
        run('openssl','verify','-verify_hostname',name,'-CAfile',base/'ca.crt',p/'cert.pem')

def prepare(base,procs,verbose=False):
    issue(base)
    data=base/'krill'
    data.mkdir()
    token=secrets.token_urlsafe(34)
    env=dict(os.environ,KRILL_ADMIN_TOKEN=token,KRILL_CLI_TOKEN=token,
             KRILL_CLI_SERVER='https://127.0.0.1:3000/',SSL_CERT_FILE=str(base/'ca.crt'),
             HOME=str(base))
    (base/'krill.conf').write_text((ROOT/'krill.conf.in').read_text().replace('@DIR@',str(base)))
    krill=sp.Popen([*X86,'/usr/bin/krill','-c',base/'krill.conf'],env=env)
    procs.append(krill)
    def cli(*a):
        return run(*X86,'/usr/bin/krillc',*a,env=env)
    ctx=ssl.create_default_context(cafile=str(base/'ca.crt'))
    def local(suffix):
        with urllib.request.urlopen('https://rpki.metro.test:3000/'+suffix,context=ctx,timeout=4)as r:
            return r.read()
    end=time.monotonic()+70
    while True:
        if krill.poll() is not None:raise RuntimeError('Private Krill testbed exited')
        try:
            tal=local('ta/ta.tal')
            if verbose:print('Locator',tal[:110],flush=True)
            if b'rsync://' in tal and b'https://' in tal:break
        except OSError as err:
            if verbose:print(err,flush=True)
            if time.monotonic()>=end:raise
        if time.monotonic()>=end:raise RuntimeError('Missing private trust anchor')
        time.sleep(.5)
    (base/'tal').mkdir()
    (base/'tal'/'metro.tal').write_bytes(tal)
    if verbose:
        print('Krill ready',cli('list'),flush=True)
    cli('roas','update','--ca','testbed','--delta',str(ROOT/'roas.txt'))
    print('Krill accepted four exact IPv6 authorisations',flush=True)
    for i in [10,11]:
        repo=base/('cache'+str(i))
        repo.mkdir()
        opts=['routinator','--no-rir-tals','--extra-tals-dir',base/'tal','--disable-rsync','--allow-dubious-hosts',
              '--rrdp-root-cert',base/'ca.crt','--repository-dir',repo,'--stale','reject']
        end=time.monotonic()+60
        while True:
            out=run(*opts,'vrps','--format','json',env=env)
            if verbose:print('Validator',i,out[:600],flush=True)
            data=json.loads(out)
            if len(data.get('roas',[]))==4:break
            if time.monotonic()>end:raise RuntimeError('Failed to validate exercise ROAs')
            time.sleep(2)
        (base/('vrps'+str(i)+'.json')).write_text(out)
        proc=sp.Popen([*opts,'server','--retry','5','--refresh','30','--rtr','192.0.2.'+str(i)+':3323'],env=env)
        procs.append(proc)
    print('Both validators processed the private RRDP repository',flush=True)

if __name__=='__main__':
    active=[]
    try:
        prepare(Path(sys.argv[1]),active,'--diagnose' in sys.argv)
        base=Path(sys.argv[1])
        (base/'ready').touch()
        while all(p.poll()is None for p in active):
            for i in [10,11]:
                cmd=base/('recycle'+str(i))
                if not cmd.exists():continue
                cmd.unlink()
                pos=i-9
                process=active[pos]
                process.terminate()
                process.wait(timeout=10)
                (base/('offline'+str(i))).touch()
                while not (base/('restart'+str(i))).exists():time.sleep(.08)
                active[pos]=sp.Popen(process.args,env=dict(os.environ,HOME=str(base)))
                (base/('offline'+str(i))).unlink()
            time.sleep(.15)
        raise RuntimeError('Management service stopped')
    finally:
        for p in active:p.terminate()
