# ============================================================
# cfg_core5.rsc -- MikroTik RB2011UiAS-2HnD-IN "core5"
# Хаб 1 (WAN1, ОСНОВНИЙ, cost 10), ABR area 0 + area 5
# Mgmt: 172.16.5.10/28 (vlan99), LAN: SW5 через ether6 (trunk)
# ПЛЕЙСХОЛДЕРИ: 203.0.113.1/30 -- WAN core5; DIPLOMA-IPsec-KEY -- PSK;
#   <PRIV-CORE5>/<PUB-CORE6> -- ключі WireGuard (згенерувати: /interface wireguard)
# Накладання: /system reset-configuration; paste або /import
# ============================================================
/system identity set name=core5
/user add name=admin password=award group=full
/ip service set telnet disabled=yes
/ip service set api disabled=yes
/ip service set api-ssl disabled=yes
/ip service set www disabled=yes
/ip service set ssh disabled=no port=22

# --- WAN1 (інтернет, джерело NAT)
/ip address add address=203.0.113.1/30 interface=ether1 comment="WAN1-PLACEHOLDER"
/ip route add dst-address=0.0.0.0/0 gateway=203.0.113.2 comment="default via ISP"
/ip dns set servers=8.8.8.8,8.8.4.4 allow-remote-requests=yes

# --- Loopback (router-id OSPF)
/interface loopback add name=loopback0
/ip address add address=10.255.5.1/32 interface=loopback0

# --- L2-міст до SW5: ether6 = trunk (tagged 3,4,5,99)
/interface bridge add name=bridge-lan protocol-mode=none vlan-filtering=yes comment="to SW5"
/interface bridge port add bridge=bridge-lan interface=ether6
/interface bridge vlan add bridge=bridge-lan vlan=3 tagged=bridge-lan,ether6
/interface bridge vlan add bridge=bridge-lan vlan=4 tagged=bridge-lan,ether6
/interface bridge vlan add bridge=bridge-lan vlan=5 tagged=bridge-lan,ether6
/interface bridge vlan add bridge=bridge-lan vlan=99 tagged=bridge-lan,ether6

# --- SVI = шлюзи офісу 5
/interface vlan add name=vlan3 interface=bridge-lan vlan-id=3
/interface vlan add name=vlan4 interface=bridge-lan vlan-id=4
/interface vlan add name=vlan5 interface=bridge-lan vlan-id=5
/interface vlan add name=vlan99 interface=bridge-lan vlan-id=99
/ip address add address=10.10.51.1/24 interface=vlan3
/ip address add address=10.10.52.1/24 interface=vlan4
/ip address add address=10.10.53.1/24 interface=vlan5
/ip address add address=172.16.5.10/28 interface=vlan99

# --- GRE+IPsec до офісів (core5 = .13/.9/.5/.1 у підмірежах 172.16.10.x)
/interface gre add name=to-core1 local-address=203.0.113.1 remote-address=192.0.2.1 comment="office1"
/interface gre add name=to-core2 local-address=203.0.113.1 remote-address=192.0.2.5 comment="office2"
/interface gre add name=to-core3 local-address=203.0.113.1 remote-address=192.0.2.9 comment="office3"
/interface gre add name=to-core4 local-address=203.0.113.1 remote-address=192.0.2.13 comment="office4"
/ip address add address=172.16.10.13/30 interface=to-core1
/ip address add address=172.16.10.9/30 interface=to-core2
/ip address add address=172.16.10.5/30 interface=to-core3
/ip address add address=172.16.10.1/30 interface=to-core4

# --- WireGuard до core6 (резервний лінк між хабами)
/interface wireguard add name=wg-hub private-key="<PRIV-CORE5>" comment="to core6"
/ip address add address=172.16.30.1/30 interface=wg-hub
/interface wireguard peers add interface=wg-hub public-key="<PUB-CORE6>" endpoint-address=198.51.100.1 endpoint-port=13231 allowed-address=172.16.30.2/32 comment="core6"

# --- DHCP для офісу 5 (SW5): .100-.200
/ip pool add name=off5-data ranges=10.10.51.100-10.10.51.200
/ip pool add name=off5-voice ranges=10.10.52.100-10.10.52.200
/ip pool add name=off5-asu ranges=10.10.53.100-10.10.53.200
/ip dhcp-server add name=off5-data interface=vlan3 address-pool=off5-data disabled=no
/ip dhcp-server add name=off5-voice interface=vlan4 address-pool=off5-voice disabled=no
/ip dhcp-server add name=off5-asu interface=vlan5 address-pool=off5-asu disabled=no
/ip dhcp-server network add address=10.10.51.0/24 gateway=10.10.51.1 dns-server=10.10.51.1
/ip dhcp-server network add address=10.10.52.0/24 gateway=10.10.52.1 dns-server=10.10.52.1
/ip dhcp-server network add address=10.10.53.0/24 gateway=10.10.53.1 dns-server=10.10.53.1

