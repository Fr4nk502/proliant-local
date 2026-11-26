# Auditoría del servidor proliant — 7 de octubre de 2026

> **Estado: pendiente por decisión del usuario (7/10/2026). Retomar la semana siguiente a CyberDays (26–30/10/2026).** Por dónde empezar: respaldos automáticos y cierre de los puertos de Docker.

Auditoría **de solo lectura** hecha desde la sesión de `fr4nk` (con `sudo`), con el objetivo de preparar el servidor para alojar aplicaciones de producción de la empresa. No se cambió nada.

**Alcance:** sistema operativo, usuarios y acceso, SSH, red y cortafuegos, Docker y contenedores, secretos, registro y endurecimiento, disco/respaldos/capacidad. **No se auditó:** el código de las aplicaciones, las contraseñas de las bases de datos, la configuración de Cloudflare (el token del túnel es secreto y no se abrió), el contenido de los `.env` ni la red de la empresa.

---

## 1. Qué está bien
- Ubuntu 24.04.5 LTS (soporte estándar hasta abril 2029) con actualizaciones de seguridad automáticas y ESM activo.
- Acceso SSH con **clave pública + MFA (Google Authenticator)**, `root` sin acceso, sin contraseñas vacías, `fail2ban` activo, **0 intentos fallidos** de SSH en 24 h, Tailscale como vía principal.
- AppArmor activo (23 perfiles en modo enforce), `auditd` activo, reloj sincronizado (zona America/Guatemala), `journald` persistente.
- Contenedores con `restart: always`; `postgres_maestro` con límite de 4 GB; ningún contenedor monta `docker.sock` ni es privilegiado.
- Capacidad de sobra: carga ~0,01, RAM usada ~4 %, disco al 8 %.
- Ya hay monitoreo de latidos (Healthchecks), watchdog de hardware probado y respaldo de la base de promociones con copia manual fuera.

## 2. Hallazgos y gravedad

### 🔴 Alta
| # | Hallazgo | Evidencia | Riesgo |
|---|---|---|---|
| A1 | **No hay respaldos fuera del servidor.** | Sin cron/timer de respaldos; 1 solo disco, **sin RAID**; LVM sin espacio libre (no se pueden hacer snapshots). SSD de consumo con **89 apagados inesperados**. | Un fallo del disco pierde: promociones, `lapalma-tv` (datos y uploads), `garantias_pruebas.db`, `postgres_maestro`, configuración, todos los `.env`. |
| A2 | **Puertos de Docker abiertos a toda la red local, saltándose UFW.** | Probado desde la LAN: **5432 (PostgreSQL), 5000 (web `sync_stock`), 3001 y 3005 responden**. Docker publica en `0.0.0.0` y sus reglas (`DOCKER` / `DNAT`) se evalúan antes que UFW; `DOCKER-USER` está vacío. La regla UFW que limita el 5000 a `172.16.8.0/21` **no tiene efecto**. | Cualquier equipo de la LAN puede intentar entrar a PostgreSQL y a las apps. La web de `sync_stock` usa BasicAuth por **HTTP sin cifrar**: las credenciales viajan en claro. |
| A3 | **Hardware sin redundancia y fuera de soporte.** | ProLiant ML150 G5 (2009, BIOS O17 de 2009), fuente única **sin monitoreo**, sin LO100i (sin reinicio remoto), UPS pequeño sin conexión de datos, 8 incidentes en 6 semanas. | Un fallo de fuente/placa deja todo caído sin forma de recuperar a distancia; microcódigo de CPU sin parches (Spectre y similares). |
| A4 | **Mezcla de servicios personales y de la empresa, con acceso desde Internet.** | Usuario `azulinc` (Docker rootless propio, 4 contenedores) incluye un túnel `cloudflared` que expone servicios desde la red de la empresa a Internet; `fr4nk` está en los grupos `docker` y `lxd` (equivalen a root) y tiene `sudo ... NOPASSWD` hacia `azulinc`; un solo administrador. | Si el servidor pasa a producción de la empresa, TI y la dirección necesitan conocer y aprobar qué corre en él y qué se publica fuera. Un servicio personal comprometido puede afectar a los de la empresa y viceversa. |

