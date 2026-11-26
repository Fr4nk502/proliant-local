# 🛡️ Guía de Implementación Definitiva: Seguridad Avanzada (Nivel Enterprise)

Este documento registra los hitos exactos logrados hoy en la segunda ronda de "Hardening" del servidor HP ProLiant de Ferretería La Palma. Las medidas adicionales aplicadas elevan la infraestructura al nivel operativo "Big Tech".

---

## 📅 Resumen de lo Logrado Hoy

Llevamos la seguridad más allá de un simple firewall. Las herramientas instaladas funcionan como sensores militares dentro del sistema:

### 1. Parcheo de Vulnerabilidades Automático (Unattended-Upgrades)

- **Tecnología:** Unattended-Upgrades (Nativo APT / Debian)
- **Estado (Octubre 2026):** Se retiró `canonical-livepatch` y `snapd` debido a que las actualizaciones en caliente de Livepatch y los montajes SquashFS generaban bloqueos de E/S en el controlador SAS legacy de 2008. La seguridad de parches críticos se gestiona de forma 100% nativa y estable mediante `unattended-upgrades` de APT.

### 2. Auditoría Forense a Nivel de Kernel (Auditd)

- **Tecnología:** Demonio `auditd`
- **Qué hicimos:** Instalamos una "caja negra" directamente al núcleo (Kernel) de Linux.
- **Monitoreo Activo:** El Kernel ahora vigila matemáticamente los tres archivos más peligrosos: `/etc/shadow` (contraseñas), `/etc/passwd` (usuarios) y `sshd_config` (conexiones remotas). Ningún usuario que consiga acceso al sistema puede tocar esos archivos sin ser registrado en piedra y en tiempo real.

### 3. Sistema Detector de Intrusiones - HIDS (AIDE)

- **Tecnología:** Advanced Intrusion Detection Environment (AIDE)
- **Qué hicimos:** Al ejecutar `aideinit`, la inteligencia del programa escaneó cada milímetro de tu disco duro y tomó la huella digital criptográfica de todos los programas instalados.
- **Funcionamiento:** Todas las madrugadas, AIDE compara al servidor en vivo contra su huella digital inicial "limpia". Si un hacker infecta secretamente un programa legítimo (ej. modificar cómo funciona el programa `ls` para esconder sus virus), AIDE detectará la discrepancia molecular y lo delatará de inmediato.

### 4. Autenticación Multifactor Extrema (MFA)

- **Tecnología:** Google Authenticator (TOTP) + Módulo PAM de Linux.
- **Qué hicimos:** Reconfiguramos por completo el flujo de inicio de sesión de SSH. Un ataque a tu servidor ahora requiere evadir la red de Cloudflare, saber que SSH vive sobre una red privada (Tailscale), poseer tu disco duro físico o llave para extraer la Llave Privada Asimétrica (RSA/Ed25519)... Y adicionalmente a todo eso, obligatoriamente ahora requiere **sincronización biométrica con tu celular**.
- **Reglas Aplicadas:** Se bloquean códigos repetidos, hay margen estricto de máximo 30 segundos, y si alguien introduce mal el código del celular 3 veces por fuerza bruta, es bloqueado del propio módulo (`Rate-Limiting`).

---

---

## ⚠️ PENDIENTE: Configuración de Alertas por Correo Electrónico (Mail Transfer Agent)

Tenemos a dos guardianes formidables (AIDE para virus silenciosos, y Fail2ban para atacantes de fuerza brutal en tu "puerta frontal" SSH).

Actualmente los guardianes vigilan perfectamente, pero sus alertas se quedan silenciadas o escritas en documentos de texto invisibles dentro del servidor (Logs). Para cerrar este círculo virtuoso de seguridad de forma definitiva, debemos configurar el servidor para que te mande notificaciones directas a tu buzón de entrada.

### Pasos Futuros Necesarios para Configurar esta Arma:

#### Paso 1: Configurar el Motor de Envíos (Postfix)

> Actualmente Postfix está instalado en la máquina `proliant` en modo "Apagado" (Headless) como configuramos vía AIDE.  
> _Qué hay que hacer:_ Se debe reconfigurar Postfix usando `dpkg-reconfigure postfix` seleccionando la opción **"Internet con smarthost"** o **"Internet Site"** (dependiendo de la arquitectura), y vincularlo obligatoriamente al sistema de transporte seguro SSL.

#### Paso 2: Unir Postfix con un Gestor de Correo Profesional (SMTP Relay)

> Ningún servidor nuevo e independiente al que se le abra el correo logra enviar correos a cuentas `@gmail.com` o `@outlook.com` sin que estos sistemas corporativos lo arrojen directamente a Spam o decidan rechazar el paquete y cerrarle la conexión.
> _Qué hay que hacer:_ Se necesita configurar una Relay SMTP. Consiste en generar una API Key y enlazar gratis un servicio como **SendGrid**, **Mailgun** o incluso hacer un _"App Password"_ de **Gmail** o Workspace.
> Postfix tomará la alerta, y se la inyectará silenciosamente de forma encriptada y autorizada a ese cliente de SMTP, y Google te mandará el correo formalmente.

#### Paso 3: Dirigir las Alertas (AIDE y Fail2ban)

