#!/usr/bin/env python3
"""A miniature IPv4 Internet on an isolated Debian 12 guest. See README.md."""
from pathlib import Path
import ipaddress, json, os, shutil, signal, subprocess, sys, tempfile, time

HERE = Path(__file__).resolve().parent
FRR = Path("/usr/lib/frr")
ASN = {"reg":65010,"west":65020,"east":65020,"up":65030,"host":65040}
CLIENT = "192.0.2.0/24"
SERVER = "203.0.113.0/24"
HOST = "203.0.113.10"
# Each link creates a veth pair. Only the two IX bridge ports are unnumbered.
LINKS = [
 ("pc","lan","192.0.2.10/24","reg","lan","192.0.2.1/24"),
 ("reg","w","198.51.100.1/30","west","r","198.51.100.2/30"),
 ("west","e","198.51.100.5/30","east","w","198.51.100.6/30"),
 ("east","u","198.51.100.9/30","up","e","198.51.100.10/30"),
 ("up","h","198.51.100.13/30","host","u","198.51.100.14/30"),
 ("host","lan","203.0.113.1/24","srv","lan","203.0.113.10/24"),
 ("west","ixp","198.51.100.17/30","ix","w",None),
 ("host","ixp","198.51.100.18/30","ix","h",None),
]
# Pair order goes from client to server. Only adjacent /24s are ever exported.
SESSIONS = [(a, ip.split("/")[0], b, peer.split("/")[0])
            for a,_,ip,b,_,peer in LINKS if a in ASN and b in ASN]
SESSIONS.append(("west","198.51.100.17","host","198.51.100.18"))

def generate():
    addrs = [ipaddress.ip_interface(i) for a,b,c,d,e,f in LINKS for i in [c,f] if i]
    assert len({i.ip for i in addrs}) == len(addrs)
    assert len({(n,p) for a,b,c,d,e,f in LINKS for n,p in [(a,b),(d,e)]}) == 2*len(LINKS)
    for a,ip,b,peer in SESSIONS:
        assert any(str(i.ip)==ip and ipaddress.ip_address(peer) in i.network for i in addrs)
    configs = {"zebra.conf":"! Interfaces managed via iproute2.\n"}
    for index,(node,asn) in enumerate(ASN.items(),1):
        lines = [f"hostname {node}",f"ip prefix-list CLIENT permit {CLIENT}",
                 f"ip prefix-list SERVER permit {SERVER}",
                 f"router bgp {asn}",f" bgp router-id 198.51.100.{100+index}",
                 " bgp ebgp-requires-policy"," bgp network import-check",
                 " timers bgp 2 6"]
        af = [" address-family ipv4 unicast"]
        if node in ("reg","host"):
            af.append("  network "+(CLIENT if node=="reg" else SERVER))
        for a,ip,b,peer in SESSIONS:
            if node not in (a,b):
                continue
            left = node==a
            x,other = (peer,b) if left else (ip,a)
            lines.extend([f" neighbor {x} remote-as {ASN[other]}",
                          f" neighbor {x} timers connect 3"])
            af += [f"  neighbor {x} activate",
                   f"  neighbor {x} prefix-list {'SERVER' if left else 'CLIENT'} in",
                   f"  neighbor {x} prefix-list {'CLIENT' if left else 'SERVER'} out"]
            if ASN[other]==asn:
                af.append(f"  neighbor {x} next-hop-self")
        configs[node+".conf"] = "\n".join(lines+af+[" exit-address-family","exit",""])
    return configs

def cmd(*args, check=True):
    return subprocess.run(args, text=True, stdout=subprocess.PIPE,
                          check=check, timeout=20).stdout.strip()

