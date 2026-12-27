# Proxy para la PS5: la consola manda su tráfico a esta PC
# y este programa decide qué hacer: redirigir, permitir o bloquear.
#
# Librerías: socket = conexiones de red, threading = atender varios a la vez,
# select = saber quién envió datos, urlsplit = separar una URL en partes.
import socket
import threading
import select
from urllib.parse import urlsplit

# Dónde escucha el proxy. 0.0.0.0 = en todas las redes de esta PC.
LISTEN_HOST = "0.0.0.0"
LISTEN_PORT = 8080
# Cuando la PS5 pida TARGET_HOST, se le manda a TARGET_IP.
TARGET_IP = "151.80.59.238"
TARGET_HOST = "manuals.playstation.net"
# Lista de sitios permitidos (incluye sus subdominios).
# Lo que no esté aquí se bloquea.
ALLOWED_SUFFIXES = (
    "151.80.59.238",
    "45.56.67.85",
    "github.io",
    "vikingfile.com",
    "vik1ngf1le.online",
    "challenges.cloudflare.com",
    "static.cloudflareinsights.com",
    "yamaexchange.com",
    "azrlxogjufguy.website",
    "usrpubtrck.com",
    "cloudflareinsights.com",
    "raw.githubusercontent.com",
)


# ¿Es el manual de PlayStation (o un subdominio)?
def is_target(host):
    h = host.lower().rstrip(".")
    return h == TARGET_HOST or h.endswith("." + TARGET_HOST)

# ¿Está en la lista de permitidos?
def is_allowed(host):
    h = host.lower().strip("[]").rstrip(".")
    return any(h == s or h.endswith("." + s) for s in ALLOWED_SUFFIXES)

# Puente: lo que llega de un lado se reenvía al otro.
# Se cierra si alguien corta o pasan 30 s sin datos.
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

# Atiende UNA conexión de la PS5.
def handle(client):
    remote = None
    try:
        # 1. Leer hasta el fin de los encabezados (línea vacía), máximo 64 KB.
        data = b""
        while b"\r\n\r\n" not in data:
            chunk = client.recv(4096)
            if not chunk:
                return
            data += chunk
            if len(data) > 65536:
                return

        # 2. Separar la primera línea: método, destino y versión HTTP.
        head, rest = data.split(b"\r\n\r\n", 1)
        lines = head.decode("latin1").split("\r\n")
        method, target, version = lines[0].split(" ", 2)

        # 3a. HTTPS: la PS5 pide un túnel. El contenido va cifrado,
        #     así que el proxy solo ve el nombre y el puerto.
        if method.upper() == "CONNECT":
            host, port_s = target.rsplit(":", 1)
            port = int(port_s)
            if is_target(host):
                dest_host, dest_port = TARGET_IP, port
                print(f"[REDIRIGIDO HTTPS] {host}:{port} -> {dest_host}:{dest_port}")
            elif is_allowed(host):
                dest_host, dest_port = host, port
                print(f"[PERMITIDO HTTPS] {host}:{port}")
            else:
                print(f"[BLOQUEADO HTTPS] {host}:{port}")
                client.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                return

            # Conectar al destino, avisar a la PS5 y dejar pasar los datos.
            remote = socket.create_connection((dest_host, dest_port), timeout=10)
            remote.settimeout(None)
            client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            if rest:
                remote.sendall(rest)
            relay(client, remote)
        else:
            # 3b. HTTP normal (sin cifrar): aquí sí se ve la ruta completa.
            u = urlsplit(target)
            host = u.hostname
            port = u.port or 80
            # Si la URL no traía el sitio, buscarlo en el encabezado Host.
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
            elif is_allowed(host):
                dest_host, dest_port = host, port
                print(f"[PERMITIDO HTTP] {host}:{port}{u.path}")
            # Si piden "localhost" en estos puertos, se refieren a la propia PS5:
            # se les devuelve a la IP de la consola.
            elif host.lower().strip("[]") in ("127.0.0.1", "localhost") and port == 9021:
                dest_host, dest_port = client.getpeername()[0], port
                print(f"[DEVUELTO A PS5 HTTP] {host}:{port}{u.path} -> {dest_host}:{dest_port}")
            elif host.lower().strip("[]") in ("127.0.0.1", "localhost") and port == 8084:
                dest_host, dest_port = client.getpeername()[0], port
                print(f"[DEVUELTO A PS5 HTTP] {host}:{port}{u.path} -> {dest_host}:{dest_port}")
            elif host.lower().strip("[]") in ("127.0.0.1", "localhost") and port == 18183:
                dest_host, dest_port = client.getpeername()[0], port
                print(f"[DEVUELTO A PS5 HTTP] {host}:{port}{u.path} -> {dest_host}:{dest_port}")
            elif host.lower().strip("[]") in ("127.0.0.1", "localhost") and port == 8888:
                dest_host, dest_port = client.getpeername()[0], port
                print(f"[DEVUELTO A PS5 HTTP] {host}:{port}{u.path} -> {dest_host}:{dest_port}")
            elif host.lower().strip("[]") in ("127.0.0.1", "localhost") and port == 10101:
                dest_host, dest_port = client.getpeername()[0], port
                print(f"[DEVUELTO A PS5 HTTP] {host}:{port}{u.path} -> {dest_host}:{dest_port}")

            else:
                print(f"[BLOQUEADO HTTP] {host}:{port}{u.path}")
                client.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                return

            # 4. Reescribir la petición: solo la ruta, sin encabezados del proxy,
            #    y cerrar la conexión al terminar.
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
    # Si algo falla, se muestra el error y siempre se cierran las conexiones.
    except Exception as e:
        print(f"[ERROR] {e}")
    finally:
        if remote:
            remote.close()
        client.close()

# Arranca el servidor.
def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LISTEN_HOST, LISTEN_PORT))
    srv.listen(50)
    print(f"Proxy escuchando en {LISTEN_HOST}:{LISTEN_PORT} (Ctrl+C para detener)")
    # Cada conexión nueva se atiende en su propio hilo. Ctrl+C para salir.
    try:
        while True:
            client, _ = srv.accept()
            threading.Thread(target=handle, args=(client,), daemon=True).start()
    except KeyboardInterrupt:
        pass
    finally:
        srv.close()

# Ejecutar main() solo si corres este archivo directamente.
if __name__ == "__main__":
    main()