### 🟠 Media
| # | Hallazgo | Evidencia |
|---|---|---|
| M1 | **Secretos con permisos amplios.** | Todos los `.env` están en modo `644` (legibles por cualquiera con acceso al directorio) y `postgres_master/.env` en `664`; `lapalma-tv/docker-compose.yml` lleva contraseñas escritas. Lo mitiga que `/opt/lapalma` es `700`. |
| M2 | **Contenedores sin endurecer.** | Todos corren como `root`, sin `healthcheck`, sin límites de memoria/CPU (salvo Postgres). Sin rotación de logs (`json-file` sin `max-size`; hoy solo 0,7 MB, pero crece sin límite). Imágenes con etiqueta flotante (`postgres:16-alpine`), compiladas en el propio servidor. |
| M3 | **Monitoreo limitado.** | Solo hay latidos y comprobaciones propias. No hay alertas de disco, memoria, CPU, certificados ni temperaturas; `auditd` solo tiene 3 reglas; AIDE está pausado hasta el 23/10. |
| M4 | **SSH más abierto de lo necesario.** | `X11Forwarding yes`, `PasswordAuthentication yes` (lo mitiga `AuthenticationMethods publickey,keyboard-interactive`), `MaxAuthTries 6`, MACs débiles permitidos (`hmac-sha1`, `umac-64`), sin `ClientAlive`; el puerto 22 admite a cualquiera de la LAN, no solo de `172.16.11.0/24` y Tailscale. |
| M5 | **Actualizaciones.** | 5 paquetes pendientes; las actualizaciones automáticas no reinician (`Automatic-Reboot false`) y los parches de kernel exigen reinicio; Livepatch está desactivado; BIOS de 2009 sin actualizar. |
| M6 | **Despliegue manual y sin retorno atrás.** | `rsync` + `docker compose up --build` en el servidor; sin CI, sin entorno de pruebas, sin etiquetas de versión, sin plan de restauración documentado más allá de las guías. |

### 🟡 Baja
- **Reglas UFW obsoletas:** 24 reglas abren 80/443 a rangos de Cloudflare, pero **nada escucha** en esos puertos.
- **Servicios innecesarios:** `udisks2`, `upower`, `ModemManager`; `postfix` falla en cada arranque (sin configuración).
- **Dos demonios de Docker** (el normal y el rootless de `azulinc`): doble mantenimiento y doble superficie.
- **Ruido en el registro:** ~213 bloqueos UFW al día de difusiones multicast.
- **Túnel de Cloudflare:** el registro de `azulinc-tunnel` repite cada hora un error de DNS (`cfd-features.argotunnel.com`); no es grave, pero indica que el DNS del contenedor falla a ratos.
- `hermes-lab` aparece sin conexión en Tailscale (la laptop se apagó o perdió la red).

---

## 3. Plan recomendado

### Fase 0 — Esta semana (antes de CyberDays, 19/10)
1. **Respaldos automáticos cifrados fuera del servidor** (laptop por Tailscale + Google Drive o equivalente) de: `promociones.db`, `garantias_pruebas.db`, `lapalma-tv/data` y `uploads`, volcado `pg_dump` de `postgres_maestro`, los `.env` y la configuración del servidor. Probar una restauración real. (≈ 150 MB en total.)
2. **Cerrar la exposición de Docker:** publicar solo en `127.0.0.1` (o en la IP de Tailscale) los puertos que no necesite la LAN —empezando por **5432**— y dejar el 5000 accesible solo desde la subred permitida con reglas en `DOCKER-USER`. *Antes de cerrarlos hay que comprobar quién se conecta hoy a cada puerto, para no romper nada.* Poner la web de `sync_stock` detrás de TLS.
3. `chmod 600` en todos los `.env` y mover las contraseñas del compose de `lapalma-tv` a su `.env`.
4. Averiguar la capacidad y la edad de la batería del UPS (y conectarlo por USB para monitorearlo).

