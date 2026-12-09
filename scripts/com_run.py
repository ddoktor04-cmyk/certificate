import sys, time, serial, datetime

PORT = 'COM3'
LOG = sys.argv[1]
args = [a for a in sys.argv[2:] if a != '--noc']
if args and args[0] == '--':
    args = args[1:]

DEFAULT_WAIT = 3.0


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


PAGERS = (b'--More--', b'--MORE--', b'-- MORE --', b'-- more --')


def has_pager(buf):
    return any(p in buf for p in PAGERS)


def drain_more(t):
    """Read for t seconds; if the ROMMON/IOS pager appears, send spaces until it clears."""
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
            if has_pager(buf) and more_sent < 80:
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


# clear anything left over (pending pager / half-typed line), then read
# --noc: skip the Ctrl-C (it would drop us out of config mode / login prompt)
if '--noc' not in sys.argv:
    try:
        s.write(b'\x03')
        s.flush()
    except Exception:
        pass
    time.sleep(0.5)
emit('pending', drain_more(2.0))

for a in args:
    if a.startswith('WAIT:'):
        emit(f'wait {a}', drain_more(float(a.split(':', 1)[1])))
        continue
    try:
        s.reset_input_buffer()
    except Exception:
        pass
    # NB: Ctrl-C is sent ONLY once per session (see below) — in config mode it
    # would drop us back to privileged EXEC and break the whole sequence.
    if a == 'ENTER':
        s.write(b'\r')
    else:
        s.write(a.encode() + b'\r')
    s.flush()
    emit(a if a != 'ENTER' else '<ENTER>', drain_more(DEFAULT_WAIT))

s.close()
f.close()
print('== done', flush=True)
