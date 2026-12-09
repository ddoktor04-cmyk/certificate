# -*- coding: utf-8 -*-
# com_pwrec.py <log>
# Password recovery helper: шле reload, потім ллє BREAK кожні 0.4 с,
# доки не зловить ROMMON (rommon N>). Все пише у лог.
import sys, time, serial, datetime

PORT = 'COM3'
LOG = sys.argv[1]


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
    f.write(f'----- {tag} [{stamp()}] -----\n' + txt + '\n')
    f.flush()


def send(line):
    try:
        s.reset_input_buffer()
    except Exception:
        pass
    s.write(line.encode() + b'\r')
    s.flush()


noreload = '--noreload' in sys.argv[2:]

if not noreload:
    # 1) подивитись, де ми
    emit('pending', drain(1.5))
    send('')  # розбудити промпт
    emit('wake', drain(1.5))

    # 2) reload
    send('reload')
    out = drain(3.0)
    emit('reload', out)
    if b'[confirm]' in out or b'Proceed with reload' in out:
        send('')
        emit('confirm', drain(2.0))
else:
    emit('pending', drain(1.5))
    print('== noreload mode: power-cycle the device NOW ==', flush=True)

# 3) ллємо BREAK, доки не зловимо ROMMON (вікно ~2-3 с після reset)
buf = b''
t_end = time.time() + (90 if noreload else 45)
got_rommon = False
while time.time() < t_end:
    try:
        s.send_break(0.3)
    except Exception:
        pass
    d = drain(0.35)
    if d:
        buf += d
        sys.stdout.write(d.decode('utf-8', 'replace').replace('\r', ''))
        sys.stdout.flush()
        if b'rommon' in buf.lower() or b'Readonly ROMMON' in buf:
            got_rommon = True
            break

emit('break-loop', buf)
f.write('===== PWREC: rommon=%s =====\n' % got_rommon)
f.flush()
print('\n== rommon caught: %s' % got_rommon, flush=True)
s.close()
f.close()
