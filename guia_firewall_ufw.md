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

## 4. Acceso SSH Seguro (Solo Tailscale)

Desde el **02 Dic 2026**, el puerto SSH (22) está restringido **exclusivamente** a la interfaz virtual de Tailscale:

* **Vía Remota (Tailscale):** `sudo ufw allow in on tailscale0 to any port 22`

Se eliminaron las reglas genéricas (`22/tcp Anywhere` en IPv4/IPv6) y el acceso de rescate por LAN (`172.16.11.0/24`). Toda conexión SSH fuera de `tailscale0` queda bloqueada.

> [!NOTE]
> En caso de fallo de Tailscale o corte de internet con reinicio del servidor, el acceso de contingencia se realiza de forma física en el servidor (monitor/teclado) o mediante consola de administración local.

## 5. Acceso Interno a `lpso.cc` (Palma Montufar y Palma Terminal)

La aplicación web de `lpso` corre en Docker rootless (Caddy en `172.16.11.21:8443`) y `lpso-nft.service` (`/etc/lpso/nftables-lpso.conf`) redirige el puerto `443 → 8443`. La IP `172.16.11.21` está reservada en UniFi (Palma Montufar) para la MAC `00:23:7d:9c:a8:6f`.

Las subredes permitidas en UFW hacia `8443/tcp` son:

* **Palma Montufar (LAN local):** `sudo ufw allow from 172.16.8.0/21 to any port 8443 proto tcp comment 'lpso https (443 se redirige a 8443)'`
* **Palma Terminal (vía UniFi Site Magic):** `sudo ufw allow from 172.16.2.0/24 to any port 8443 proto tcp comment 'lpso https Palma Terminal'`

---

> [!CAUTION]
> **No desactives el Firewall:** Ejecutar `sudo ufw disable` dejará al servidor totalmente expuesto a internet. Si necesitas abrir algo, añade una regla específica.
