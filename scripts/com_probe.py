import sys, time, serial

PORT = sys.argv[1] if len(sys.argv) > 1 else 'COM3'
TIMEOUT = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0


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
            print(f'== opened {PORT} (via {baud} -> 9600)')
            return s
    raise last


s = open_port()
s.reset_input_buffer()


def drain(t):
    end = time.time() + t
    buf = b''
    while time.time() < end:
        d = s.read(4096)
        if d:
            buf += d
    return buf


print('--- initial (2s) ---')
print(drain(2.0).decode('utf-8', 'replace'))

s.write(b'\r')
s.flush()
print('--- after Enter ---')
print(drain(2.0).decode('utf-8', 'replace'))

s.close()
