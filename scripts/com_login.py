import sys, time, serial

PORT = 'COM3'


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


def send(txt, wait=1.5):
    s.write(txt.encode() + b'\r')
    s.flush()
    return drain(wait)


log = []

def show(tag, data):
    t = data.decode('utf-8', 'replace').replace('\r', '')
    print(f'--- {tag} ---')
    print(t)
    log.append(f'--- {tag} ---\n{t}')

show('initial', drain(2.0))
show('enter', send('', 2.0))

# login if prompted
buf = b''
for _ in range(3):
    if b'Username' in buf or b'assword' in buf:
        break
    buf += send('', 1.5)

if b'Username' in buf:
    show('username', send('admin', 2.0))
    show('password', send('award', 3.0))

show('enter2', send('', 2.0))
show('enable', send('enable', 2.0))
show('who', send('show users', 2.0))

s.close()
print('== login sequence done')
