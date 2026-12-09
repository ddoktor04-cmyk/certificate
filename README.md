# Дипломна робота — локальна мережа малого підприємства з рознесеними офісами

# Diploma Project — Small-Business LAN with Distributed Offices

---

## 🇺🇦 Українською

### Призначення
Цей репозиторій містить повний комплект матеріалів для налаштування корпоративної
мережі: адресний план, конфігурації всіх 11 пристроїв, звіти з діагностики
обладнання та транскрипти консольних сесій.

### Топологія
- **5 офісів**, кожен = доступний свічок + маршрутизатор (L3):
  - офіс 1: SW1 (Cisco 3750-48PS) + core1 (Cisco 2921)
  - офіс 2: SW2 (Cisco 3750-48PS) + core2 (Cisco 2921)
  - офіс 3: SW3 (Cisco 2960-S 24) + core3 (Cisco 2921)
  - офіс 4: SW4 (Aruba 2530-24G) + core4 (Cisco 2921)
  - офіс 5: SW5 (MikroTik CRS112-8P-4S) + core5 (MikroTik RB2011)
- **2 хаби-дублери**: core5 (RB2011, WAN1, основний) і core6 (CCR-1036, WAN2, резерв) —
  через них офіси виходять в інтернет (NAT) і з'єднуються між собою.
- **З'єднання**: GRE+IPsec тунелі (172.16.10.0/24 — до core5, 172.16.20.0/24 — до core6),
  WireGuard між хабами; OSPF (area 0 = тунелі, area 1-4 = офіси, area 5/6 = LAN хабів).
- **VLAN**: 3 — робочі ПК (data), 4 — IP-телефони (voice), 5 — АСУ (ізоляція,
  без інтернету), 99 — керування (MGMT).

### Адресний план (коротко)
| Вузол | Data /24 | Voice /24 | АСУ /24 | MGMT /28 |
|-------|----------|-----------|---------|----------|
| 1 (SW1+core1) | 10.10.11.0 | 10.10.12.0 | 10.10.13.0 | 172.16.1.0 |
| 2 (SW2+core2) | 10.10.21.0 | 10.10.22.0 | 10.10.23.0 | 172.16.2.0 |
| 3 (SW3+core3) | 10.10.31.0 | 10.10.32.0 | 10.10.33.0 | 172.16.3.0 |
| 4 (SW4+core4) | 10.10.41.0 | 10.10.42.0 | 10.10.43.0 | 172.16.4.0 |
| 5 (SW5+core5) | 10.10.51.0 | 10.10.52.0 | 10.10.53.0 | 172.16.5.0 |
| LAN core6      | 10.10.61.0 | 10.10.62.0 | 10.10.63.0 | 172.16.6.0 |

Шлюз — `.1`, роутер у MGMT — `.10`, свічок — `.11`, DHCP-пул `.100–.200`.
Loopback (router-id OSPF): `10.255.N.1/32`. Повний план — у `netplan.txt`.

### Структура репозиторію
```
netplan.txt            — адресний план, VLAN, порти, OSPF, тунелі, ізоляція АСУ
LAN1.png               — схема мережі
configs/               — конфіги всіх 11 пристроїв (накладати через консоль/SSH)
  cfg_sw1..sw3.txt     — Cisco IOS (3750, 3750, 2960-S)
  cfg_sw4_aruba.txt    — ArubaOS-Switch (2530-24G)
  cfg_sw5_mikrotik.rsc — RouterOS (CRS112, L2 + MGMT)
  cfg_core1..4.txt     — Cisco IOS 2921 (офісні маршрутизатори)
  cfg_core5.rsc        — RouterOS (RB2011, хаб 1, основний)
  cfg_core6.rsc        — RouterOS (CCR-1036, хаб 2, резерв)
reports/               — звіти діагностики (SW1, SW2, core1)
logs/                  — транскрипти консольних сесій (COM3, 9600 8N1)
scripts/               — Python-скрипти роботи з консоллю та генерації конфігів
```

### Застосування конфігів
1. **Плейсхолдери** — у конфігах core1–core6 замінити перед накладанням:
   - `192.0.2.x/30` — WAN-адреси офісів, `203.0.113.1` — WAN core5,
     `198.51.100.1` — WAN core6 (документаційні діапазони = заглушки);
   - `DIPLOMA-IPsec-KEY` — спільний PSK для GRE+IPsec;
   - `<PRIV-CORE5>/<PUB-CORE6>` — ключі WireGuard (згенерувати на пристроях).
2. Cisco/Aruba: paste у консоль → `write memory` (Aruba: `write memory`).
3. MikroTik: paste у термінал або `/import file-name=...`.
4. Старі конфіги SW1/SW2/core1 стерто повністю; резерв старого конфігу core1
   збережено у флеші пристрою: `flash0:old-config-20261208.text`.
