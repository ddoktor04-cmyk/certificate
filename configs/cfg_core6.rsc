# ============================================================
# cfg_core6.rsc -- MikroTik CCR-1036-12G-4S "core6"
# Хаб 2 (WAN2, РЕЗЕРВ, cost 100), ABR area 0 + area 6
# Mgmt: 172.16.6.10/28 (ether5); LAN: ether2=10.10.61.1 (data),
#   ether3=10.10.62.1 (voice), ether4=10.10.63.1 (ASU)
# ПЛЕЙСХОЛДЕРИ: 198.51.100.1/30 -- WAN core6; DIPLOMA-IPsec-KEY -- PSK;
#   <PRIV-CORE6>/<PUB-CORE5> -- ключі WireGuard
# ============================================================
/system identity set name=core6
/user add name=admin password=award group=full
/ip service set telnet disabled=yes
/ip service set api disabled=yes
/ip service set api-ssl disabled=yes
/ip service set www disabled=yes
/ip service set ssh disabled=no port=22

# --- WAN2 (інтернет, джерело NAT)
/ip address add address=198.51.100.1/30 interface=ether1 comment="WAN2-PLACEHOLDER"
/ip route add dst-address=0.0.0.0/0 gateway=198.51.100.2 comment="default via ISP"
/ip dns set servers=8.8.8.8,8.8.4.4 allow-remote-requests=yes

# --- Loopback (router-id OSPF)
/interface loopback add name=loopback0
/ip address add address=10.255.6.1/32 interface=loopback0

# --- LAN хаба (3 підмережі на прямих портах)
/ip address add address=10.10.61.1/24 interface=ether2 comment="data"
/ip address add address=10.10.62.1/24 interface=ether3 comment="voice"
/ip address add address=10.10.63.1/24 interface=ether4 comment="asu"
/ip address add address=172.16.6.10/28 interface=ether5 comment="mgmt"

# --- GRE+IPsec до офісів (core6 = .13/.9/.5/.1 у підмірежах 172.16.20.x)
/interface gre add name=to-core1 local-address=198.51.100.1 remote-address=192.0.2.1 comment="office1"
/interface gre add name=to-core2 local-address=198.51.100.1 remote-address=192.0.2.5 comment="office2"
/interface gre add name=to-core3 local-address=198.51.100.1 remote-address=192.0.2.9 comment="office3"
/interface gre add name=to-core4 local-address=198.51.100.1 remote-address=192.0.2.13 comment="office4"
/ip address add address=172.16.20.13/30 interface=to-core1
/ip address add address=172.16.20.9/30 interface=to-core2
/ip address add address=172.16.20.5/30 interface=to-core3
/ip address add address=172.16.20.1/30 interface=to-core4

# --- WireGuard до core5 (резервний лінк між хабами)
/interface wireguard add name=wg-hub private-key="<PRIV-CORE6>" comment="to core5"
/ip address add address=172.16.30.2/30 interface=wg-hub
/interface wireguard peers add interface=wg-hub public-key="<PUB-CORE5>" endpoint-address=203.0.113.1 endpoint-port=13231 allowed-address=172.16.30.1/32 comment="core5"

# --- DHCP для LAN хаба: .100-.200
/ip pool add name=h61 ranges=10.10.61.100-10.10.61.200
/ip pool add name=h62 ranges=10.10.62.100-10.10.62.200
/ip pool add name=h63 ranges=10.10.63.100-10.10.63.200
/ip dhcp-server add name=h61 interface=ether2 address-pool=h61 disabled=no
/ip dhcp-server add name=h62 interface=ether3 address-pool=h62 disabled=no
/ip dhcp-server add name=h63 interface=ether4 address-pool=h63 disabled=no
/ip dhcp-server network add address=10.10.61.0/24 gateway=10.10.61.1 dns-server=10.10.61.1
/ip dhcp-server network add address=10.10.62.0/24 gateway=10.10.62.1 dns-server=10.10.62.1
/ip dhcp-server network add address=10.10.63.0/24 gateway=10.10.63.1 dns-server=10.10.63.1

