import sys, time, serial, datetime

PORT = 'COM3'
LOG = sys.argv[1] if len(sys.argv) > 1 else 'com3.log'
PAT = (sys.argv[2] if len(sys.argv) > 2 else 'switch:').lower()
TIMEOUT = float(sys.argv[3]) if len(sys.argv) > 3 else 900
KICK = ('--no-kick' not in sys.argv)


def open_port():
    last = None
    for i in range(30):
        for baud in (115200, 9600, 38400):
            try:
                s = serial.Serial(PORT, baud, timeout=0.2, write_timeout=2,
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
            print(f'== opened {PORT} (via {baud} -> 9600), try {i}', flush=True)
            return s
    raise last


s = open_port()
print(f'== watching for {PAT!r} (timeout {TIMEOUT}s)', flush=True)

f = open(LOG, 'a', encoding='utf-8', errors='replace')


def stamp():
    return datetime.datetime.now().strftime('%H:%M:%S.%f')[:-3]


BOOT_MARKERS = ('self decompressing', 'restricted rights', 'technical support: http',
                'cisco ios software', 'cisco systems, inc', 'processor board id',
                'base ethernet mac address', 'c3750', 'ws-c3750')
boot_seen = False
warned = False
buf = ''
t0 = time.time()
last_rx = time.time()
while time.time() - t0 < TIMEOUT:
    try:
        d = s.read(4096)
    except Exception as e:
        print('READ ERR:', e, flush=True)
        try:
            s.close()
        except Exception:
            pass
        time.sleep(1)
        try:
            s = open_port()
        except Exception as e2:
            print('REOPEN FAILED:', e2, flush=True)
            break
        continue
    if d:
        last_rx = time.time()
        txt = d.decode('utf-8', 'replace')
        buf += txt
        line = f'[{stamp()}] ' + txt.replace('\r', '')
        print(line, end='', flush=True)
        f.write(line)
        f.flush()
        if PAT in buf.lower():
            print(f'\n== PATTERN {PAT!r} FOUND after {time.time()-t0:.1f}s', flush=True)
            f.write('\n== PATTERN FOUND\n')
            f.flush()
            s.close()
            f.close()
            sys.exit(0)
        low = buf.lower()
        if not boot_seen and any(m in low for m in BOOT_MARKERS):
            boot_seen = True
            print('\n== BOOT SEQUENCE DETECTED (normal boot, no MODE)', flush=True)
        if boot_seen and 'username' in low and not warned:
            warned = True
            print('\n== WARNING: switch booted to Username prompt -> MODE recovery '
                  'did NOT engage, retry power cycle', flush=True)
            f.write('\n== WARNING: normal boot, MODE not engaged\n')
            f.flush()
            s.close()
            f.close()
            sys.exit(3)
    elif KICK and time.time() - last_rx > 3.0:
        try:
            s.write(b'\r')
            s.flush()
        except Exception:
            pass
        last_rx = time.time()

print(f'\n== TIMEOUT ({TIMEOUT}s), no pattern', flush=True)
s.close()
f.close()
sys.exit(1)
