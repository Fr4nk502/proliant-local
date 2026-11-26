# 🛡️ Checklist de Seguridad para Servidor HP ProLiant (Ubuntu 24.04 LTS)

Como experto en servidores Ubuntu, he diseñado este checklist con las prácticas estándar de la industria para fortificar tu servidor contra ataques externos (hackers) y accesos no autorizados. Tu ventaja actual es que ya usas **Tailscale**, lo que añade una capa enorme de seguridad "invisible" a internet.

---

## 1. 🔒 Hardening de SSH (El portón de entrada)

El servicio SSH es el objetivo número uno de los atacantes automatizados en internet. Debemos hacerlo impenetrable.

- [ ] **Desactivar autenticación por contraseña (`PasswordAuthentication no`):**
  - _Por qué:_ Ya configuramos tus llaves (GNOME Keyring). Las contraseñas pueden ser adivinadas por fuerza bruta; las llaves criptográficas no. Al desactivar las contraseñas, cierras la puerta a casi el 99% de los ataques automatizados.
- [ ] **Desactivar el acceso directo al usuario `root` (`PermitRootLogin no`):**
  - _Por qué:_ Los hackers siempre intentan atacar al usuario `root` por defecto. Al bloquearlo, los obligas a adivinar primero tu nombre de usuario exacto (`fr4nk`) y luego intentar vulnerar tu llave.
- [ ] **Limitar el acceso SSH solo a la red de Tailscale (Opcional pero recomendado):**
  - _Por qué:_ Puedes configurar el servidor para que SSH _solo_ escuche la IP de Tailscale (ej. `100.x.x.x`), volviéndolo completamente invisible para la red pública normal.

## 2. 🧱 Firewall de Red (UFW - Uncomplicated Firewall)

Un servidor seguro aplica el principio de "Privilegio Mínimo": bloquea todo por defecto y abre solo lo estrictamente necesario.

- [ ] **Instalar/Verificar que UFW esté activo (`sudo ufw status`):**
  - UFW viene preinstalado en Ubuntu, pero suele estar inactivo por defecto.
- [ ] **Regla Base: Denegar toda entrada, permitir toda salida:**
  - `sudo ufw default deny incoming`
  - `sudo ufw default allow outgoing`
- [ ] **Permitir SSH (¡Cuidado: haz esto ANTES de activar el firewall!):**
  - `sudo ufw allow ssh` (o mejor aún, solo permitirlo desde la interfaz de Tailscale).
- [ ] **Permitir puertos de tus aplicaciones futuras:**
  - Si vas a desplegar una web, deberás abrir los puertos 80 (HTTP) y 443 (HTTPS) cuando estés listo. Nada más.

## 3. 🚨 Prevención de Intrusiones y Fuerza Bruta

Incluso si bloqueas las contraseñas por SSH, tu servidor web o bases de datos podrían ser atacados.

- [ ] **Instalar `fail2ban` (`sudo apt install fail2ban`):**
  - _Por qué:_ Es el "perro guardián". Monitorea los registros (logs) del sistema. Si detecta que una IP intenta acceder y falla repetidamente (fuerza bruta), bloquea esa IP automáticamente en el firewall durante un tiempo determinado. Es vital si expones puertos al público.

## 4. 🔄 Actualizaciones Automáticas de Seguridad

Ubuntu 24.04 LTS es estable, pero las vulnerabilidades se descubren constantemente.

- [ ] **Verificar `unattended-upgrades`:**
  - _Por qué:_ Ubuntu suele traerlo activo, pero debemos asegurar que está descargando e instalando parches de seguridad críticos automáticamente sin que tengas que intervenir. Esto es lo que mantiene tu sistema inmune a ataques "Zero-Day" conocidos.

## 5. 🐳 Seguridad en Docker (Entorno `azulinc`)

Dado que planeas usar Docker para proyectos.

- [ ] **Auditar el entorno "Rootless" de Docker:**
  - _Por qué:_ Anteriormente notamos que Docker no está a nivel de sistema. Usar Docker Rootless es una excelente práctica. Significa que si un hacker logra vulnerar una aplicación dentro de un contenedor, no ganará acceso de administrador (`root`) al servidor ProLiant completo.
- [ ] **No exponer puertos innecesarios de Docker al host público:**
  - Solo mapea los puertos a `127.0.0.1` (localhost) si usarás un proxy inverso (como Nginx) por delante para gestionar la seguridad SSL.

## 6. 🕵️ Detección de Malware (Opcional - Capa Extra)

- [ ] **Instalar `rkhunter` o `chkrootkit`:**
  - Son herramientas que escanean el servidor periódicamente buscando firmas de rootkits (malware diseñado para esconderse en el núcleo del sistema).

---

> **Nota del Experto:** Tu configuración actual con **Tailscale** y **Llaves SSH** te pone directamente en un nivel de seguridad muy por encima del promedio. Si implementamos los puntos 1 y 2 de este checklist, tu servidor será una fortaleza.
