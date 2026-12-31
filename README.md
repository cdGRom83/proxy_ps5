# proxy_ps5 (v2)
Proxy HTTP/HTTPS local en Python para conectar en red local una **PlayStation 5 (firmware `14.00`–`14.42`)** al entorno de [BreadJS/elnino](https://github.com/BreadJS/elnino) cuando tu proveedor de internet (ISP) intercepta el DNS, impidiendo que el desvío  funcione desde la consola.
Redirige `manuals.playstation.net` hacia otro servidor, bloquea una lista de dominios de PlayStation y las descargas HTTP de archivos `.pup`, y deja pasar el resto del tráfico.

## Cambios respecto a la V1

| | V1 | V2.2 |
| :--- | :--- | :--- |
| Filtro | Lista de permitidos (`ALLOWED_SUFFIXES`) | Lista de bloqueados (`BLOCKED_SUFFIXES`) |
| Dominio que no está en la lista | Se bloquea | Se permite |
| Función de filtrado | `is_allowed()` | `is_blocked()` |
| Archivos `.pup` por HTTP | Sin regla propia | Se bloquean aunque el dominio esté permitido |
| Otros puertos locales (`LOOPBACK`) en HTTP | Sin bloqueo específico | Reciben `403 Forbidden` fuera de `PS5_PORTS` (incluye `::1`) |

La redirección de `manuals.playstation.net` y la devolución de los puertos locales de `PS5_PORTS` a la PS5 se mantienen.

## Requisitos

- Python 3 (sin dependencias externas).
- Tu PC y la PS5 conectadas a la misma red local (Wi-Fi o cable).

## Uso

Necesitas Python 3 en tu PC, y que la PC y la PS5 estén en la misma red. Antes de empezar, guarda `proxy_ps5.py` en una carpeta llamada `PS5` en el Escritorio.

### 1. Busca la IP de tu PC

Presiona `Windows + R`, escribe `cmd`, presiona Enter y ejecuta:

```
ipconfig
```

Anota la "Dirección IPv4".

### 2. Inicia el proxy en la computadora

Abre una terminal en la carpeta donde guardaste el script y ejecuta:

* **Windows:**
  ```bash
  python proxy_ps5.py
  ```
* **Linux / macOS:**
  ```bash
  python3 proxy_ps5.py
  ```

Deberías ver este mensaje:
```text
Proxy escuchando en 0.0.0.0:8080 (Ctrl+C para detener)
```
Deja esa ventana abierta mientras uses la PS5.

> **Sugerencia:** si el Firewall de Windows pregunta, marca solo "Redes privadas" y permite el acceso. En Linux con `ufw`: `sudo ufw allow 8080/tcp`.

### 3. Configura el proxy en la PS5

Ve a Configuración → Red → Configuración → Configurar conexión a Internet. Selecciona tu red, pulsa Options → Ajustes avanzados:

- DNS: Automático
- Servidor proxy: Usar
- Dirección: la IP del paso 1
- Puerto: `8080`

Es normal que falle la prueba de conexión a Internet.

### 4. Comprueba que funciona

Deja la ventana de CMD (o terminal) visible y, en la PS5, abre la "Guía del usuario" (Configuración → Guía y sugerencias). En la PC debe aparecer `[REDIRIGIDO HTTP]` o `[REDIRIGIDO HTTPS]` `manuals.playstation.net -> 151.80.59.238`.

### Para detenerlo

Presiona `Ctrl+C` en la PC y desactiva el proxy en la PS5.

En Linux: usa `hostname -I` para ver la IP y `python3 proxy_ps5.py` para iniciar.

Mientras la PS5 tenga el proxy activado, todo su tráfico depende de este script; si lo cierras, la consola perderá salida a internet hasta que lo vuelvas a ejecutar o desactives el proxy en la configuración de red.

## Mensajes en la terminal

| Etiqueta | Significado |
| :--- | :--- |
| `[REDIRIGIDO HTTP]` / `[REDIRIGIDO HTTPS]` | Host coincidente con `TARGET_HOST` enviado a `TARGET_IP`. |
| `[BLOQUEADO HTTP]` / `[BLOQUEADO HTTPS]` | Dominio en `BLOCKED_SUFFIXES` (o `LOOPBACK` HTTP fuera de `PS5_PORTS`) rechazado con `403 Forbidden`. |
| `[BLOQUEADO HTTP .pup]` | Petición HTTP cuya ruta termina en `.pup`, rechazada con `403 Forbidden`. |
| `[DEVUELTO A PS5 HTTP]` | Petición HTTP a `LOOPBACK` en uno de `PS5_PORTS` reenviada a la IP del cliente. |
| `[PERMITIDO HTTP]` / `[PERMITIDO HTTPS]` | Tráfico general reenviado sin cambios de destino. |
| `[ERROR]` | Falló la conexión o el formato de la petición atendida. |

## Advertencias y limitaciones

* **Úsalo solo en una red local de confianza:** no tiene autenticación. Cualquier dispositivo en tu LAN puede usarlo y, como esta versión no valida `LOOPBACK` en `CONNECT` (HTTPS), podría alcanzar servicios locales de tu computadora por túnel HTTPS.
* **Confía en `TARGET_IP`:** es un servidor externo; verifica que sea la dirección que quieres usar antes de ejecutarlo.
* **La lista de bloqueo no es definitiva:** puede no cubrir todos los dominios de actualización o telemetría de Sony, y el filtro `.pup` solo actúa sobre HTTP (no sobre HTTPS).

## Notas de uso responsable

Proyecto creado con fines educativos, de aprendizaje en redes y pruebas controladas en entorno local.

## Créditos

* Gemini
* Daniel (`cdGRom83`)
* Claude
