import sys, time, serial

PORT = 'COM3'
BAUD = 9600

s = serial.Serial(PORT, BAUD, timeout=0.2, write_timeout=2,
                  dsrdtr=False, rtscts=False, xonxoff=False)
time.sleep(0.3)
s.reset_input_buffer()


def drain(t=2.0):
    end = time.time() + t
    buf = b''
    while time.time() < end:
        d = s.read(4096)
        if d:
            buf += d
    return buf


def cmd(c, wait=2.0):
    s.write(c.encode() + b'\r')
    s.flush()
    return drain(wait)


print("--- wake ---")
print(drain(2.0).decode('utf-8', 'replace'))

for i in range(3):
    out = cmd('\r', 2.0)
    print(f"--- enter {i} ---")
    print(out.decode('utf-8', 'replace'))
    if b'Username' in out or b'Password' in out or out.strip().endswith(b'#') or out.strip().endswith(b'>'):
        break

s.close()
