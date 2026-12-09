import time, serial

def try_open(baud, wait=0.0):
    try:
        s = serial.Serial('COM3', baud, timeout=0.3, write_timeout=2,
                          dsrdtr=False, rtscts=False, xonxoff=False)
        return s
    except Exception as e:
        return e

for i in range(12):
    for baud in (9600, 115200):
        r = try_open(baud)
        if isinstance(r, serial.Serial):
            print(f'[{i}] OPEN @ {baud} OK')
            # try to switch to 9600
            try:
                r.baudrate = 9600
                print(f'    -> baud set to 9600 OK')
            except Exception as e:
                print(f'    -> baud change FAILED: {e}')
            r.reset_input_buffer()
            time.sleep(1.0)
            data = r.read(500)
            print(f'    -> read {len(data)} bytes: {data[:200]!r}')
            r.close()
            raise SystemExit(0)
        else:
            print(f'[{i}] {baud} failed: {type(r).__name__}')
    time.sleep(2)
print('giving up')
