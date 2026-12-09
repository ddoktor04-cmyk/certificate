# -*- coding: utf-8 -*-
# Генерує cfg_core2/3/4.txt з cfg_core1.txt (підстановка адрес/зон/імен)
import re, io

src = io.open(r"D:\My data\AI\opencode\cfg_core1.txt", encoding="utf-8").read()

# 1) Захист рядків ACL (мережі vlan5) -- вони однакові на всіх coreN,
#    їх НЕ можна підміняти правилами 10.10.13. -> 10.10.23. тощо.
#    Охорона ТІЛЬКИ рядків " permit ip ..." (рядки " network ..." OSPF -- ні).
acl_pat = re.compile(r"(?m)^ permit ip (?:any )?10\.10\.(?:13|23|33|43|53|63)\.0 0\.0\.0\.255(?: any)?$")
tokens = {}
_cnt = [0]
def protect(m):
    _cnt[0] += 1
    key = "@@ACL%02d@@" % _cnt[0]   # унікальний ключ на кожен рядок
    tokens[key] = m.group(0)
    return key
protected = acl_pat.sub(protect, src)

def gen(n, wan, wan_gw, t5, t6):
    s = protected
    s = s.replace("core1", "core%d" % n)
    s = s.replace("SW1", "SW%d" % n)
    s = s.replace("10.255.1.1", "10.255.%d.1" % n)
    s = s.replace("172.16.1.", "172.16.%d." % n)
    s = s.replace("10.10.11.", "10.10.%d1." % n)
    s = s.replace("10.10.12.", "10.10.%d2." % n)
    s = s.replace("10.10.13.", "10.10.%d3." % n)
    s = s.replace("area 1", "area %d" % n)
    s = s.replace("192.0.2.1", "192.0.2.%d" % wan)
    s = s.replace("192.0.2.2", "192.0.2.%d" % wan_gw)
    s = s.replace("172.16.10.14", "172.16.10.%d" % t5)
    s = s.replace("172.16.20.14", "172.16.20.%d" % t6)
    s = s.replace("офіс 1", "офіс %d" % n)
    s = s.replace("офісу 1", "офісу %d" % n)
    # повернення оригінальних рядків ACL
    for k, v in tokens.items():
        s = s.replace(k, v)
    out = r"D:\My data\AI\opencode\cfg_core%d.txt" % n
    io.open(out, "w", encoding="utf-8", newline="\n").write(s)
    print("written:", out)

# office: wan-адреса .1/.5/.9/.13, gw .2/.6/.10/.14
# tunnel office<->core5: .14/.10/.6/.2 ; office<->core6: те саме
gen(2, 5, 6, 10, 10)
gen(3, 9, 10, 6, 6)
gen(4, 13, 14, 2, 2)
print("tokens used:", len(tokens))