def exercise(hold):
    if sys.platform!="linux" or os.getuid()!=0:
        raise SystemExit("Use the designated offline Debian guest as root.")
    for name in ("ip","dnsmasq","ping","traceroute","vtysh"):
        if not shutil.which(name):
            raise SystemExit("Missing command "+name)
    if {r["ifname"] for r in json.loads(cmd("ip","-j","link"))}!={"lo"}:
        raise SystemExit("Run in a fresh guest without any NICs. Only lo should exist.")
    if "version 8.4." not in cmd(FRR/"bgpd","--version"):
        raise SystemExit("This build targets the Debian 12 FRR 8.4 series.")
    procs,owned = [],[]
    namespaces = {n:"atlas-"+n for n in [*ASN,"pc","srv","ix"]}
    if any((Path("/run/netns")/n).exists() for n in namespaces.values()):
        raise SystemExit("A namespace named atlas-* from this design already exists. Stopping.")
    def inside(n,*args):
        return ("ip","netns","exec",namespaces[n],*args)
    def ip(n,*args):
        return cmd("ip","-n",namespaces[n],*args)
    def start(n,*args):
        procs.append(subprocess.Popen(inside(n,*args),cwd="/"))
    def wait(test,message):
        until=time.monotonic()+70
        while time.monotonic()<until:
            for proc in procs:
                if proc.poll() is not None:
                    raise RuntimeError(f"Child exited early: {proc.args}")
            if test():
                return
            time.sleep(.5)
        for node in ASN:
            print(node,ip(node,"route"))
        raise RuntimeError("Timed out waiting for "+message)
    def check_phase(label,west_gw,host_gw,transit=False):
        print("\n"+label,flush=True)
        def ready():
            for n,p,g in [("west",SERVER,west_gw),("host",CLIENT,host_gw),
                          ("reg",SERVER,"198.51.100.2"),("east",CLIENT,"198.51.100.5"),
                          ("up",SERVER,"198.51.100.14"),("up",CLIENT,"198.51.100.9")]:
                r=json.loads(ip(n,"-j","route","show",p))
                if not any(row.get("gateway")==g and row.get("protocol") in ["bgp",186] for row in r):
                    return False
            return subprocess.run(inside("pc","ping","-n","-c","1","-W","1",HOST),
                                  stdout=subprocess.DEVNULL,timeout=5).returncode==0
        wait(ready,"BGP convergence and end-to-end ping")
        expected = "65020 65030 65040" if transit else "65020 65040"
        def learned():
            response = cmd(*inside("reg","vtysh","--vty_socket",base/"reg",
                            "-d","bgpd","-c","show bgp ipv4 unicast "+SERVER+" json"))
            if not response.startswith("{"):
                raise RuntimeError(f"Unexpected vtysh response: {response[:180]}")
            return any(p.get("aspath",{}).get("string")==expected and
                       p.get("bestpath",{}).get("overall")
                       for p in json.loads(response).get("paths",[]))
        wait(learned,"regional AS path "+expected)
        print("reg selected AS_PATH",expected)
        for n,p in [("west",SERVER),("host",CLIENT)]:
            print(n,ip(n,"route","show",p))
        trace=cmd(*inside("pc","traceroute","-n","-I","-q","1","-m","9","-w","1",HOST))
        print(trace)
        hops=[line.split()[1] for line in trace.splitlines() if line.split() and line.split()[0].isdigit()]
        mid=["198.51.100.6","198.51.100.10","198.51.100.14"] if transit else ["198.51.100.18"]
        if hops!=["192.0.2.1","198.51.100.2",*mid,HOST]:
            raise RuntimeError("Unexpected hop sequence")
        print(cmd(*inside("pc",sys.executable,"-I",str(HERE/"client.py"))))
    with tempfile.TemporaryDirectory(prefix="atlas-",dir="/run") as temp:
        base=Path(temp)
        base.chmod(0o711)
        try:
            for n,ns in namespaces.items():
                cmd("ip","netns","add",ns)
                owned.append(ns)
                ip(n,"link","set","lo","up")
                if n in ASN:
                    cmd(*inside(n,sys.executable,"-I","-c",
                         "open('/proc/sys/net/ipv4/ip_forward','w').write('1')"))
            ip("ix","link","add","fabric","type","bridge","stp_state","0")
            ip("ix","link","set","fabric","up")
            for a,p,x,b,q,y in LINKS:
                ip(a,"link","add","name",p,"type","veth","peer","name",q,"netns",namespaces[b])
                for n,i,address in [(a,p,x),(b,q,y)]:
                    if address:
                        ip(n,"addr","add",address,"dev",i)
                    else:
                        ip(n,"link","set","dev",i,"master","fabric")
                    ip(n,"link","set","dev",i,"up")
            for n,g in [("pc","192.0.2.1"),("srv","203.0.113.1")]:
                ip(n,"route","add","default","via",g)
            for n in ASN:
                d=base/n
                d.mkdir(mode=0o750)
                shutil.chown(d,user="frr",group="frr")
                for daemon,config in [("zebra","zebra.conf"),("bgpd",n+".conf")]:
                    cfg=d/config
                    shutil.copyfile(HERE/config,cfg)
                    cfg.chmod(0o644)
                    argv=[FRR/daemon,"-f",cfg,"-i",d/(daemon+".pid"),"-z",d/"zserv.api",
                          "--vty_socket",d,"-P","0"]
                    cmd(*inside(n,*argv,"-C"))
                    start(n,*argv)
                    if daemon=="zebra":
                        wait(lambda:(d/"zserv.api").is_socket(),"zebra")
            web=base/"www"
            web.mkdir()
            web.chmod(0o755)
            (web/"index.html").write_text("Internet Atlas online\n")
            (web/"index.html").chmod(0o644)
            start("srv","dnsmasq","--keep-in-foreground","--conf-file=",
                  "--no-resolv","--no-hosts","--bind-interfaces","--listen-address="+HOST,
                  "--host-record=www.atlas.test,"+HOST,"--pid-file="+str(base/"dnsmasq.pid"))
            start("srv",sys.executable,"-I","-m","http.server","8080","--bind",HOST,
                  "--directory",str(web))
            check_phase("1. Direct peering","198.51.100.18","198.51.100.17")
            ip("west","link","set","ixp","down")
            check_phase("2. Peering link down, transit active","198.51.100.6","198.51.100.13",True)
            ip("west","link","set","ixp","up")
            check_phase("3. Peering restored","198.51.100.18","198.51.100.17")
            print("PASS  All three paths verified",flush=True)
            if hold:
                input("Press Enter for cleanup. ")
        finally:
            signal.signal(signal.SIGINT,signal.SIG_IGN)
            signal.signal(signal.SIGTERM,signal.SIG_IGN)
            for proc in reversed(procs):
                if proc.poll() is None:
                    proc.terminate()
            for proc in procs:
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            for ns in reversed(owned):
                cmd("ip","netns","delete",ns)
            print("Removed lab namespaces and stopped children.")

def terminate(signum,frame):
    raise SystemExit(128+signum)

if __name__=="__main__":
    if sys.argv[1:] not in (["generate"],["check"],["run"],["run","--hold"]):
        raise SystemExit("lab.py generate | check | run [--hold]")
    for name,data in generate().items():
        if sys.argv[1]=="generate":
            (HERE/name).write_text(data)
        elif (HERE/name).read_text()!=data:
            raise SystemExit(name+" does not match the design. Verify the file.")
    print("Configuration manifest consistent.")
    if sys.argv[1]=="run":
        signal.signal(signal.SIGTERM,terminate)
        exercise("--hold" in sys.argv)