> Una vez que el conducto de correos es oficial y no es considerado Spam:
>
> - **En AIDE:** Hay que modificar el archivo `cron` diario (`/etc/cron.daily/dailyaidecheck`) y asegurarnos que detecte los cambios en la bandera `MAILTO=tuscorreos@empresa.com`.
> - **En Fail2ban:** Hay que editar el archivo `/etc/fail2ban/jail.local`, y en la sección global `[DEFAULT]` redefinir la alerta universal. Cambiar la línea `action = %(action_)s` para que suba agresivamente al nivel `action = %(action_mwl)s` (bloqueo por Firewall + envío de correo con las líneas de Whois y evidencias adjuntas del atacante directamente a tu mail de admin `destemail = fr4nk@...`).

Cuando tengamos listas las cuentas de correo dedicadas de operaciones y las contraseñas de aplicaciones "App Passwords", podemos atacar este pendiente.

---

## ⚠️ PENDIENTE: Copias de Seguridad Geográficas (Off-Site Backups)

Tener el servidor blindado a nivel software no nos exime de catástrofes físicas (incendios, robos, sobrecargas eléctricas o fallas irrecuperables de disco duro). Debemos garantizar la supervivencia de los datos de Ferretería La Palma pase lo que pase.

### Pasos Futuros Necesarios para Configurar esta Arma:

#### Paso 1: Configurar una Bóveda en la Nube (Cold Storage) con Separación de Dominios

> Evitaremos sistemas de uso personal no encriptados. Levantaremos "Buckets" en servicios empresariales, manteniendo separación total entre proyectos personales y oficiales:
>
> **La Estrategia de Dos Dominios:**
>
> 1. **Proyectos Personales / Secretos (`azulinc`):** Se enlazarán al ecosistema de tu cuenta actual de Cloudflare usando tu propio dominio `azulinc-app.com`.
> 2. **Proyectos Oficiales (`lapalma`):** Se recomienda adquirir un dominio nuevo e independiente (ej. `lapalma-apps.com` o `lapalma-it.com`) en Namecheap o Cloudflare. Esto permite tener una cuenta separada corporativa con el 100% de control de DNS y correos sin tocar el dominio original de Ferretería La Palma.
>
> **Análisis de Costos (Basado en 20 GB mensuales de almacenamiento por cuenta):**
>
> - **Cloudflare R2 (Recomendado):** Primeros 10 GB Gratis por cuenta. Luego $0.015/GB. Costo Egress (Descarga): $0.00. (Al tener 2 cuentas, ¡tienes 20 GB gratuitos combinados!).
> - **Backblaze B2:** Primeros 10 GB Gratis. Luego $0.006/GB. Costo Egress: $0.00.
> - **Amazon S3 (Glacier Deep Archive):** $0.00099/GB (sin capa gratuita). Costo alto/lento extracción.
>
> _Qué hay que hacer:_ Generar credenciales independientes en cada cuenta de la nube con permisos estrictos de "Sólo Añadir" (Append-Only / Object Lock). Así, aunque el servidor fuera comprometido, el atacante no podría borrar los backups históricos.

#### Paso 2: Automatizar la Extracción (Dump) de PostgreSQL

> Ya que tenemos un contenedor oficial corriendo las bases de datos de `sync_stock` y futuras apps.
> _Qué hay que hacer:_ Desarrollaremos un pequeño script (`.sh`) en el servidor. Este le ordenará a Docker todas las madrugadas extraer una copia profunda de todas las bases de datos mediante: `docker exec -t postgres_maestro pg_dumpall -U admin_lapalma`. Luego comprimirá ese resultado para ahorrar espacio.

#### Paso 3: Encriptación Militar y Sincronización (Rclone / GPG)

> Nunca subimos datos puros de nuestros clientes o inventario a la nube de terceros sin encriptar, por más segura que afirme ser la nube.
> _Qué hay que hacer:_ Instalaremos la herramienta `rclone`. Configuraremos la rutina nocturna para que tome el archivo de la base de datos, lo envuelva en un candado criptográfico con una contraseña de asimetría GPG que sólo tú tendrás, y finalmente dispare ese paquete inquebrantable a nuestra bóveda en la nube.

---

## 🛠️ ANEXO: Administrando el Túnel Maestro SSH (Multiplexing)

Para facilitar el trabajo pesado sin que el servidor pida el código MFA (Google Authenticator) con cada comando asíncrono o pestaña nueva, configuramos un **Túnel Maestro** en tu máquina local Windows (WSL).

### Modificar el tiempo de vida (ControlPersist)

Actualmente configuramos `10m` (10 minutos de gracia) donde la conexión sobrevive al cerrar todas las terminales. Para cambiar esto, edita tu archivo local en WSL `~/.ssh/config`:

```text
Host proliant
    HostName proliant-server
    User fr4nk
    ControlMaster auto
    ControlPath ~/.ssh/sockets/%r@%h:%p
    ControlPersist 10m  <-- Cambia esto a "1h" (una hora) o "yes" (infinito).
```

### El Botón de Pánico (Matar la conexión al instante)

Si estás en una laptop en un café, cierras la ventana, y quieres asegurarte de que ningún proceso malicioso en tu WSL o ningún error de túnel use esos 10 minutos de gracia para saltarse el MFA del servidor central, ejecuta este comando en una terminal de Windows para decapitar la conexión en segundo plano e invalidarla al segundo:

```bash
ssh -O exit proliant
```

(La próxima vez que escribas `ssh proliant`, se levantará un túnel virgen y exigirá los 6 dígitos de tu celular obligatoriamente).
