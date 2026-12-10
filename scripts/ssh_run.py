# -*- coding: utf-8 -*-
# ssh_run.py <host> <user> <pass> <out-file> <cmd> [cmd...]
# SSH-сесія через plink з обробкою пагінатора --More-- і terminal length 0.
import subprocess, sys, time, threading, os

HOST, USER, PWD, OUT = sys.argv[1:5]
CMDS = sys.argv[5:]
HOSTKEY = os.environ.get(
    'PLINK_HOSTKEY',
    'SHA256:Wjm/TjK6/l4vwKLBQb3/DaAq/vb92M66znAl3v7S5ug')
PLINK = r'C:\Program Files\PuTTY\plink.exe'

p = subprocess.Popen([PLINK, '-ssh', '-hostkey', HOSTKEY, '-pw', PWD,
                      f'{USER}@{HOST}'],
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT, bufsize=0)
buf, lock = [], threading.Lock()


def reader():
    while True:
        d = p.stdout.read(4096)
        if not d:
            break
        with lock:
            buf.append(d)


threading.Thread(target=reader, daemon=True).start()


def read_for(sec, handle_more=True):
    end = time.time() + sec
    out = b''
    while time.time() < end:
        with lock:
            if buf:
                out += b''.join(buf)
                buf.clear()
        if handle_more and b'--More--' in out:
            p.stdin.write(b' ')
            p.stdin.flush()
            out = out.replace(b'--More--', b'')
            end = time.time() + sec
        time.sleep(0.15)
    return out.decode('utf-8', 'replace')


log = [read_for(4)]

# вимкнути пагінатор
p.stdin.write(b'terminal length 0\r')
p.stdin.flush()
log.append(read_for(3))

for c in CMDS:
    p.stdin.write((c + '\r').encode())
    p.stdin.flush()
    log.append(f'\n===== {c} =====\n' + read_for(12))

p.stdin.write(b'exit\r')
p.stdin.flush()
time.sleep(1)
try:
    p.terminate()
except Exception:
    pass

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(log))
print('written', OUT)
