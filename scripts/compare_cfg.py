# -*- coding: utf-8 -*-
# compare_cfg.py <show_run_file> <cfg_file>
# Порівнює running-config із цільовим конфігом: що відсутнє / зайве.
# Ігнорує банер ====, порожні рядки, коментарі '!'/'!---', службові рядки IOS.
import sys, re

def norm_lines(path, is_target):
    out = []
    banner = 0
    for ln in open(path, encoding='utf-8', errors='replace').read().splitlines():
        if ln.startswith('===='):
            banner += 1
            continue
        if is_target and banner < 2:
            continue                      # початковий банер-коментар цільового файлу
        s = ln.rstrip()
        if not s.strip():
            continue
        if s.lstrip().startswith('!'):
            continue
        out.append(s.strip())
    return out


def strip_run_extras(lines):
    """Прибирає з show run те, чого немає в цільовому конфізі за замовчуванням."""
    skip_prefix = (
        'Building configuration', 'Current configuration', 'version ',
        'service timestamps', 'no service password-encryption', 'boot-start-marker',
        'boot-end-marker', 'enable secret', 'enable password', 'no aaa new-model',
        'ip cef', 'no ipv6 cef', 'spanning-tree mode', 'spanning-tree extend',
        'vlan internal allocation', 'interface FastEthernet0\n', '!',
    )
    res = []
    for s in lines:
        if any(s.startswith(p) for p in skip_prefix):
            continue
        res.append(s)
    return res


run = norm_lines(sys.argv[1], is_target=False)
tgt = norm_lines(sys.argv[2], is_target=True)

# канонічні форми для порівняння (прибираємо зайві пробіли)
def canon(s):
    return re.sub(r'\s+', ' ', s).strip().lower()

run_c = [canon(x) for x in run]
tgt_c = [canon(x) for x in tgt]

missing = []   # є в цілі, немає на пристрої
for i, t in enumerate(tgt_c):
    if t not in run_c:
        missing.append(tgt[i])

extra = []     # є на пристрої, немає в цілі (ігноруємо службові)
ignore_extra = ('hostname', '!', 'end')
for i, r in enumerate(run_c):
    if r not in tgt_c and not r.startswith(ignore_extra):
        extra.append(run[i])

print('=== TARGET lines: %d, RUN lines: %d' % (len(tgt), len(run)))
print()
print('--- MISSING on device (в цілі, немає в show run): %d' % len(missing))
for m in missing:
    print('  +', m)
print()
print('--- EXTRA on device (є в show run, немає в цілі): %d' % len(extra))
for e in extra:
    print('  -', e)
