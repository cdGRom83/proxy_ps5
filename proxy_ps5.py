import socket
import threading
import select
from urllib.parse import urlsplit

LISTEN_HOST = "0.0.0.0"
LISTEN_PORT = 8080
TARGET_IP = "151.80.59.238"
TARGET_HOST = "manuals.playstation.net"
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
PS5_PORTS = {9021, 8084, 18183, 8888, 10101}
BLOCKED_SUFFIXES = (
    "update.playstation.net",
    "ppr-crl.rnps.dl.playstation.net",
    "ena.net.playstation.net",
    "ps5.np.playstation.net",
    "fus01.ps5.update.playstation.net",
    "envelope2.np.dl.playstation.net",
    "sgst.prod.dl.playstation.net",
    "feature.api.playstation.com",
    "ps5cel.np.dl.playstation.net",
    "urlconfig.api.playstation.com",
    "gs-sec.ww.np.dl.playstation.net",
    "telemetry-console.api.playstation.com",
    # Si quieres cortar también otros dominios de Sony/PlayStation
    # (manuals.playstation.net seguirá redirigiendo porque is_target va primero):
    # "playstation.net",
    # "datarouter.ol.epicgames.com",
    # "sonyentertainmentnetwork.com",
)
  

def is_target(host):
    h = host.lower().rstrip(".")
    return h == TARGET_HOST or h.endswith("." + TARGET_HOST)

def is_blocked(host):
    h = host.lower().strip("[]").rstrip(".")
    return any(h == s or h.endswith("." + s) for s in BLOCKED_SUFFIXES)

def relay(a, b):
    sockets = [a, b]
    try:
        while True:
            r, _, _ = select.select(sockets, [], [], 30)
            if not r:
                break
            for s in r:
                data = s.recv(65536)
                if not data:
                    return
                (b if s is a else a).sendall(data)
    except OSError:
        pass

def handle(client):
    remote = None
    try:
        data = b""
        while b"\r\n\r\n" not in data:
            chunk = client.recv(4096)
            if not chunk:
                return
            data += chunk
            if len(data) > 65536:
                return

        head, rest = data.split(b"\r\n\r\n", 1)
        lines = head.decode("latin1").split("\r\n")
        method, target, version = lines[0].split(" ", 2)

        if method.upper() == "CONNECT":
            host, port_s = target.rsplit(":", 1)
            port = int(port_s)
            if is_target(host):
                dest_host, dest_port = TARGET_IP, port
                print(f"[REDIRIGIDO HTTPS] {host}:{port} -> {dest_host}:{dest_port}")
            elif is_blocked(host):
                print(f"[BLOQUEADO HTTPS] {host}:{port}")
                client.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                return
            else:
                dest_host, dest_port = host, port
                print(f"[PERMITIDO HTTPS] {host}:{port}")

            remote = socket.create_connection((dest_host, dest_port), timeout=10)
            remote.settimeout(None)
            client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            if rest:
                remote.sendall(rest)
            relay(client, remote)
        else:
            u = urlsplit(target)
            host = u.hostname
            port = u.port or 80
            if not host:
                for hline in lines[1:]:
                    if hline.lower().startswith("host:"):
                        hv = hline.split(":", 1)[1].strip()
                        if ":" in hv:
                            host, p = hv.rsplit(":", 1)
                            port = int(p)
                        else:
                            host = hv
                        break
            if not host:
                return

            if is_target(host):
                dest_host, dest_port = TARGET_IP, port
                print(f"[REDIRIGIDO HTTP] {host}:{port}{u.path} -> {dest_host}:{dest_port}")
            elif is_blocked(host):
                print(f"[BLOQUEADO HTTP] {host}:{port}{u.path}")
                client.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                return
            elif u.path.lower().endswith(".pup"):
                print(f"[BLOQUEADO HTTP .pup] {host}:{port}{u.path}")
                client.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                return
            elif host.lower() in LOOPBACK and port in PS5_PORTS:
                dest_host, dest_port = client.getpeername()[0], port
                print(f"[DEVUELTO A PS5 HTTP] {host}:{port}{u.path} -> {dest_host}:{dest_port}")
            elif host.lower() in LOOPBACK:
                print(f"[BLOQUEADO HTTP] {host}:{port}{u.path}")
                client.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                return
            else:
                dest_host, dest_port = host, port
                print(f"[PERMITIDO HTTP] {host}:{port}{u.path}")

            path = u.path or "/"
            if u.query:
                path += "?" + u.query
            new_lines = [f"{method} {path} {version}"]
            for hline in lines[1:]:
                low = hline.lower()
                if not low.startswith("proxy-") and not low.startswith("connection:"):
                    new_lines.append(hline)
            new_lines.append("Connection: close")
            out = ("\r\n".join(new_lines) + "\r\n\r\n").encode("latin1") + rest

            remote = socket.create_connection((dest_host, dest_port), timeout=10)
            remote.settimeout(None)
            remote.sendall(out)
            relay(client, remote)
    except Exception as e:
        print(f"[ERROR] {e}")
    finally:
        if remote:
            remote.close()
        client.close()

def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LISTEN_HOST, LISTEN_PORT))
    srv.listen(50)
    print(f"Proxy escuchando en {LISTEN_HOST}:{LISTEN_PORT} (Ctrl+C para detener)")
    try:
        while True:
            client, _ = srv.accept()
            threading.Thread(target=handle, args=(client,), daemon=True).start()
    except KeyboardInterrupt:
        pass
    finally:
        srv.close()

if __name__ == "__main__":
    main()
