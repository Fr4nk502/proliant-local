# 🛡️ Guía Definitiva de Seguridad: Servidor HP ProLiant (Ubuntu 24.04 LTS)

Este documento sirve como registro oficial de las medidas de seguridad extremas implementadas en el servidor HP ProLiant. El objetivo de estas configuraciones es proteger el servidor contra ataques automatizados, ataques de fuerza bruta y escaneos de puertos desde internet, garantizando al mismo tiempo el funcionamiento de aplicaciones locales (Intranet) y proyectos públicos protegidos por Cloudflare (Internet).

---

## 🔒 1. Hardening de SSH (Bloqueo de Puerta Principal)

El protocolo SSH es la forma en la que administramos el servidor. Originalmente, permitía entrar escribiendo una contraseña, lo que lo hacía vulnerable a ataques de fuerza bruta.

**Acciones Trazadas:**

- Se modificó el archivo maestro de configuración SSH (`/etc/ssh/sshd_config`).
- **Se desactivó el acceso con contraseña (`PasswordAuthentication no`):** A partir de ahora, el servidor rechazará instantáneamente a cualquiera que intente escribir una contraseña.
- **Se bloqueó al administrador por defecto (`PermitRootLogin no`):** Los atacantes automatizados siempre prueban entrar con el usuario "root". Al bloquearlo, los obligamos a, en primer lugar, adivinar tu nombre de usuario (`fr4nk`), una capa extra de protección.

**¿Cómo entramos nosotros ahora?**
Única y exclusivamente a través de la llave criptográfica (GNOME Keyring) instalada previamente, y únicamente a través de la red de Tailscale.

---

## 🧱 2. Firewall Activo y Restricciones a la Intranet (UFW)

El cortafuegos no venía configurado y permitía comunicación libre. Ahora opera bajo el principio táctico de **Privilegio Mínimo** (denegar todo, permitir solo lo explícito).

**Reglas Maestras Aplicadas:**

1.  **Denegación global:** `sudo ufw default deny incoming`. Se ignora el 100% de las conexiones entrantes de internet sin permiso explícito.
2.  **Permiso de Salida:** `sudo ufw default allow outgoing`. El servidor sí puede descargar cosas de internet (ej. instalar paquetes o actualizar la lista de Cloudflare).
3.  **Acceso SSH (Red de Administración Tailscale):** `sudo ufw allow in on tailscale0 to any port 22`. Solo se permite entrar por SSH de forma remota si la conexión proviene de la red virtual privada Tailscale.
4.  **Acceso SSH de Rescate (Red Local LAN - 24 Ago 2026):** `sudo ufw allow from 172.16.11.0/24 to any port 22 proto tcp`. Permite administración SSH directa mediante la IP local (`172.16.11.21`) desde computadoras dentro del segmento de red de trabajo, previniendo bloqueos ante contingencias de Tailscale o caídas de internet.

**Regla de Intranet (`sync_stock`):**
Tu aplicación interna corre en el puerto 5000. No queríamos que nadie en internet pudiera verla.

- **Regla:** `sudo ufw allow from 172.16.8.0/21 to any port 5000`.
- **Qué hace:** La aplicación solo responderá a las computadoras de clientes dentro del rango exacto de red (`172.16.8.0` a `172.16.15.254`) de la empresa Ferretería La Palma. Es invisible para el resto del mundo.

---

## ☁️ 3. El Escudo Cloudflare (Tráfico Web)

Cuando estés listo para desplegar los proyectos webs públicos del usuario `azulinc`, estos correrán en los puertos estándar de internet (80 para HTTP, 443 para HTTPS).

**El Problema:** Si abríamos los puertos 80 y 443 a todo internet, los atacantes intentarían saltarse a Cloudflare y atacar directamente la IP pública de tu ProLiant.

**La Solución Implementada:**

- Creamos y ejecutamos un script que viaja (vía API a `https://www.cloudflare.com/ips-v4`) y descarga las listas exactas de redes que le pertenecen a Cloudflare.
- Añadimos reglas UFW dinámicas permitiendo el tráfico a los puertos 80/443 **ÚNICAMENTE** si el proveedor de la conexión es una de las IPs oficiales de Cloudflare.
- Si un hacker escanea tu IP directamente buscando webs vulnerables, el firewall lo ignorará.

---

## 🚨 4. Perro Guardián Activo (Fail2ban)

Aun con todo bloqueado, una capa extra de seguridad activa monitorea constantemente la salud del servidor en busca de comportamientos anómalos (por lo general, aquellos que intentan evadir bloqueos).

**Acciones Trazadas:**

- Se instaló el software `fail2ban`.
- **Qué hace:** Observa continuamente los archivos de registro o "logs" del servidor (como la bitácora de quién intenta entrar por SSH). Si detecta que una misma dirección IP fracasa repetidamente en sus intentos, interpreta que es un ataque de fuerza bruta.
- Inmediatamente, Fail2ban envía la orden al firewall UFW para que bloquee permanentemente a esa dirección IP en todas sus interfaces durante un rango de tiempo personalizable.

---

> **Estado Final de Seguridad: 🛡️ ÉLITE (Nivel Producción Empresarial)**
> El Servidor HP ProLiant se encuentra ahora en un entorno aislado, asegurado por criptografía asimétrica, segmentación de puertos lógicos y protección anti DDoS obligatoria para tráfico público.
