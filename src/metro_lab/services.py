"""Private DNS hierarchy, DNSSEC validation and TLS client / server fixtures."""
from pathlib import Path
import concurrent.futures
import hashlib
import http.client
import http.server
import ipaddress
import json
import os
import re
import socket
import ssl
import subprocess as sp
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from design_v6 import ROOT,BASE,SERVER,CLIENTS,BACKENDS
from authority import run

NAME='www.metro.test'
BODY=b'Metro IPv6 service verified\n'
LEVELS=[('.','53'),('test.','54'),('metro.test.','55')]

def ns(zone,h):
    return 'ns-'+h+'.'+zone.lstrip('.')

def delegation(zone,suffix):
    return ''.join(f'{zone} 60 IN NS {ns(zone,h)}\n'for h in BACKENDS)+''.join(
        f'{ns(zone,h)} 60 IN AAAA {BASE[h]}{suffix}\n'for h in BACKENDS)

def sign(base):
    """Sign bottom-up with new lab-only combined keys. Keep negative controls."""
    data=base/'zones'
    data.mkdir(mode=0o755)
    child=''
    for zone,suffix in reversed(LEVELS):
        path=data/suffix
        path.mkdir(mode=0o755)
        content=(f'$ORIGIN {zone}\n$TTL 60\n@ IN SOA {ns(zone,"c")} hostmaster.metro.test. ( 1 60 15 3600 10 )\n'
                 +delegation(zone,suffix)+child)
        if suffix=='55':
            content+=''.join('www 0 IN AAAA '+SERVER[h]+'\n'for h in BACKENDS)
            content+='integrity 30 IN AAAA 2001:db8:40:c::beef\n'
        (path/'plain').write_text(content)
        key=run('dnssec-keygen','-q','-a','ECDSAP256SHA256','-f','KSK','-n','ZONE',zone,cwd=path).strip()
        run('dnssec-signzone','-q','-n','1','-S','-z','-o',zone,'-f','signed','plain',cwd=path)
        run('dnssec-verify','-z','-o',zone,'signed',cwd=path)
        child=delegation(zone,suffix)+run('dnssec-dsfromkey','-2',key+'.key',cwd=path)
        if suffix=='53':
            (data/'root.key').write_text((path/(key+'.key')).read_text())
            (data/'root.hints').write_text(delegation(zone,suffix))
        elif suffix=='55':
            # A deliberately inconsistent record in this one private zone must
            # produce SERVFAIL. The valid www RRset stays unchanged.
            signed=(path/'signed').read_text()
            if signed.count('2001:db8:40:c::beef')!=1:raise RuntimeError('Missing DNSSEC control')
            (path/'signed').write_text(signed.replace('2001:db8:40:c::beef','2001:db8:40:c::bad'))
        (path/'signed').chmod(0o644)
    return data

def start(env):
    data=sign(env.base)
    for h in BACKENDS:
        for zone,suffix in LEVELS:
            path=env.base/('bind-'+h+suffix)
            path.mkdir(mode=0o755)
            cfg=(ROOT/'named.conf.in').read_text().replace('@DIR@',str(path)).replace(
                '@ADDR@',BASE[h]+suffix).replace('@ZONE@',zone).replace('@FILE@',str(data/suffix/'signed'))
            (path/'named.conf').write_text(cfg)
            run('named-checkconf',path/'named.conf')
            shutil_owner(path,'bind')
            env.start('h'+h,'named','-g','-c',path/'named.conf','-n','1','-u','bind','-6')
    for h in CLIENTS:
        path=env.base/('unbound-'+h+'.conf')
        path.write_text((ROOT/'unbound.conf.in').read_text().replace('@DIR@',str(data)).replace('@SITE@',h))
        run('unbound-checkconf',path)
        env.start('h'+h,'unbound','-d','-c',path)
    print('Private DNSSEC hierarchy. Six authoritative BIND 9 instances and two validating Unbound instances.',flush=True)

def shutil_owner(path,name):
    import shutil
    shutil.chown(path,user=name,group=name)