# --- IPsec (aes-128/sha256/modp2048, transport для GRE)
/ip ipsec profile set [find default=yes] enc-algorithm=aes-128 hash-algorithm=sha256 dh-group=modp2048 lifetime=1d
/ip ipsec proposal add name=prof enc-algorithms=aes-128-cbc auth-algorithms=sha256 lifetime=1h
/ip ipsec peer add name=off1 address=192.0.2.1 exchange-mode=main passive=yes secret="DIPLOMA-IPsec-KEY" comment="office1"
/ip ipsec peer add name=off2 address=192.0.2.5 exchange-mode=main passive=yes secret="DIPLOMA-IPsec-KEY" comment="office2"
/ip ipsec peer add name=off3 address=192.0.2.9 exchange-mode=main passive=yes secret="DIPLOMA-IPsec-KEY" comment="office3"
/ip ipsec peer add name=off4 address=192.0.2.13 exchange-mode=main passive=yes secret="DIPLOMA-IPsec-KEY" comment="office4"
/ip ipsec policy add src-address=198.51.100.1/32 dst-address=192.0.2.1/32 proposal=prof tunnel=no comment="GRE off1"
/ip ipsec policy add src-address=192.0.2.1/32 dst-address=198.51.100.1/32 proposal=prof tunnel=no comment="GRE off1 rev"
/ip ipsec policy add src-address=198.51.100.1/32 dst-address=192.0.2.5/32 proposal=prof tunnel=no comment="GRE off2"
/ip ipsec policy add src-address=192.0.2.5/32 dst-address=198.51.100.1/32 proposal=prof tunnel=no comment="GRE off2 rev"
/ip ipsec policy add src-address=198.51.100.1/32 dst-address=192.0.2.9/32 proposal=prof tunnel=no comment="GRE off3"
/ip ipsec policy add src-address=192.0.2.9/32 dst-address=198.51.100.1/32 proposal=prof tunnel=no comment="GRE off3 rev"
/ip ipsec policy add src-address=198.51.100.1/32 dst-address=192.0.2.13/32 proposal=prof tunnel=no comment="GRE off4"
/ip ipsec policy add src-address=192.0.2.13/32 dst-address=198.51.100.1/32 proposal=prof tunnel=no comment="GRE off4 rev"

# --- Firewall: ізоляція АСУ на ether4 (10.10.63.0/24)
/ip firewall address-list add list=asu-nets address=10.10.13.0/24
/ip firewall address-list add list=asu-nets address=10.10.23.0/24
/ip firewall address-list add list=asu-nets address=10.10.33.0/24
/ip firewall address-list add list=asu-nets address=10.10.43.0/24
/ip firewall address-list add list=asu-nets address=10.10.53.0/24
/ip firewall address-list add list=asu-nets address=10.10.63.0/24
/ip firewall filter add chain=forward action=accept connection-state=established,related comment="allow est"
/ip firewall filter add chain=forward action=drop connection-state=invalid comment="drop invalid"
/ip firewall filter add chain=forward in-interface=ether4 dst-address-list=asu-nets action=accept comment="ASU->ASU"
/ip firewall filter add chain=forward in-interface=ether4 action=drop comment="ASU no internet"
/ip firewall filter add chain=input action=accept protocol=udp dst-port=13231 comment="WireGuard"

# --- NAT ТІЛЬКИ для мереж 10.10.0.0/16
/ip firewall nat add chain=srcnat out-interface=ether1 src-address=10.10.0.0/16 action=masquerade comment="NAT offices"

# --- OSPF: area 0 (cost 100 = резерв), area 6 (LAN), default від статики
/routing ospf instance add name=default router-id=10.255.6.1
/routing ospf area add name=backbone area-id=0.0.0.0
/routing ospf area add name=area6 area-id=6
/routing ospf interface add interface=to-core1 area=backbone network-type=point-to-point cost=100
/routing ospf interface add interface=to-core2 area=backbone network-type=point-to-point cost=100
/routing ospf interface add interface=to-core3 area=backbone network-type=point-to-point cost=100
/routing ospf interface add interface=to-core4 area=backbone network-type=point-to-point cost=100
/routing ospf interface add interface=wg-hub area=backbone network-type=point-to-point cost=10
/routing ospf interface add interface=loopback0 area=backbone passive=yes
/routing ospf interface add interface=ether2 area=area6 passive=yes
/routing ospf interface add interface=ether3 area=area6 passive=yes
/routing ospf interface add interface=ether4 area=area6 passive=yes
/routing ospf interface add interface=ether5 area=area6 passive=yes
/routing ospf redistribute add routing-table=static comment="originate default"
# альтернатива, якщо версія RouterOS не підтримує redistribute:
# /routing ospf default-route-originate add disabled=no

# --- NTP
/system ntp client set enabled=yes
/system ntp client servers add address=pool.ntp.org
