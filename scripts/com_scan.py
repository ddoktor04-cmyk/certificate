import sys, time, serial

port = sys.argv[1] if len(sys.argv) > 1 else 'COM3'
bauds = [int(b) for b in (sys.argv[2].split(',') if len(sys.argv) > 2 else ['9600','115200','38400','19200','57600','2400','4800'])]


def open_port(baud):
    last = None
    for _ in range(4):
        try:
            return serial.Serial(port, baud, timeout=0.2, write_timeout=1,
                                 dsrdtr=False, rtscts=False, xonxoff=False)
        except Exception as e:
            last = e
            time.sleep(0.4)
    raise last


def drain(s, t=1.5):
    end = time.time() + t
    buf = b''
    while time.time() < end:
        d = s.read(4096)
        if d:
            buf += d
    return buf


for baud in bauds:
    try:
        s = open_port(baud)
    except Exception as e:
        print(f"[{baud}] open FAILED: {e}")
        continue
    try:
        s.reset_input_buffer()
        if '--break' in sys.argv:
            try:
                s.send_break(0.25)
            except Exception:
                pass
        s.write(b'\r')
        s.flush()
        time.sleep(0.4)
        s.write(b'\x03')  # Ctrl-C
        s.flush()
        time.sleep(0.4)
        s.write(b'\r')
        s.flush()
        data = drain(s, 2.0)
        print(f"[{baud}] {len(data)} bytes -> {data[:400]!r}")
    finally:
        s.close()
    time.sleep(0.3)
