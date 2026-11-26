# 🚀 Recomendaciones de Seguridad Avanzada: Nivel "Big Tech"

A pesar de que el servidor actual en `/home/fr4nk/apps/proliant-server` ya cuenta con un nivel de seguridad muy robusto (Hardening SSH + UFW Firewall + Fail2ban + Cloudflare Protection), existen medidas adicionales utilizadas por empresas maduras tecnológicamente (Nivel Enterprise 4-5) que pueden transformar el entorno de producción.

Tómese este documento como un **Mapa de Ruta a Futuro**.

---

## 🛡️ Nivel Núcleo y Sistema (Kernel)

### 1. Sistema de Detección de Intrusos Basado en Host (HIDS)

- **Tecnología recomendada:** Wazuh / OSSEC
- **Qué aporta:** Fail2ban asume que los atacantes están afuera. Un HIDS asume que ya entraron. Toma una firma criptográfica diaria de cómo se ve un servidor "limpio". Si un virus muta y cambia un comando del sistema (como modificar invisiblemente cómo funciona el comando `ls` o `top`), levanta una alerta crítica por infracción de FIM (File Integrity Monitoring).

### 2. Auditoría a Nivel de Kernel (Auditd)

- **Tecnología recomendada:** Paquete `auditd`
- **Qué aporta:** Registra a bajo nivel qué usuario, proceso y hora interactuaron con archivos clasificados (ej. `/etc/shadow` o archivos que contienen claves privadas). Ni siquiera un usuario que consigue acceso `root` maliciosamente puede operar sin que `auditd` no intercepte la llamada al núcleo de Linux.
- **Advertencia:** Consume bastantes recursos de almacenamiento por la gran cantidad de logs que genera.

---

## 🔐 Nivel Autenticación y Criptografía

### 3. Autenticación Multifactorial (MFA) sobre SSH

- **Tecnología recomendada:** Módulo de Autenticación Conectable (PAM) con `libpam-google-authenticator`.
- **Qué aporta:** Actualmente se confía en la posesión de una llave criptográfica (`algo que se tiene`). Al implementar MFA, aunque un atacante robara la computadora física con las llaves, el servidor ProLiant obligaría adicionalmente a introducir un Token Aleatorio del Celular (TOTP) al iniciar sesión. Es la regla de oro moderna para la mitigación del robo de identidad.

---

## 🧩 Nivel Aislamiento (Sandboxing)

### 4. Control de Acceso Mandatorio (MAC)

- **Tecnología recomendada:** AppArmor
- **Qué aporta:** Los permisos de usuario de Linux están enfocados en _personas_, AppArmor se enfoca en _el comportamiento del software_.
  Podemos encerrar el proyecto `sync_stock` (Puerto 5000) o los proyectos futuros en Docker en un "perfil" estricto. Si una vulnerabilidad del código (ej. un _Remote Code Execution_) permite a un atacante enviar un comando a la aplicación, AppArmor bloqueará al binario Python o Docker si este intenta salir al directorio raíz, ya que "leer la carpeta /" no es su comportamiento asignado, sin importar qué permisos de usuario tenga.

### 5. Límites Duros de Hardware Automáticos (Cgroups)

- **Tecnología recomendada:** Control Groups vía Systemd.
- **Qué aporta:** Evita ataques de Denegación de Servicio (DoS). Si `sync_stock` o futuros procesos bajo la cuenta `azulinc` sufren picos excesivos de carga u operaciones (ej. un atacante bombardeando el servidor con consultas costosas a MariaDB), el sistema cortará su consumo de CPU o RAM exactamente al límite configurado (ej. 2GB Max), garantizando que el resto del servidor siga intacto.

---

## 🔄 Nivel Operacional y Parches

### 6. Parcheo del Kernel en Caliente (Zero Downtime)

- **Tecnología recomendada:** Canonical Livepatch & `unattended-upgrades` estricto.
- **Qué aporta:** En ambientes "Big Tech", reiniciar un servidor por actualizaciones es la última opción. Livepatch es capaz de inyectar código en el núcleo de Ubuntu 24.04 cuando surgen vulnerabilidades CVE (_Common Vulnerabilities and Exposures_) de día cero críticas, aplicando la medida de seguridad en milisegundos sin tirar las conexiones, reinicios ni cortes de servicio. (Gratuito vía Canonical Account para hasta 5 máquinas locales).