# --- IPsec (ISAKMP/ESP: aes-128/sha256/modp2048, transport для GRE)
/ip ipsec profile set [find default=yes] enc-algorithm=aes-128 hash-algorithm=sha256 dh-group=modp2048 lifetime=1d
/ip ipsec proposal add name=prof enc-algorithms=aes-128-cbc auth-algorithms=sha256 lifetime=1h
/ip ipsec peer add name=off1 address=192.0.2.1 exchange-mode=main passive=yes secret="DIPLOMA-IPsec-KEY" comment="office1"
/ip ipsec peer add name=off2 address=192.0.2.5 exchange-mode=main passive=yes secret="DIPLOMA-IPsec-KEY" comment="office2"
/ip ipsec peer add name=off3 address=192.0.2.9 exchange-mode=main passive=yes secret="DIPLOMA-IPsec-KEY" comment="office3"
/ip ipsec peer add name=off4 address=192.0.2.13 exchange-mode=main passive=yes secret="DIPLOMA-IPsec-KEY" comment="office4"
/ip ipsec policy add src-address=203.0.113.1/32 dst-address=192.0.2.1/32 proposal=prof tunnel=no comment="GRE off1"
/ip ipsec policy add src-address=192.0.2.1/32 dst-address=203.0.113.1/32 proposal=prof tunnel=no comment="GRE off1 rev"
/ip ipsec policy add src-address=203.0.113.1/32 dst-address=192.0.2.5/32 proposal=prof tunnel=no comment="GRE off2"
/ip ipsec policy add src-address=192.0.2.5/32 dst-address=203.0.113.1/32 proposal=prof tunnel=no comment="GRE off2 rev"
/ip ipsec policy add src-address=203.0.113.1/32 dst-address=192.0.2.9/32 proposal=prof tunnel=no comment="GRE off3"
/ip ipsec policy add src-address=192.0.2.9/32 dst-address=203.0.113.1/32 proposal=prof tunnel=no comment="GRE off3 rev"
/ip ipsec policy add src-address=203.0.113.1/32 dst-address=192.0.2.13/32 proposal=prof tunnel=no comment="GRE off4"
/ip ipsec policy add src-address=192.0.2.13/32 dst-address=203.0.113.1/32 proposal=prof tunnel=no comment="GRE off4 rev"

# --- Firewall: ізоляція АСУ (vlan5 бачить тільки мережі vlan5)
/ip firewall address-list add list=asu-nets address=10.10.13.0/24
/ip firewall address-list add list=asu-nets address=10.10.23.0/24
/ip firewall address-list add list=asu-nets address=10.10.33.0/24
/ip firewall address-list add list=asu-nets address=10.10.43.0/24
/ip firewall address-list add list=asu-nets address=10.10.53.0/24
/ip firewall address-list add list=asu-nets address=10.10.63.0/24
/ip firewall filter add chain=forward action=accept connection-state=established,related comment="allow est"
/ip firewall filter add chain=forward action=drop connection-state=invalid comment="drop invalid"
/ip firewall filter add chain=forward in-interface=vlan5 dst-address-list=asu-nets action=accept comment="ASU->ASU"
/ip firewall filter add chain=forward in-interface=vlan5 action=drop comment="ASU no internet"
/ip firewall filter add chain=input action=accept protocol=udp dst-port=13231 comment="WireGuard"

# --- NAT ТІЛЬКИ для мереж 10.10.0.0/16 (АСУ сюди не потрапляє -- фільтр вище)
/ip firewall nat add chain=srcnat out-interface=ether1 src-address=10.10.0.0/16 action=masquerade comment="NAT offices"

# --- OSPF: area 0 (тунелі+wg+loopback, cost 10), area 5 (LAN), default від статики
/routing ospf instance add name=default router-id=10.255.5.1
/routing ospf area add name=backbone area-id=0.0.0.0
/routing ospf area add name=area5 area-id=5
/routing ospf interface add interface=to-core1 area=backbone network-type=point-to-point cost=10
/routing ospf interface add interface=to-core2 area=backbone network-type=point-to-point cost=10
/routing ospf interface add interface=to-core3 area=backbone network-type=point-to-point cost=10
/routing ospf interface add interface=to-core4 area=backbone network-type=point-to-point cost=10
/routing ospf interface add interface=wg-hub area=backbone network-type=point-to-point cost=10
/routing ospf interface add interface=loopback0 area=backbone passive=yes
/routing ospf interface add interface=vlan3 area=area5 passive=yes
/routing ospf interface add interface=vlan4 area=area5 passive=yes
/routing ospf interface add interface=vlan5 area=area5 passive=yes
/routing ospf interface add interface=vlan99 area=area5 passive=yes
/routing ospf redistribute add routing-table=static comment="originate default"
# альтернатива, якщо версія RouterOS не підтримує redistribute:
# /routing ospf default-route-originate add disabled=no

# --- NTP
/system ntp client set enabled=yes
/system ntp client servers add address=pool.ntp.org
