"""Reconstruct the served HTTPS flows on the lab's own virtual links.

Only the first 74 bytes of a frame are collected. This is the Ethernet,
IPv6 and fixed TCP header of our untagged, extension-header-free exercise.
All temporary files remain inside the diskless exercise guest.
"""
from ipaddress import ip_address
import re
import signal
import struct
import subprocess as sp
import time
from design_v6 import WIRES,SERVER,CLIENTS,BACKENDS

def frames(path):
    with path.open('rb') as f:
        header=f.read(24)
        if len(header)!=24 or header[:4]!=bytes.fromhex('d4c3b2a1') or struct.unpack('<I',header[-4:])[0]!=1:
            raise ValueError('Expected Ethernet pcap on lab link')
        while True:
            h=f.read(16)
            if not h:break
            seconds,usec,n,size=struct.unpack('<4I',h)
            frame=f.read(n)
            if n!=74 or len(frame)!=74 or frame[12:14]!=bytes.fromhex('86dd') or frame[20]!=6:
                raise ValueError(f'Unexpected exercise frame on {path}')
            src=str(ip_address(frame[22:38]))
            dst=str(ip_address(frame[38:54]))
            srcport,dstport=struct.unpack('!HH',frame[54:58])
            yield src,srcport,dst,dstport,frame[67],size,frame[21]

def trace(env,failed,clients):
    monitors={}
    folder=env.base/'pcap'
    folder.mkdir(exist_ok=True)
    try:
        for k,(a,p,x,b,q,y)in WIRES.items():
            if k in failed:continue
            log=folder/(k+'.log')
            out=folder/(k+'.pcap')
            cmd=env.wrap(a,'tcpdump','--immediate-mode','-p','-Z','root','-s','74','-U','-n','-i',p,'-w',out,
                         'ip6 and tcp port 443')
            with log.open('wb') as f:
                monitors[k]=sp.Popen(cmd,stdout=f,stderr=f)
        for k,p in monitors.items():
            def listening():
                log=(folder/(k+'.log')).read_text()
                if p.poll()is not None:raise RuntimeError('tcpdump '+k+' '+log)
                return 'listening on'in log
            env.wait(listening,'local header capture on '+k,8,.03)
        results=clients(env)
        time.sleep(.25)
    finally:
        for p in monitors.values():p.send_signal(signal.SIGINT)
        for p in monitors.values():p.wait(timeout=5)
    names={addr:k for k,addr in SERVER.items()}
    captured={}
    for k in monitors:
        log=(folder/(k+'.log')).read_text()
        if env.diag and k in ['host-a','7']:print('Capture',k,log[-192:])
        if not re.search(r'^0 packets dropped by kernel$',log,re.M) or monitors[k].returncode:raise RuntimeError(log)
        for src,sp0,dst,dp,flags,size,ttl in frames(folder/(k+'.pcap')):
            if not flags&2:continue
            a,b=names[src],names[dst]
            if ((a in CLIENTS and b in BACKENDS and dp==443 and flags&16==0)
                  or (a in BACKENDS and b in CLIENTS and sp0==443 and flags&16)):
                port=sp0 if dp==443 else dp
                captured.setdefault(a+b,{}).setdefault(k,set()).add((ttl,port))
    directions={}
    for src in CLIENTS:
        for dst in BACKENDS:
            ports=set()
            for a,b in [(src,dst),(dst,src)]:
                wires=captured[a+b]
                if not all(len(v)==1 for v in wires.values()):raise RuntimeError(wires)
                entries=sorted([(next(iter(v))[0],k)for k,v in wires.items()],reverse=True)
                ports.update(next(iter(v))[1]for v in wires.values())
                limits=[ttl for ttl,k in entries]
                if any(m-n!=1 for m,n in zip(limits,limits[1:])):raise RuntimeError((a,b,limits))
                directions[a+b]=dict(wires=[k for ttl,k in entries],hop_limits=limits,client_port=next(iter(ports)),flags='SYN'if a==src else 'SYN-ACK')
            if len(ports)!=1:raise RuntimeError('SYN and SYN-ACK port mismatch')
    return results,directions
