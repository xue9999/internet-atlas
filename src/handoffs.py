"""Cross-region handoffs, one observed AS path at a time."""
from itertools import groupby
from services_map import methods
from evidence import OBS, STATES, reference, record_key, peers

def add(s):
    N,E,C=methods(s)
    def cite(k,org,title,url,note):
        reference(s,k,org,title,url,note)
    cite('handoff_man','ACC Cyfronet AGH','Kraków academic MAN and PIONIER','https://www.cyfronet.pl/en/network/metropolitan-area-network','Operator, links from Kraków and international GÉANT connectivity. Individual Helios login traffic is outside the disclosure.')
    for a,t,d in [(8267,'CYFRONET-AS','The registration names AS8501 in import and export statements.'),(8501,'PIONIER','The registered policy lists AS8267 and AS20965.'),(20965,'GÉANT','The policy pairs AS8501 with AS-PLNET and includes an ESnet AS293 import.'),(35628,'PIONIER-AS-TP','Separate policy identity with a registered import from and export toward AS5617.')]:
        cite('handoff_'+str(a),'RIPE Database',f'AS{a} · {t} policy object','https://rest.db.ripe.net/ripe/aut-num/AS'+str(a)+'.json',d+' Registered intent and measured routing are independent evidence.')
    cite('handoff_ana','GÉANT','Advanced North Atlantic collaboration · 14 March 2024','https://connect.geant.org/2024/03/14/canarie-esnet-geant-and-internet2-unveil-highest-capacity-transoceanic-connectivity-for-research-and-education','Three 400 Gb/s spectrum circuits on AMITIE. ESnet operates two and Internet2 operates one for its community and CANARIE.')
    cite('handoff_dtn','ESnet','DOE data transfer nodes','https://fasterdata.es.net/doe/','Dedicated high-performance data transfer hosts connect local storage at OLCF and other centres to remote resources.')
    cite('handoff_orion','Oak Ridge Leadership Computing Facility','Data storage and transfer · Orion','https://docs.olcf.ornl.gov/data/index.html','OLCF documents that Orion is accessible from data transfer nodes as well as Frontier.')
    cite('handoff_berc','Orange','Bercenay teleport · terrestrial IP backhaul','https://techinsights.orange.com/fr/reseaux/infrastructures-reseaux/bercenay-le-teleport-dorange-fete-ses-40-ans','Orange identifies IP VPN and OTI among the terrestrial networks attached at this teleport. Telesat’s 100G links have their own scope.')
    cite('handoff_nord','Orange','Orange Satellite with Nordnet · mainland France','https://www.orange.com/en/press-release/orange-launches-its-satellite-offer-233795','On 16 November 2023 Orange launched this retail service on Eutelsat KONNECT VHTS in mainland France.')
    cite('handoff_az','SES','SES and Microsoft Azure ExpressRoute','https://www.ses.com/network-and-technology/technology-enablers/azure-expressroute','Private Azure connectivity with GEO or MEO, gateways and the terrestrial IP backbone. No specific Phoenix-to-Warsaw link is stated.')
    cite('handoff_aws','SES','SES and AWS Direct Connect','https://www.ses.com/network-and-technology/technology-enablers/aws-direct-connect','Satellite and terrestrial reach into AWS. Check the actual partner handoff before selecting a cloud region.')
    cite('handoff_oit','Orange Wholesale International','Open Transit · global IP reach','https://wholesale.orange.com/international/en/our-solutions/ip-transit.html','Orange’s international IP transit service uses AS5511. The published commercial footprint and exchange interface list serve different purposes.')
    cite('handoff_ami','Orange Wholesale International','AMITIE in the transatlantic portfolio','https://wholesale.orange.com/international/en/news/amitie-further-enriches-the-transatlantic-axis.html','Two Orange fibre pairs on AMITIE with terrestrial extensions in Europe. The cable is shared by independent customers and services.')
    s['boxes']+=[
        [0,5,6,1,'Research networks   /   campus access, transatlantic circuits and bulk data transfer','group'],
        [0,6,2,1,'Polish research networks   /   BGP with Orange','group'],
        [2,6,2,1,'European transit and peering','group'],
        [4,6,2,1,'Satellite broadband and private cloud access','group']]
    cy='149.156.0.0/16'
    c6='2001:6d8::/32'
    es='134.167.0.0/16'
    dates='19 December 2026 at 08:00 UTC'
    cy_refs=['handoff_8267','handoff_man',record_key(cy),record_key(c6)]
    def f(k,x,y,t,u,icon,d,r,e='fact'):N('hosting_'+k,x,y,t,u,icon,d,r,e)
    f('cy',0,5,'Academic network','Cyfronet · Kraków · AS8267','border','ACC Cyfronet AGH runs Kraków’s academic metropolitan network. Its IPv4 and IPv6 routes reach different sets of neighbouring networks.\n\nFor 149.156.0.0/16, AS8501 appeared immediately before AS8267 in 256 of 350 BGP paths, AS8323 in 92 and AS5617 in two. For 2001:6d8::/32, AS8501 appeared in 214 of 347 paths and AS8323 in 133. The counts reflect BGP announcements at RIS on '+dates+'.',cy_refs,'observed')
    f('pionier',1,5,'Research backbone','PIONIER · Poland · AS8501','core','PIONIER connects the Kraków academic network to other Polish cities and to GÉANT for international access. Kraków has links in multiples of 400 Gb/s toward Warsaw and Katowice and multiples of 100 Gb/s toward Kielce and Rzeszów. A backup path protects international connectivity.\n\nAS8501 exchanges routes with Cyfronet and GÉANT under its registered policy. PIONIER uses a separate AS number, AS35628, for its routing policy with Orange.',['handoff_man','handoff_8501',record_key('212.191.227.0/24')])
    f('geant',2,5,'European backbone','GÉANT · AS20965','core','GÉANT interconnects research and education networks across Europe and reaches research partners overseas. Its AS20965 routing policy includes both PIONIER (AS8501) and ESnet (AS293). The arrows show two announcements arriving at GÉANT, one for a Polish prefix and the other for a US prefix.',['handoff_man','handoff_20965','handoff_ana',record_key('62.40.96.0/19')])
    f('ana',3,5,'Atlantic circuits','ANA · AMITIE','sea','The Advanced North Atlantic collaboration uses three 400 Gb/s spectrum circuits on the AMITIE submarine cable to connect exchange points in the US, UK and France. ESnet operates two circuits and Internet2 operates one. Orange uses separate fibre pairs on the same cable.',['handoff_ana','handoff_ami','fiber_am'])
    f('esnet',4,5,'US research network','ESnet · AS293','core','The Energy Sciences Network connects US Department of Energy research facilities. Two BGP paths for 134.167.0.0/16 show the prefix propagating from ESnet (AS293) to GÉANT (AS20965) on '+dates+'. The physical circuit can vary independently of the AS path.\n\nThis prefix has an RPKI result of NotFound in the comparison. None of the five trust anchors supplied a covering validated ROA payload.',['handoff_ana','handoff_dtn',record_key(es),'handoff_20965','ris_rpki'])
    f('dtn',5,5,'Transfer servers','Oak Ridge · bulk data','hosting','Dedicated data transfer nodes move large files between the Orion parallel file system at Oak Ridge and remote sites. A researcher can stage a dataset on Orion, submit a job through a login host and let Frontier compute nodes process the files. Project permissions control which files the transfer nodes can access.',['handoff_dtn','handoff_orion'])
    f('tp',0,6,'Route via Orange','AS5617 · Cyfronet prefix','tpnet','Cyfronet’s IPv4 prefix 149.156.0.0/16 also reaches AS49544 through Orange. Reading the BGP path 49544 5617 8267 from right to left follows the announcement from its origin.\n\nRRC03 peer 80.249.208.162 and RRC26 peer 185.1.8.59 reported that path on '+dates+'. Both peers belong to AS49544. The direct collector feeds make its relationship with AS5617 uncertain.',[record_key(cy),peers(5617),'stat_asn-neighbours'],'observed')
    f('tpnet',1,6,'Route exchange','PIONIER-AS-TP · AS35628','border','PIONIER uses AS35628 for a separate routing policy with Orange. That policy imports routes from AS5617 and exports the AS35628:AS-TPNET set toward AS5617. AS35628 appears to the right of AS5617 in the neighbour data. An AS can carry another network’s route even when it originates no visible prefix of its own.',['handoff_35628',peers(5617),'stat_asn-neighbours'])
    f('bx1',2,6,'Transit handoff','Orange · BX1 · AS5511','oti','Orange Open Transit (AS5511) has a presence at Equinix BX1 in Bruges near Bordeaux, where terrestrial backhaul also reaches the facility. A tenant can use a wavelength for private transport or add a cross-connect to a separately ordered Internet transit port.',['transit_opdb','fiber_bx1','fiber_am','handoff_oit'])
    f('linx',3,6,'London exchange','LINX LON1 · peering LAN','ix','Orange Open Transit (AS5511) uses 195.66.224.83 and SpaceX (AS14593) uses 195.66.224.70 on the LINX LON1 exchange LAN. Orange also sends BGP updates to RIS from its exchange address. Each member chooses which peers to exchange routes with.',['transit_opdb','sat_as','transit_ris'])
    f('nord',4,6,'Satellite broadband','Orange · Nordnet · France','order','Orange Satellite with Nordnet uses the Eutelsat KONNECT VHTS geostationary satellite for residential access in mainland France. The satellite links the subscriber terminal to a ground gateway. Beyond that point, this example uses Orange Open Transit to provide Internet reachability.',['handoff_nord','sat_nordnet'])
    f('ses',5,6,'Cloud handoff','SES · GEO and MEO access','cloudgw','SES links remote customers to Azure ExpressRoute and AWS Direct Connect. A GEO or MEO satellite carries traffic to a ground gateway. The SES terrestrial network then carries the private connection to the cloud provider’s edge.',['handoff_az','handoff_aws','sat_ses'])
    def fact(a,b,k,t,body,*r):E(a,b,k,t,body,list(r),'fact')
    def prop(a,b,k,t,body,*r):E(a,b,k,t,body,list(r),'example')
    def measured(a,b,t,d,*r):E(a,b,'control',t,d,list(r),'observed')
    def check(prefix,sequence,total):
        paths=[[asn for asn,_ in groupby(OBS['records'][i][1])]for i in STATES[prefix]['records']]
        n=sum(p[-len(sequence):]==sequence for p in paths)
        if n!=total:raise ValueError((prefix,sequence,n,total))
    check(cy,[49544,5617,8267],2)
    check(cy,[8501,8267],256)
    check(cy,[20965,8501,8267],4)
    check(c6,[8501,8267],214)
    check(c6,[20965,8501,8267],4)
    check(es,[20965,293],2)
    fact('hosting_cy','cloud_helios','admin','Cyfronet','Cyfronet operates Kraków’s academic network and the Helios supercomputer. Researchers use Helios login hosts to submit jobs to the cluster.','handoff_man','cloud_helios')
    measured('hosting_cy','hosting_tp','AS8267','Cyfronet originates 149.156.0.0/16. In two BGP paths the suffix 5617 8267 places Orange immediately upstream in the announcement sequence.',record_key(cy),peers(5617))
    measured('hosting_tp','records_i3d','AS5617','The announcement travels from Cyfronet through Orange to AS49544. Both RRC03 and RRC26 saw 49544 5617 8267 from AS49544 itself, which makes the neighbour classification uncertain.',record_key(cy),peers(5617),'stat_asn-neighbours')
    measured('hosting_tpnet','hosting_tp','AS35628','AS35628 exports routes toward Orange under the PIONIER-AS-TP policy. The AS5617 neighbour data includes AS35628 on the origin side of AS5617 across the wider set of prefixes.',peers(5617),'handoff_35628','stat_asn-neighbours')
    measured('hosting_cy','hosting_pionier','AS8501','Cyfronet announces its prefixes to PIONIER. The pair 8501 8267 appears in 256 IPv4 and 214 IPv6 paths, including those learned via GÉANT.',record_key(cy),record_key(c6),'handoff_8267','handoff_8501')
    measured('hosting_pionier','hosting_geant','AS20965','PIONIER passes Cyfronet routes to GÉANT. Four IPv4 and four IPv6 paths end in 20965 8501 8267 after consecutive duplicates are collapsed.',record_key(cy),record_key(c6),'handoff_20965')
    measured('hosting_esnet','hosting_geant','AS293','ESnet advertises 134.167.0.0/16 toward GÉANT. The pair 20965 293 appears in the BGP paths at RRC04 and RRC12.',record_key(es),'handoff_20965')
    fact('hosting_geant','hosting_ana','admin','ANA','GÉANT works with research networks on both sides of the Atlantic to provide high-capacity links through the Advanced North Atlantic collaboration.','handoff_ana')
    fact('hosting_esnet','hosting_ana','physical','2 × 400G','ESnet operates two of the three 400 Gb/s spectrum circuits that the research networks share on AMITIE.','handoff_ana')
    fact('hosting_ana','fiber_amitie','physical','Spectrum','The three 400 Gb/s research circuits use optical spectrum on AMITIE. Each circuit can carry traffic for many IP prefixes.','handoff_ana','fiber_am')
    fact('hosting_esnet','hosting_dtn','admin','DOE centre','Dedicated transfer servers at Oak Ridge move research data between local storage and remote sites over wide-area networks.','handoff_dtn')
    fact('hosting_dtn','cloud_orion','private','Lustre','Oak Ridge transfer nodes mount the Orion Lustre file system. They can read job outputs for export and write incoming datasets for compute jobs.','handoff_orion')
    fact('transit_oti','hosting_bx1','admin','AS5511','Equinix BX1 in Bruges, France, provides an interconnection point for Orange Open Transit (AS5511).','transit_opdb','handoff_oit')
    fact('hosting_bx1','fiber_bx1','admin','Same BX1','Terrestrial backhaul from the AMITIE landing and Orange Open Transit both reach BX1. A tenant can order a cross-connect between their ports.','transit_opdb','fiber_bx1','fiber_am')
    prop('fiber_bx1','hosting_bx1','physical','Client patch','A fibre cross-connect could join the transport handoff to a carrier port at BX1. The transceivers and fibre polarity must match at both ends.','fiber_bx1','transit_opdb','fiber_ipl_offer')
    prop('hosting_bx1','transit_oti','data','IP port','At BX1 a customer router could connect to an Orange Open Transit port and learn Internet routes from AS5511.','transit_opdb','handoff_oit')
    fact('transit_oti','hosting_fr5','admin','AS5511','Orange Open Transit (AS5511) has an interconnection point at Equinix FR5 in Frankfurt.','transit_opdb','hosting_fr')
    fact('transit_oti','hosting_dc2','admin','DC campus','Orange Open Transit has a presence on the Equinix Ashburn campus, which includes DC1–DC15 and DC21–DC22. DC2 is one of the buildings in this group.','transit_opdb','hosting_dc')
    fact('transit_wa','hosting_wa1','admin','Same WA1','Orange Open Transit has a presence at WA1 in Warsaw. The facility also provides access to the Equinix exchange.','transit_opdb',176)
    fact('cloud_wa1','hosting_wa1','admin','Same WA1','At WA1 a tenant can order a cloud circuit and an exchange port separately. Each service has its own VLAN and routing requirements.',176,'cloud_express','hosting_ixmap')
    fact('o_mixix','hosting_plix','data','PLIX','Orange combines routes learned through PLIX in Warsaw with other exchange and transit routes for Internet.optimum.',16,'hosting_plix')
    fact('sat_waw','hosting_plix','data','AS14593','SpaceX (AS14593) connects to Equinix IX in Warsaw. Its peering policies determine which members exchange routes with it.','sat_as','hosting_ixmap')
    fact('sat_london','hosting_linx','data','AS14593','SpaceX (AS14593) uses 195.66.224.70 on the LINX LON1 exchange LAN in London.','sat_as')
    fact('transit_oti_bgp','hosting_linx','data','AS5511','Orange Open Transit uses 195.66.224.83 on LINX LON1. The route collector also receives AS5511 BGP announcements from this interface.','transit_opdb','transit_ris')
    fact('sat_bercenay','transit_oti','data','OTI','A terrestrial link connects the Bercenay teleport to Orange Open Transit. The Telesat gateway has its own backhaul toward Paris.','handoff_berc','handoff_oit')
    fact('hosting_nord','sat_konnect','admin','French offer','Orange Satellite with Nordnet uses the Eutelsat KONNECT VHTS geostationary satellite to reach homes in mainland France.','handoff_nord')
    prop('sat_jupiter','hosting_nord','data','IP handoff','In this example the satellite gateway processes the radio link and hands IP traffic to the retailer’s terrestrial network.','sat_hughes','handoff_nord')
    prop('hosting_nord','transit_oti','data','Transit IP','In this example the retailer buys transit from AS5511 for Internet destinations beyond its own network.','handoff_nord','handoff_oit')
    fact('sat_mpower','hosting_ses','admin','Cloud access','SES combines MEO satellite access with terrestrial backhaul to reach Microsoft Azure through ExpressRoute.','handoff_az','sat_ses')
    prop('sat_phoenix','hosting_ses','private','Private WAN','In the example, a ground gateway in Phoenix passes the maritime customer’s traffic to the private SES network for onward delivery to a cloud connection.','sat_sgs','handoff_az')
    fact('hosting_ses','cloud_express','admin','Azure option','SES provides access to Azure ExpressRoute. The customer chooses a provider handoff and a location for the circuit. Warsaw illustrates one ExpressRoute location independently of the Phoenix example.','handoff_az','cloud_express')
    fact('hosting_ses','cloud_dx','admin','AWS option','SES offers a private path into AWS Direct Connect. The AWS circuit requires its own access location and port. Warsaw illustrates one location in the AWS network.','handoff_aws','cloud_dx')
    other_handoffs(fact,prop)

