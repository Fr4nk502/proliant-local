# 🌐 Guía de Tailscale: Verificación y Solución de Problemas (ProLiant)

Esta guía detalla cómo diagnosticar la conectividad de Tailscale, solucionar problemas comunes (como la expiración de claves) y los comandos esenciales para la administración del nodo `proliant-server`.

---

## 1. Problema Común: Clave de Nodo Expirada (*Key Expired*)

Por seguridad, Tailscale hace expirar por defecto las credenciales de los nodos cada 180 días. Cuando expira:
- El servidor pierde acceso a la red privada (Tailnet).
- No podrás conectar con `ssh proliant` remotamente.
- El servidor seguirá funcionando con normalidad en la red local (`172.16.11.21`).

### Solución Paso a Paso

#### Paso 1: Re-autenticar el servidor
1. Conéctate por SSH mediante la red local:
   ```bash
   ssh fr4nk@172.16.11.21
   ```
2. Ejecuta la re-autenticación forzada:
   ```bash
   sudo tailscale up --force-reauth
   ```
3. Abre en el navegador el enlace (URL) que aparece en la terminal e inicia sesión con tu cuenta (`Fr4nk502`).

#### Paso 2: Desactivar la expiración permanente (Recomendado para servidores)
Para que el servidor nunca vuelva a desconectarse por expiración:
1. Entra a la consola web de Tailscale: [https://login.tailscale.com/admin/machines](https://login.tailscale.com/admin/machines)
2. Localiza la máquina **`proliant-server`**.
3. Haz clic en el menú de tres puntos (`...`) a la derecha.
4. Selecciona **Disable key expiry** (Desactivar expiración de clave).

> [!TIP]
> Una vez desactivada la expiración, verás la etiqueta `Expiry disabled` junto al dispositivo en el panel de Tailscale.

---

## 2. Comandos de Verificación y Diagnóstico

### Estado general de la red
Para ver qué equipos están en línea y sus IPs asignadas en la Tailnet:
```bash
tailscale status
```

### Ver la IP de Tailscale de esta máquina
```bash
tailscale ip -4
```

### Diagnóstico de conectividad de red y NAT (`netcheck`)
Revisa si Tailscale tiene conexión directa (UDP) o si está pasando por repetidores DERP (relay), firewall y mapeo de puertos:
```bash
tailscale netcheck
```

### Probar conexión hacia otro nodo (`ping`)
Comprueba la latencia y si la conexión es directa o vía DERP relay:
```bash
tailscale ping <nombre-del-nodo-o-ip>
# Ejemplo:
tailscale ping proliant-server
```

---

## 3. Verificación del Demonio (`tailscaled`) en el Servidor

Tailscale se ejecuta como un servicio del sistema (`systemd`). Si no responde:

```bash
# Ver estado del servicio
sudo systemctl status tailscaled

# Reiniciar el servicio
sudo systemctl restart tailscaled

# Ver logs recientes en caso de error
sudo journalctl -u tailscaled -n 50 --no-pager
```

---

## 4. Configuración del Acceso SSH Local

Para conectar rápidamente mediante alias en tu equipo de desarrollo (`~/.ssh/config`):

```ssh-config
Host proliant
    HostName proliant-server
    User fr4nk
    # Opcional: especificar IP de Tailscale directamente si no usas MagicDNS
    # HostName 100.x.y.z
```

> [!NOTE]
> Si MagicDNS está activo en tu cuenta de Tailscale, puedes usar directamente el nombre de máquina `proliant-server` como HostName sin necesidad de recordar la IP `100.x.y.z`.