def web_start(env):
    for h in BACKENDS:
        env.start('h'+h,sys.executable,'-I','-u',ROOT/'services.py','serve',h,env.trust)
    for h in CLIENTS:
        env.wait(lambda: 'NOERROR' in env.run('h'+h,'dig','@::1',NAME,'AAAA','+dnssec','+time=1','+tries=1',check=False),
                 'DNS response at '+h,25)
        env.run('h'+h,sys.executable,'-I',ROOT/'services.py','negative',env.trust/'ca.crt')
    print('DNSSEC authenticated positive and negative responses. Altered answer and wrong TLS hostname rejected by both clients.',flush=True)

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type','text/plain')
        self.send_header('Content-Length',str(len(BODY)))
        self.send_header('X-Metro-Site',self.server.site)
        self.end_headers()
        self.wfile.write(BODY)

    def log_message(self,*args):pass

class Web(http.server.HTTPServer):
    address_family=socket.AF_INET6
    allow_reuse_address=True

def serve(h,path):
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_3
    ctx.load_cert_chain(path/h/'cert.pem',path/h/'key.pem')
    with Web((SERVER[h],443),Handler)as httpd:
        httpd.site=h
        httpd.socket=ctx.wrap_socket(httpd.socket,server_side=True)
        httpd.serve_forever()

def query(name,status='NOERROR',expect_ad=True):
    out=run('dig','@::1',name+'.','AAAA','+dnssec','+time=2','+tries=1')
    flags=re.search(r'flags: ([^;]+);',out)
    if f'status: {status},'not in out or not flags or (('ad'in flags[1].split())!=expect_ad):
        raise RuntimeError('Unexpected DNS result for '+name+' '+out[:650])
    return [s.split()[-1] for s in out.splitlines()if not s.startswith(';') and len(s.split())>=5 and s.split()[3]=='AAAA']

def connect(h,addr,trust,hostname=NAME):
    ctx=ssl.create_default_context(cafile=str(trust))
    start=time.monotonic()
    with socket.socket(socket.AF_INET6,socket.SOCK_STREAM)as raw:
        raw.settimeout(3)
        raw.connect((addr,443))
        with ctx.wrap_socket(raw,server_hostname=hostname)as tls:
            tls.sendall(f'GET / HTTP/1.1\r\nHost: {NAME}\r\nConnection: close\r\n\r\n'.encode())
            reply=http.client.HTTPResponse(tls)
            reply.begin()
            body=reply.read()
            if reply.status!=200 or body!=BODY or reply.getheader('X-Metro-Site')!=h or tls.version()!='TLSv1.3':
                raise RuntimeError('Unexpected HTTPS response')
            return {'server':h,'address':addr,'tls':tls.version(),'status':reply.status,
                    'sha256':hashlib.sha256(body).hexdigest(),'ms':round((time.monotonic()-start)*1000,2)}

def check(trust,negative=False):
    found=query(NAME)
    addrs={ipaddress.IPv6Address(a)for a in found}
    if addrs!={ipaddress.IPv6Address(SERVER[h])for h in BACKENDS}:raise RuntimeError(found)
    if negative:
        query('missing.metro.test','NXDOMAIN')
        query('integrity.metro.test','SERVFAIL',False)
        try:connect('c',SERVER['c'],trust,'other.metro.test')
        except ssl.SSLCertVerificationError as error:
            if error.verify_code!=62:raise
        else:raise RuntimeError('A mismatching hostname was accepted')
    result=[connect(h,next(a for a in found if ipaddress.IPv6Address(a)==ipaddress.IPv6Address(SERVER[h])),trust)
            for h in BACKENDS]
    print(json.dumps(result))

if __name__=='__main__':
    if sys.argv[1]=='serve':serve(sys.argv[2],Path(sys.argv[3]))
    elif sys.argv[1] in ('check','negative'):check(Path(sys.argv[2]),sys.argv[1]=='negative')
    else:raise SystemExit('Called from metro.py')