5. **Ліцензія IPsec**: Cisco 2921 вимагає фічу `securityk9` для `crypto isakmp`.
   У конфігах core1–4 додано `license accept end user agreement` +
   `license boot module c2900 technology-package securityk9` (активація при
   першому завантаженні). Тип ліцензії на цих пристроях — *EvalRightToUse*
   (60 днів оцінки); для постійної роботи потрібен RTU-ключ Cisco.

### Доступ
- Усі пристрої: `admin` / `award` (SSH v2, telnet/HTTP вимкнено).
- Консоль: COM3, 9600 8N1 (USB-serial CH340).
- Відомі проблеми обладнання: **SW2 — PoE апаратно неробочий**
  (POST: inline power controller write failure), решта пристроїв справні.

---

## 🇬🇧 In English

### Purpose
Full material set for configuring a corporate network: addressing plan,
configurations for all 11 devices, hardware diagnostics reports and
console session transcripts.

### Topology
- **5 offices**, each = access switch + router (L3): SW1/core1, SW2/core2,
  SW3/core3, SW4/core4 (Cisco 3750/3750/2960-S/Aruba 2530 + Cisco 2921 ×4),
  SW5/core5 (MikroTik CRS112 + RB2011).
- **2 redundant hubs**: core5 (RB2011, WAN1, primary) and core6 (CCR-1036,
  WAN2, backup) — offices reach the Internet (NAT) and each other through them.
- **Interconnect**: GRE+IPsec tunnels (172.16.10.0/24 → core5,
  172.16.20.0/24 → core6), WireGuard between hubs; OSPF (area 0 = tunnels,
  areas 1–4 = offices, areas 5/6 = hub LANs).
- **VLANs**: 3 = data (PCs), 4 = voice (IP phones), 5 = industrial control
  system ASU (isolated, no Internet), 99 = management.

### Addressing (summary)
| Node | Data /24 | Voice /24 | ASU /24 | MGMT /28 |
|------|----------|-----------|---------|----------|
| 1 | 10.10.11.0 | 10.10.12.0 | 10.10.13.0 | 172.16.1.0 |
| 2 | 10.10.21.0 | 10.10.22.0 | 10.10.23.0 | 172.16.2.0 |
| 3 | 10.10.31.0 | 10.10.32.0 | 10.10.33.0 | 172.16.3.0 |
| 4 | 10.10.41.0 | 10.10.42.0 | 10.10.43.0 | 172.16.4.0 |
| 5 | 10.10.51.0 | 10.10.52.0 | 10.10.53.0 | 172.16.5.0 |
| core6 LAN | 10.10.61.0 | 10.10.62.0 | 10.10.63.0 | 172.16.6.0 |

Gateway = `.1`, router MGMT = `.10`, switch = `.11`, DHCP pool `.100–.200`.
OSPF router-ids: `10.255.N.1/32`. Full plan — see `netplan.txt`.

### Repository layout
```
netplan.txt            — addressing, VLANs, ports, OSPF, tunnels, ASU isolation
LAN1.png               — network diagram
configs/               — configurations of all 11 devices
reports/               — hardware diagnostics reports (SW1, SW2, core1)
logs/                  — console session transcripts (COM3, 9600 8N1)
scripts/               — Python console tooling + config generator
```

### Applying configurations
1. **Placeholders** to replace in core1–core6 configs before applying:
   `192.0.2.x` (office WANs), `203.0.113.1` (core5 WAN), `198.51.100.1`
   (core6 WAN) — documentation ranges used as stubs; `DIPLOMA-IPsec-KEY` —
   shared IPsec PSK; `<PRIV-…>/<PUB-…>` — WireGuard keys to generate.
2. Cisco/Aruba: paste into console → `write memory`.
3. MikroTik: paste into terminal or `/import file-name=...`.
4. Old configs of SW1/SW2/core1 were fully erased; core1's old config is kept
   on the device as `flash0:old-config-20261208.text`.
5. **IPsec license**: the Cisco 2921 requires the `securityk9` feature for
   `crypto isakmp`. Configs of core1–core4 include
   `license accept end user agreement` + `license boot module c2900
   technology-package securityk9` (activated on first boot). The license type
   on these routers is *EvalRightToUse* (60-day evaluation); a permanent
   Cisco RTU license is required for ongoing use.

### Access
- All devices: `admin` / `award` (SSH v2 only, telnet/HTTP disabled).
- Console: COM3, 9600 8N1 (USB-serial CH340).
- Known hardware issue: **SW2 PoE is broken** (POST inline power controller
  write failure); all other devices pass diagnostics.
