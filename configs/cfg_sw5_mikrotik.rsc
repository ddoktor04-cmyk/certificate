# ============================================================
# cfg_sw5_mikrotik.rsc -- MikroTik CRS112-8P-4S-IN "SW5" (офіс 5)
# Mgmt: 172.16.5.11/28 (vlan99), шлюз 172.16.5.10 (core5)
# Призначення: import /file add name=cfg_sw5_mikrotik.rsc ... або
#   /system reset-configuration; потім paste у термінал.
# Порт: ether8 = trunk до core5 ether6 (tagged 3,4,5,99),
#       ether1-2=vl3, ether3-4=vl4, ether5-6=vl5, ether7=vl99.
# ============================================================
/system identity set name=SW5
/user add name=admin password=award group=full
/ip service set telnet disabled=yes
/ip service set api disabled=yes
/ip service set api-ssl disabled=yes
/ip service set www disabled=yes
/ip service set ssh disabled=no port=22

# --- L2-міст з VLAN-фільтрацією
/interface bridge add name=bridge1 protocol-mode=none vlan-filtering=yes comment="LAN trunk"
/interface bridge port add bridge=bridge1 interface=ether1 comment="vl3"
/interface bridge port add bridge=bridge1 interface=ether2 comment="vl3"
/interface bridge port add bridge=bridge1 interface=ether3 comment="vl4"
/interface bridge port add bridge=bridge1 interface=ether4 comment="vl4"
/interface bridge port add bridge=bridge1 interface=ether5 comment="vl5"
/interface bridge port add bridge=bridge1 interface=ether6 comment="vl5"
/interface bridge port add bridge=bridge1 interface=ether7 comment="vl99-mgmt"
/interface bridge port add bridge=bridge1 interface=ether8 comment="trunk-to-core5"

/interface bridge vlan add bridge=bridge1 vlan=3 tagged=bridge1,ether8 untagged=ether1,ether2
/interface bridge vlan add bridge=bridge1 vlan=4 tagged=bridge1,ether8 untagged=ether3,ether4
/interface bridge vlan add bridge=bridge1 vlan=5 tagged=bridge1,ether8 untagged=ether5,ether6
/interface bridge vlan add bridge=bridge1 vlan=99 tagged=bridge1,ether8 untagged=ether7

# --- MGMT SVI
/interface vlan add name=vlan99 interface=bridge1 vlan-id=99
/ip address add address=172.16.5.11/28 interface=vlan99
/ip dns set servers=172.16.5.10
/ip route add dst-address=0.0.0.0/0 gateway=172.16.5.10 comment="default via core5"

# --- Підключення вимкнених портів за потреби (ether9-10, sfp1-4 -- свій VLAN)
# /interface ethernet set ether9 comment="reserve"

/system ntp client set enabled=yes
/system ntp client servers add address=172.16.5.10