### Fase 1 — Antes del 14/10 (punto de decisión) y hasta el final del evento
5. Si hay otro congelamiento, instalar el segundo nivel del watchdog (prueba de disco).
6. Añadir a todos los contenedores `healthcheck`, límites de RAM/CPU y rotación de logs (`max-size`, `max-file`) en `/etc/docker/daemon.json` (requiere reiniciar Docker: hacerlo en una ventana acordada).
7. Alertas de disco, memoria y temperaturas hacia Healthchecks o similar.
8. Endurecer SSH (`X11Forwarding no`, `MaxAuthTries 3`, MACs modernos, `ClientAliveInterval`, acceso solo desde Tailscale y la subred de oficina).

### Fase 2 — Después de CyberDays (octubre–noviembre)
9. **Decidir el destino del proliant.** Mi recomendación honesta: **no debería ser el único anfitrión de aplicaciones de producción de la empresa**. Tiene 17 años de antigüedad, una sola fuente, un solo disco de consumo y sin gestión remota. Opciones: (a) reemplazarlo por un equipo moderno con RAID 1 de SSD y UPS con conexión de datos; (b) mover las aplicaciones críticas a un VPS o a un servicio en la nube y dejar el proliant para desarrollo, pruebas y respaldo. (c) Si se queda, tener un **equipo idéntico o equivalente en frío** y una guía de restauración ensayada.
10. **Separar lo personal de lo de la empresa:** sacar los proyectos personales (y su túnel a Internet) del servidor antes de que pase a producción, o presentarlos formalmente a TI y a la dirección. Un servidor de producción necesita un propietario conocido, un acuerdo de qué se publica y una segunda persona con acceso de emergencia.
11. Un proceso de despliegue reproducible: imágenes versionadas, CI desde Git, entorno de pruebas, y una ventana mensual de parches con reinicio.
12. Documentar un **runbook**: arquitectura, accesos, respaldos y restauración, qué hacer ante un corte y a quién llamar.

## 4. Qué haría falta para decir «listo para producción»
Respaldos probados (con RPO/RTO definidos), sin servicios expuestos de más, monitoreo con alertas que lleguen a una persona de guardia, hardware con redundancia mínima (RAID, UPS monitoreado), ventana de parches, despliegues reproducibles, accesos revisados, y la aprobación formal de TI y de la dirección.

---

## 5. Contexto físico y de energía (aportado por el usuario el 8/10/2026)
- El **6/10/2026 (~14:32–14:46)** el servidor se movió de debajo del escritorio del usuario al **pequeño cuarto de servidores** de la empresa. Después del cambio los ventiladores giran más rápido y el aire de entrada marca 26 °C (antes 22–24 °C): el cuarto es más cálido; revisar su ventilación.
- Tras el cambio el servidor recibe **muchas menos difusiones de red** (bajó de ~1 cada 20 s a unas pocas por hora): está en otra boca/segmento del switch. Misma subred y puerta de enlace; sin impacto.
- **El edificio no tiene planta de emergencia** y en Guatemala los cortes y las microinterrupciones son habituales. Hubo un corte el 6/10 (choque contra un poste) y la reparación del poste ya se hizo; desde el arranque de las 14:46 del 6/10 el servidor **no se reinició** (si el corte programado ocurrió, el UPS pequeño o la duración corta lo cubrieron; pendiente de confirmar con el usuario).
- **Recomendaciones de energía derivadas:** (1) UPS con **conexión de datos (USB o red)** y software NUT para un **apagado ordenado automático** al bajar la batería; (2) dimensionarlo con el consumo real del servidor (estimado 200–300 W) para ≥ 15–30 min; (3) fijar la política del BMC `chassis policy always-on` para que el servidor **vuelva a encenderse solo** cuando regrese la luz tras un apagado ordenado del UPS (hoy la política es «restaurar el estado anterior», que lo dejaría apagado); (4) protección contra sobretensiones y revisión de tierra y del circuito del cuarto (no compartir con aire acondicionado ni motores); (5) para producción de la empresa, tratar la energía como **riesgo documentado**: sin planta, las aplicaciones críticas deberían vivir fuera (nube) o aceptar caídas planificadas con apagado ordenado.