def other_handoffs(fact,prop):
    fact('dns_uke','mob_perm','admin','UKE permits','UKE authorises radio transmissions at specific sites. A permit identifies the authorised station. An operator must also install and activate the radio equipment to deliver service.','mob_uke','mob_nrperm','mob_lteperm')
    fact('fiber_metro','ix_access','data','Remote VLAN','A Metro Ethernet VLAN extends TPIX access to a remote router. The router then establishes peering sessions over the exchange LAN.','fiber_metro_net','ix_join','ix_arch')
    fact('records_access','o_wh','admin','Wholesale offer','Internet.access can provide an operator with a provider-assigned block and a default route. Internet.world serves routing customers that exchange routes with Orange.','records_access','o_wh',17)
    fact('o_cloud','cloud_express','admin','Provider','Orange Poland can connect an enterprise network to Azure ExpressRoute in Warsaw. The selected peering and route policy determine which prefixes the customer can reach.','cloud_express',13)
    prop('o_waw','fiber_tx','physical','400GbE','In this example a 400GbE router port feeds a coherent transponder, which maps the Ethernet client signal onto an optical line channel.',33,'o_ptx','fiber_ws')
    prop('fiber_rx','o_krk','physical','400GbE','The far-end transponder recovers the 400GbE signal and delivers it to the Kraków router. The two optical spans and endpoint equipment belong to the Warsaw–Kraków example.','fiber_800','o_ptx','fiber_ws')
    prop('access_home','hosting_submit','data','Submission','A mail client reaches smtp.gmail.com over the subscriber connection, negotiates TLS and authenticates before submitting a message.','hosting_google','hosting_sub','hosting_tls')
    prop('o_ocache','hosting_oca','admin','OCA design','The example on-net cache follows the Netflix Open Connect design. An appliance stores media inside the ISP network and serves eligible clients locally.','hosting_fill',161,162,163)
    prop('ops_host','cloud_nova','admin','Hypervisor','An OpenStack compute host can use KVM and QEMU to run guest machines. In this example Nova provisions the instances and libvirt configures their virtual hardware.',199,'cloud_rbd','cloud_ceph')
    fact('cloud_gcs','cloud_belgium','admin','Region option','A Cloud Storage bucket in europe-west1 places objects in Belgium. Clients can connect to a Google frontend in a different location.','cloud_bucket','cloud_zones')
    fact('cloud_gcs','cloud_iowa','admin','Region option','A Cloud Storage bucket in us-central1 places objects in Iowa. The example replicates selected objects from a bucket in Belgium to this US region.','cloud_bucket','cloud_zones')
    fact('cloud_wan','cloud_jupiter','admin','Fabric role','Google’s WAN carries traffic between data centres. Inside a data centre, the Jupiter switching fabric connects servers and aggregation blocks.',187,181,'cloud_jupiter')
