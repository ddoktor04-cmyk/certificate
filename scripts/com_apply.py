# -*- coding: utf-8 -*-
# com_apply.py <log> <cfg> [--cfg]
# Накладає конфіг-файл на пристрій через COM3, рядок за рядком.
#  - пропускає банер ====...==== (початковий блок коментарів)
#  - пропускає порожні рядки і рядки з '!'
#  - обробляє промпт "[yes/no]" (напр. заміна RSA-ключів) -> шле "yes"
#  - фіксує рядки з помилками IOS і друкує підсумок
import sys, time, serial, datetime

PORT = 'COM3'
LOG = sys.argv[1]
CFG = sys.argv[2]
args = sys.argv[3:]
enter_cfg = '--cfg' in args
WAIT = 1.5


def open_port():
    last = None
    for i in range(30):
        for baud in (115200, 9600, 38400):
            try:
                s = serial.Serial(PORT, baud, timeout=0.2, write_timeout=3,
                                  dsrdtr=False, rtscts=False, xonxoff=False)
            except Exception as e:
                last = e
                time.sleep(0.5)
                continue
            try:
                s.baudrate = 9600
            except Exception as e:
                last = e
                try:
                    s.close()
                except Exception:
                    pass
                time.sleep(0.5)
                continue
            return s
    raise last


def stamp():
    return datetime.datetime.now().strftime('%H:%M:%S.%f')[:-3]


s = open_port()
f = open(LOG, 'a', encoding='utf-8', errors='replace')


def drain(t):
    end = time.time() + t
    buf = b''
    while time.time() < end:
        try:
            d = s.read(4096)
        except Exception:
            break
        if d:
            buf += d
    return buf


def emit(tag, data):
    txt = data.decode('utf-8', 'replace').replace('\r', '')
    if not txt:
        return
    print(f'----- {tag} -----', flush=True)
    print(txt, flush=True)
    f.write(f'----- {tag} -----\n' + txt + '\n')
    f.flush()


def send(line):
    try:
        s.reset_input_buffer()
    except Exception:
        pass
    s.write(line.encode() + b'\r')
    s.flush()


PAGERS = (b'--More--', b'--MORE--')


def drain_more(t):
    end = time.time() + t
    buf = b''
    more_sent = 0
    while time.time() < end:
        try:
            d = s.read(4096)
        except Exception:
            break
        if d:
            buf += d
            if any(p in buf for p in PAGERS) and more_sent < 80:
                time.sleep(0.2)
                try:
                    s.write(b' ')
                    s.flush()
                except Exception:
                    pass
                more_sent += 1
                for p in PAGERS:
                    buf = buf.replace(p, b'')
                end = time.time() + t
        elif more_sent:
            time.sleep(0.2)
    return buf


emit('pending', drain_more(2.0))

if enter_cfg:
    send('configure terminal')
    emit('configure terminal', drain_more(3.0))

lines = open(CFG, encoding='utf-8', errors='replace').read().splitlines()
banner = 0
sent = 0
errors = []

for ln in lines:
    if ln.startswith('===='):
        banner += 1
        continue
    if banner < 2:          # початковий банер-коментар
        continue
    st = ln.rstrip()
    if not st.strip() or st.lstrip().startswith('!'):
        continue
    send(st)
    out = drain_more(WAIT)
    txt = out.decode('utf-8', 'replace')
    # промпти підтвердження (напр. заміна RSA-ключів)
    if '[yes/no]' in txt or 'replace them' in txt or 'really want' in txt:
        send('yes')
        out += drain_more(8.0)
        txt = out.decode('utf-8', 'replace')
    emit(st, out)
    sent += 1
    bad = ('% Invalid input' in txt or '% Ambiguous' in txt or
           'Unknown' in txt or '% Incomplete' in txt or
           'Bad mask' in txt or '% Error' in txt)
    if bad:
        errors.append(st)
    print(f'[{sent}] {st}', flush=True)

s.close()
f.close()
print('== applied %d lines, errors: %d' % (sent, len(errors)), flush=True)
for e in errors:
    print('  ERROR LINE:', e, flush=True)
