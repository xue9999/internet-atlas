"""Expose the actual v4 exercise and distinguish management, BGP and payload."""
def ipv4(s):
    for n in s['nodes']:
        n[6]='observed'
    # Each session and its underlying virtual cable have different roles.
    links={
        ('reg','west'):('Regional link','Traffic between the client and server crosses this access link in all three stages. The regional router sends packets for the server to west at 198.51.100.2.'),
        ('west','east'):('Internal IP','During the cut, west forwards packets to east at 198.51.100.6. Replies cross the same internal link via 198.51.100.5.'),
        ('east','up'):('Uplink','The alternate path leaves AS65020 through east at 198.51.100.9 and enters the transit network at 198.51.100.10.'),
        ('up','host'):('Transit IP','During the cut, the transit router forwards requests to the hosting router at 198.51.100.14. Server replies return through the transit router at 198.51.100.13.')
    }
    control=[]
    for e in s['edges']:
        a,b=e[0][4:],e[1][4:]
        e[3]='observed'
        attr=dict(id='v4.ip.'+a+'.'+b,capture='ipv4',scope='Isolated IPv4 guest · virtual links')
        e.append(attr)
        if (a,b)in links:
            control.append([*e[:2],'control','observed',e[4],e[5],['lab_frr',305],dict(id='v4.bgp.'+a+'.'+b,both=True,capture='ipv4',scope='Isolated IPv4 guest · selected BGP path')])
            e[4],e[5]=links[a,b]
    control.append(['lab_west','lab_host','control','observed','IX eBGP','Bilateral eBGP between 198.51.100.17 and 198.51.100.18 across the unnumbered exchange bridge. Direct paths return after the west-facing port is restored. The exchange has no ASN in this topology.',['lab_frr',305,'lab_veth'],dict(id='v4.bgp.west.host',both=True,capture='ipv4',scope='Isolated IPv4 guest · direct peering')])
    s['edges']+=control
    def hints(seq,k):
        v=seq.split()
        return {i:e[7]['id']for i,(a,b)in enumerate(zip(v,v[1:]))for e in s['edges']if {a,b}==set(e[:2])and e[2]==k}
    for trip in s['routes']:trip.append(dict(via=hints(trip[1],'data')))
    for name,p,note in [
        ('Lab · learn the direct route','lab_host lab_west lab_reg','The hosting prefix 203.0.113.0/24 is advertised across the IX fabric. The regional router selected AS_PATH 65020 65040. The bridge does not add an IP hop.'),
        ('Lab · learn the alternate route','lab_host lab_up lab_east lab_west lab_reg','With the direct port disabled, west receives the alternative over iBGP from east. The regional router selected 65020 65030 65040. No AS number is added when east sends the route to west.')]:
        s['routes'].append([name,p,note,dict(via=hints(p,'control'))])
