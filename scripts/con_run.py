# -*- coding: utf-8 -*-
# con_run.py -- робота з консоллю COM3 (CH340, 9600 8N1)
# Обхід PermissionError(13)/ERROR_GEN_FAILURE(31): спочатку `mode COM3 ...`,
# потім відкрити порт на 115200 і одразу перекласти на 9600.
# Використання: python con_run.py [--login user pass] cmd1 cmd2 ...
# Кожна команда читає відповідь, доки вихід не стихне на 0.7 с.
import subprocess, sys, time, serial

ENC = 'utf-8'


def open_port():
    subprocess.run(['cmd', '/c', 'mode', 'COM3', 'baud=9600', 'parity=n',
                    'data=8', 'stop=1', 'to=off'], capture_output=True)
    for _ in range(6):
        try:
            s = serial.Serial('COM3', 115200, timeout=0.3, write_timeout=5,
                              dsrdtr=False, rtscts=False, xonxoff=False)
            s.baudrate = 9600
            return s
        except Exception as e:
            print('open retry:', e, file=sys.stderr)
            time.sleep(2)
    raise SystemExit('cannot open COM3')


def read_quiet(s, idle=0.7, maxwait=25.0):
    out = b''
    last = time.time()
    end = time.time() + maxwait
    while time.time() < end:
        d = s.read(4096)
        if d:
            out += d
            last = time.time()
        elif time.time() - last >= idle:
            break
    return out.decode(ENC, 'replace')


def send(s, line, idle=0.7, maxwait=25.0):
    s.write((line + '\r').encode(ENC, 'replace'))
    s.flush()
    return read_quiet(s, idle, maxwait)


def main():
    args = sys.argv[1:]
    user = pwd = None
    outfile = None
    while args and args[0] in ('--login', '--out'):
        if args[0] == '--login':
            user, pwd = args[1], args[2]
            args = args[3:]
        else:
            outfile = args[1]
            args = args[2:]

    s = open_port()
    time.sleep(0.3)
    s.reset_input_buffer()

    # прокинути порожній рядок, щоб побачити промпт
    boot = send(s, '', idle=1.0, maxwait=6.0)
    if boot:
        print(boot, end='')

    out = []

    def emit(t):
        print(t, end='')
        out.append(t)

    emit(boot)

    if user:
        buf = boot
        if 'Username' in buf or 'username' in buf:
            r = send(s, user, idle=1.0, maxwait=10.0)
            emit(r)
            buf += r
        if 'Password' in buf or 'password' in buf:
            r = send(s, pwd, idle=1.0, maxwait=10.0)
            emit(r)
            buf += r

    for c in args:
        emit(f'>>> {c}\n')
        emit(send(s, c, idle=1.2, maxwait=45))
    s.close()

    if outfile:
        with open(outfile, 'w', encoding='utf-8') as f:
            f.write(''.join(out))
        print(f'[saved {outfile}]', file=sys.stderr)


if __name__ == '__main__':
    main()
