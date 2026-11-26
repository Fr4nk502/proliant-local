# 🏆 Guía de Arquitectura Avanzada: El 1% de Élite

Esta guía detalla los pasos para elevar el servidor ProLiant de un estado "operativo" a un estándar de "misión crítica".

## 1. Gestión iLO (Integrated Lights-Out)

El ProLiant tiene una computadora miniatura dentro (chip iLO) que funciona incluso si el servidor está apagado o el sistema Ubuntu se congela.

- **¿Solo tienes 1 puerto de red?** Los modelos pequeños usan un **"Shared Network Port"**. El iLO compartirá el cable de tu red principal, pero tendrá su propia IP virtual (**IPMI v2.0 detectado**).
- **Configuración:** Entra a la BIOS (F9 o F10 al arrancar) y busca "IPMI" o "iLO Configuration". Asegúrate de que el puerto esté en modo **"Shared"**.
- **Acceso:** Asígnale una IP estática diferente a la de Ubuntu para poder entrar desde el navegador de tu computadora local.
  - _Cómo elegir una IP segura:_ Mira la IP de tu servidor (`hostname -I`)
    1. Tu servidor está en `172.16.11.202`. Buscamos una libre cerca.
    2. Confirmado: `172.16.11.221` está libre (probado con `ping`). Es una excelente opción.
    3. Mejor aún: Revisa tu router y elige una fuera del rango DHCP (ej: `172.16.11.10` suele ser seguro).
- **Utilidad (Cómo usarlo):**
  1.  **Entrada:** Desde tu PC local, abre el navegador y ve a `https://172.16.11.221`.
  2.  **Credenciales:** Usa el usuario `Administrator`. Si no tienes la etiqueta:
      - **Reseteo desde Ubuntu:** Ejecuta `sudo ipmitool user set password 2 "TuNuevaClave"` (El ID 2 suele ser el administrador).
      - **Reseteo desde BIOS:** Reinicia y entra a la utilidad de iLO (normalmente F8) para sobreescribir el usuario y clave sin la anterior.
  3.  **Funciones Clave:**
      - **Remote Console:** Podrás ver la pantalla del servidor como si estuvieras allí. Útil si Ubuntu no arranca.
      - **Power Management:** Botón de encendido/apagado/reinicio virtual.
      - **System Health:** Gráficas de temperatura, revoluciones de ventiladores y estado de salud de cada disco.

## 2. Monitoreo Proactivo (Uptime Kuma)

No esperes a que un cliente te diga que la web no carga.

- **Recomendación:** Instalar **Uptime Kuma** (como contenedor Docker).
- **Qué hace:** Revisa cada 60 segundos si tus apps (`lapalma`, `azulinc`) responden.
- **Alertas:** Configúralo para que te mande un mensaje por **Telegram** o **WhatsApp** (vía webhook) si algo falla.

## 3. Backups "Off-Site" (Copia Externa)

Un backup en el mismo disco duro no es un backup, es una copia frágil.

- **Estrategia:** Usa una herramienta como **Rclone**.
- **Flujo:** `pg_dump` (Backup local) -> `rclone copy` -> **Google Drive / Dropbox / S3**.
- **Frecuencia:** Automatízalo con un `crontab` para que se ejecute a las 3:00 AM diariamente.

## 4. Plan de Recuperación ante Desastres (DRP)

Si el servidor se quema hoy, tu DRP es la lista de "pasos de emergencia":

1.  **Hardware Nuevo:** Tener un PC/Servidor de repuesto.
2.  **Infraestructura como Código:** Guardar tus archivos `docker-compose.yml` y esta carpeta de guías en un repositorio de **GitHub**.
3.  **Restauración:**
    - Instalar Docker.
    - `git clone` de tu repo de configuración.
    - Descargar el último backup `.sql` de la nube.
    - `docker compose up -d` y restaurar SQL.

## 5. Auditoría de Seguridad Periódica (Auditd + AIDE)

Lo que hicimos hoy no debe ser una excepción.

- **Rutina Mensual:**
  1.  Correr `sudo aide --check`.
  2.  Investigar cambios sospechosos.
  3.  Si todo es legal: `sudo aide --update` y rotar bases de datos.
  4.  Revisar `aureport --auth` para ver si hubo intentos fallidos de entrada de extraños.

---

> [!IMPORTANT]
> El objetivo de esta guía no es complicarte la vida, sino darte **paz mental**. Un sistema que se cuida solo te permite dormir tranquilo.
