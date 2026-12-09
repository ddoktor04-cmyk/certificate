# -*- coding: utf-8 -*-
# com_pwrec2.py <log> [--noreload]
# Один сеанс: (опційно reload) -> BREAK доки ROMMON -> confreg 0x2142 -> reset.
# Порт НЕ закивається між кроками.
import sys, time, serial, datetime

PORT = 'COM3'
LOG = sys.argv[1]
args = sys.argv[2:]
noreload = '--noreload' in args
wait_s = 300
for a in args:
    if a.startswith('--wait='):
        wait_s = int(a.split('=')[1])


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


emit('pending', drain(1.5))

if not noreload:
    send('reload')
    out = drain(3.0)
    emit('reload', out)
    if b'[confirm]' in out or b'Proceed with reload' in out:
        send('')
        emit('confirm', drain(2.0))
else:
    print('== waiting for power-cycle, sending BREAK for %ds ==' % wait_s, flush=True)

# --- BREAK loop: ловимо ROMMON і ЧЕКАЄМО промпт rommon N>
buf = b''
t_end = time.time() + wait_s
rommon_prompt = False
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
        low = buf.lower()
        if b'rommon 1>' in low or b'rommon 1 >' in low or b'rommon 2>' in low:
            rommon_prompt = True
            break
        # деякі ROMMON без нумерації -- просто "rommon>"
        if b'readonly rommon initialized' in low and time.time() > t_end - 80:
            pass  # чекаємо далі на промпт

emit('break-loop', buf)
if not rommon_prompt:
    # остання спроба: можливо, промпт вже є, просто не в буфері
    send('')
    out = drain(2.0)
    emit('rommon-probe', out)
    if b'rommon' in out.lower():
        rommon_prompt = True

print('== rommon prompt: %s' % rommon_prompt, flush=True)
f.write('===== PWREC2: rommon_prompt=%s =====\n' % rommon_prompt)
f.flush()

if rommon_prompt:
    send('confreg 0x2142')
    out = drain(3.0)
    emit('confreg', out)
    send('reset')
    out = drain(5.0)
    emit('reset', out)
    print('== confreg 0x2142 + reset sent ==', flush=True)
else:
    print('== ROMMON prompt NOT caught, giving up ==', flush=True)

# НЕ закриваємо порт одразу -- віддаємо буфер під час reset
emit('post', drain(8.0))
s.close()
f.close()
