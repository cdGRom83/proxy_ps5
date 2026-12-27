# proxy_ps5

Proxy HTTP/HTTPS en Python para PS5 con firmware `14.00–14.42`.

Al seguir las instrucciones de [BreadJS/elnino](https://github.com/BreadJS/elnino), el proveedor de internet redirigía determinadas peticiones de red, impidiendo que el exploit arrancara. Este script usa la PC como **puente y aduana** entre la consola y la red: desvía únicamente la guía de usuario de PlayStation hacia la IP configurada, mantiene el paso hacia internet y bloquea las actualizaciones de Sony.

## Qué hace

- Redirige `manuals.playstation.net` y sus subdominios hacia `151.80.59.238`, en el mismo puerto.
- Bloqueo de actualizaciones y pruebas de Sony: intercepta los dominios de actualización/comprobación de Sony y las descargas de archivos `.pup`, respondiendo con `403 Forbidden`.
- Retorno a la consola: en HTTP, las peticiones a `127.0.0.1` o `localhost` en los puertos `9021`, `8084`, `18183`, `8888` y `10101` se reenvían a la IP de la consola que hizo la petición.
- Navegación general: permite el resto del tráfico hacia internet mientras el proxy está activo.
- Registro: imprime en la terminal cada conexión desviada, permitida, devuelta o bloqueada.

## Requisitos

- Python 3 (sin dependencias externas).
- Tu PC y la PS5 conectadas a la misma red local (Wi-Fi o cable).

## Uso

Necesitas Python 3 en tu PC, y que la PC y la PS5 estén en la misma red.

### 1. Descarga el script

Guarda `proxy_ps5.py` en una carpeta llamada `PS5` en el Escritorio.

### 2. Busca la IP de tu PC

Presiona `Windows + R`, escribe `cmd`, presiona Enter y ejecuta:

```
ipconfig
```

Anota la "Dirección IPv4".

### 3. Inicia el proxy

En la misma ventana, ejecuta:

```
cd Desktop\PS5
python proxy_ps5.py
```

Debe aparecer: `Proxy escuchando en 0.0.0.0:8080`

Si el Firewall de Windows pregunta, marca solo "Redes privadas" y permite el acceso.

### 4. Configura el proxy en la PS5

Ve a Configuración → Red → Configuración → Configurar conexión a Internet. Selecciona tu red, pulsa Options → Ajustes avanzados:

- DNS: Automático
- Servidor proxy: Usar
- Dirección: la IP del paso 2
- Puerto: `8080`

Es normal que falle la prueba de conexión a Internet.

### 5. Comprueba que funciona

Deja la ventana de CMD (o terminal) visible y entra  en la PS5, abre la "Guía del usuario" (Configuración → Guía y sugerencias). En la PC debe aparecer `[REDIRIGIDO HTTP]` o `[REDIRIGIDO HTTPS]` `manuals.playstation.net -> 151.80.59.238`.

### Para detenerlo

Presiona `Ctrl+C` en la PC y desactiva el proxy en la PS5.

En Linux: usa `hostname -I` para ver la IP y `python3 proxy_ps5.py` para iniciar.


Mientras la PS5 tenga el proxy activado, todo su tráfico depende de este script; si lo cierras, la consola perderá salida a internet hasta que lo vuelvas a ejecutar o desactives el proxy en la configuración de red.

## Limitaciones y notas
- Si cambias de red (otra IP de PC), recuerda actualizar la dirección configurada en la PS5.