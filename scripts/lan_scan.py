import socket, concurrent.futures

nets = ['192.168.1.', '172.16.0.']
ports = [22, 23, 80, 443, 445, 8080, 8443]


def probe(item):
    host, port = item
    try:
        s = socket.create_connection((host, port), timeout=0.5)
    except Exception:
        return None
    out = b'(open, no banner)'
    try:
        s.settimeout(1.0)
        if port in (22, 23):
            try:
                out = s.recv(250) or out
            except Exception:
                pass
        else:
            s.sendall(b'GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')
            try:
                out = s.recv(400) or out
            except Exception:
                pass
    finally:
        s.close()
    return (host, port, out)


items = [(f'{n}{i}', p) for n in nets for i in range(1, 255) for p in ports]
with concurrent.futures.ThreadPoolExecutor(max_workers=400) as ex:
    for r in ex.map(probe, items, chunksize=16):
        if r:
            print(f'{r[0]}:{r[1]} -> {r[2][:300]!r}')
print('done')
