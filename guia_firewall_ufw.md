# 🧱 Guía de Firewall: UFW y Filtrado Cloudflare

Esta guía explica cómo funciona el escudo del servidor ProLiant y cómo gestionar las reglas de acceso.

## 1. Concepto de "Denegar por Defecto"

El servidor tiene una política estricta: **Todo lo que no esté explícitamente permitido, está prohibido.**

## 2. Comandos Básicos de UFW

| Acción                  | Comando                    |
| :---------------------- | :------------------------- |
| **Ver estado y reglas** | `sudo ufw status numbered` |
| **Permitir un puerto**  | `sudo ufw allow 8080/tcp`  |
| **Borrar una regla**    | `sudo ufw delete [NÚMERO]` |

## 3. Protección Especial: Cloudflare Ips

Ayer configuramos el servidor para que **solo** acepte tráfico web (puertos 80 y 443) si viene de los servidores oficiales de Cloudflare. Esto previene ataques directos a tu IP.

Para actualizar la lista de IPs permitidas (si Cloudflare cambia sus servidores):

1.  Busca el script en el servidor (normalmente en `~/scripts/update_cf_ips.sh`).
2.  Ejecútalo con `sudo`.

## 4. Acceso SSH Seguro y Rescate Local

El puerto SSH (22) está protegido con doble vía de acceso:

1. **Vía Remota (Tailscale):** Permitido en la interfaz virtual `tailscale0` (`sudo ufw allow in on tailscale0 to any port 22`).
2. **Vía de Rescate en Red Local (LAN):** Permitido desde la subred local de oficina `172.16.11.0/24` (`sudo ufw allow from 172.16.11.0/24 to any port 22 proto tcp`).

> [!NOTE]
> Esto permite conectarse directamente con `ssh fr4nk@172.16.11.21` cuando estés en la red local de la empresa, evitando bloqueos si la red de Tailscale no está disponible. Toda conexión fuera de estos dos orígenes es bloqueada.

---

> [!CAUTION]
> **No desactives el Firewall:** Ejecutar `sudo ufw disable` dejará al servidor totalmente expuesto a internet. Si necesitas abrir algo, añade una regla específica.
