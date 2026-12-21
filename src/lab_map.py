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
