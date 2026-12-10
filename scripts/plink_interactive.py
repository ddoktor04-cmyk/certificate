# -*- coding: utf-8 -*-
# plink_interactive.py <host> <user> <pass> <script.json-ish>
# Керована інтерактивна сесія plink: [(зачекати, надіслати), ...], друкує все, що прийшло.
# Використання: python plink_interactive.py 172.16.1.11 admin award 3 "enable" 3 "show run"
# Аргументи парними: <пауза_сек> <рядок_або_-> ; "-" = нічого не слати, тільки читати.
import subprocess, sys, time, threading, os

HOST, USER, PWD = sys.argv[1], sys.argv[2], sys.argv[3]
HOSTKEY = os.environ.get('PLINK_HOSTKEY',
                         'SHA256:Wjm/TjK6/l4vwKLBQb3/DaAq/vb92M66znAl3v7S5ug')
PLINK = r'C:\Program Files\PuTTY\plink.exe'

args = sys.argv[4:]
steps = []
i = 0
while i < len(args):
    try:
        wait = float(args[i])
    except ValueError:
        wait = 2.0          # якщо пауза не вказана
        steps.append((wait, args[i]))
        i += 1
        continue
    if i + 1 < len(args):
        steps.append((wait, args[i + 1]))
        i += 2
    else:
        steps.append((wait, '-'))
        i += 1

p = subprocess.Popen([PLINK, '-ssh', '-hostkey', HOSTKEY, '-pw', PWD,
                      f'{USER}@{HOST}'],
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT, bufsize=0)

buf = []
lock = threading.Lock()


def reader():
    while True:
        d = p.stdout.read(4096)
        if not d:
            break
        with lock:
            buf.append(d)


threading.Thread(target=reader, daemon=True).start()


def dump(tag):
    with lock:
        data = b''.join(buf)
        buf.clear()
    if data:
        sys.stdout.write(f'----- {tag} -----\n')
        sys.stdout.write(data.decode('utf-8', 'replace'))
        sys.stdout.write('\n')
        sys.stdout.flush()


for wait, cmd in steps:
    time.sleep(wait)
    dump(f'before "{cmd}"')
    if cmd != '-':
        p.stdin.write((cmd + '\r').encode())
        p.stdin.flush()

time.sleep(1)
dump('final')
p.stdin.close()
p.terminate()
