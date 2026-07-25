# Notas de seguridad / Security notes

## Configuración de credenciales

Ningún archivo del repositorio debe contener credenciales reales.

1. Copiar `webcodes/APIs/config.example.php` a `webcodes/APIs/config.php` (ignorado por git)
   y completar los valores, o definirlos como variables de entorno del servidor web:
   `DB_HOST`, `DB_USER`, `DB_PASS`, `DB_NAME`, `SENSOR_API_KEY`, `RECAPTCHA_SECRET`,
   `CONTACT_TO`, `CONTACT_FROM`.
2. En el VPS, `stream_server.py` necesita `STREAM_TOKEN` (token compartido con la cámara).
   Opcionales: `STREAM_BIND`, `STREAM_PORT`, `STREAM_MAX_FRAME_BYTES`.
3. En los sketches de Arduino, reemplazar `TU_SSID`, `TU_PASSWORD`, `TU_API_KEY`,
   `TU_STREAM_TOKEN` y `TU_CLAVE_HMAC` localmente antes de compilar. No commitear esos valores.

## Correcciones aplicadas

- `test_data.php`: inyección SQL (los valores POST se concatenaban en el `INSERT`).
  Ahora usa sentencias preparadas, valida tipos y rangos, exige método POST y una
  clave compartida (`X-Api-Key`), y ya no devuelve el error de MySQL al cliente.
- `system.php` / `test_data.php`: credenciales de BBDD movidas a `config.php`/entorno;
  los errores de conexión se registran en el log en vez de mostrarse.
- `system.php`: los valores de la BBDD se escapan con `htmlspecialchars` antes de
  insertarse en el HTML (XSS almacenado si un dispositivo enviara datos manipulados).
- `enviarCorreo.php`: el correo del remitente se valida con `filter_var` y el nombre se
  limpia de saltos de línea (inyección de cabeceras SMTP); el secreto de reCAPTCHA se
  envía por POST y proviene de la configuración; se validan longitudes y método HTTP.
- `stream_server.py`: el WebSocket aceptaba cualquier conexión de Internet y escribía en
  disco lo que recibiera. Ahora exige `STREAM_TOKEN`, limita el tamaño del frame y
  descarta mensajes que no sean binarios.
- Sketches Arduino: se eliminaron SSID/contraseñas WiFi reales y la clave HMAC de ejemplo.

## Pendiente / recomendado

- **Rotar las contraseñas WiFi** que estuvieron versionadas: siguen en el historial de git
  (`Galaxy A34 5G B4CC`, `Luismi`, `MARI 2.0`, `TRUJILLO 2.4`). Cambiar la contraseña del
  router/hotspot es la única mitigación real.
- `Receptor.ino` usa `client.setInsecure()`: desactiva la validación TLS. Reemplazar por
  `setCACert()` con el certificado del servidor.
- Servir el sitio y la API solo por HTTPS y limitar la frecuencia de peticiones
  (rate limiting) en `enviarCorreo.php` y `test_data.php`.
- Las tablas usan MyISAM y no hay claves foráneas; migrar a InnoDB permitiría integridad
  referencial en `medicion.IdSensor`.
