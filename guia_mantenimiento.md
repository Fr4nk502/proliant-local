# 🛠️ Guía de Mantenimiento General: ProLiant

Esta guía resume las tareas periódicas para mantener el servidor saludable, rápido y seguro.

## 1. Actualizaciones del Sistema

Gracias a que configuramos **Unattended-Upgrades**, los parches de seguridad se aplican solos. Sin embargo, es bueno revisar manualmente una vez al mes:

```bash
sudo apt update
sudo apt list --upgradable
# Si hay actualizaciones de programas (no solo seguridad):
sudo apt upgrade
```

## 2. Gestión de Espacio en Disco

> [!CAUTION]
> **Permisos:** En `azulinc` (Rootless) **NUNCA** uses `sudo`. El comando es simplemente `docker ps`. Usar `sudo` ahí fallará por seguridad.

Antes de limpiar, verifica que tus apps estén corriendo:

- **Docker Sistema:** `sudo docker ps`
- **Docker Azulinc:** `docker ps` (sin sudo)

| Acción                     | Docker Sistema (Normal)            | Docker Rootless (Azulinc)            |
| :------------------------- | :--------------------------------- | :----------------------------------- |
| **Limpiar Imágenes/Cache** | `sudo docker system prune -a`      | `azulinc` → `docker system prune -a` |
| **Ver espacio ocupado**    | `sudo docker system df`            | `azulinc` → `docker system df`       |
| **Limpiar Logs Viejos**    | `sudo journalctl --vacuum-time=1w` | (Se limpian con el mismo comando)    |
| **Ver tamaño carpetas**    | `sudo du -sh /var/lib/docker`      | `du -sh ~/.local/share/docker`       |

> [!IMPORTANT]
> **Sincronización:** Los comandos de Docker no son "compartidos". Lo que borres con `sudo` afecta a la app de La Palma (en `/opt`), pero **no** toca nada de `azulinc`. Para limpiar lo de `azulinc`, debes entrar con su cuenta (o usar tu alias) y ejecutar el comando _sin_ sudo.

## 3. Estado de Salud del Hardware

Como es un servidor físico HP ProLiant, puedes revisar el estado básico con:

- **Sensores:** `sensors` (Si está instalado, muestra temperaturas).
- **Información del Sistema:** `fastfetch` (Para ver el uptime y carga de CPU).

## 4. Revisión de Servicios Críticos

Si sientes que algo va lento o sospechas de fallos, revisa el sistema:

```bash
# Ver carga de procesos y memoria en tiempo real
htop

# Ver errores críticos reales del kernel
sudo dmesg -T --level=err,crit,alert,emerg
```

> [!NOTE]
> Avisos durante el arranque sobre `VMX disabled`, `ERST` o `mptsas array-index` son normales en el hardware del ProLiant ML150 G5 y no representan fallos.

## 5. Mantenimiento de AIDE (Súper importante)

Después de una gran actualización de sistema (como la de hoy que cambió el Kernel), AIDE seguirá reportando los mismos cambios cada que lo corras. Para decirle que el nuevo estado es el "correcto":

```bash
# 1. Actualiza la base de datos con prioridad controlada (evita saturar el disco)
sudo nice -n 19 ionice -c3 aide --update --config /etc/aide/aide.conf

# 2. Verifica que la base de datos nueva tenga tamaño completo (~88 MB)
sudo ls -lh /var/lib/aide/

# 3. Reemplaza la base de datos vieja por la nueva
sudo mv /var/lib/aide/aide.db.new /var/lib/aide/aide.db

# 4. Test rápido de verificación (debe reportar 0 diferencias)
sudo nice -n 19 ionice -c3 aide --check --config /etc/aide/aide.conf
```

_Haz esto solo cuando estés seguro de que los cambios en el sistema son legítimos._

## 6. Copias de Seguridad (Backups) de Base de Datos

Es vital sacar copias de tus bases de datos PostgreSQL periódicamente:

| DB          | Comando de Respaldo                                                                   |
| :---------- | :------------------------------------------------------------------------------------ |
| **Maestro** | `sudo docker exec postgres_maestro pg_dumpall -U postgres > ~/backup_maestro.sql`     |
| **Ninja**   | `azulinc` -> `docker exec postgres_ninja pg_dumpall -U postgres > ~/backup_ninja.sql` |

---

## 7. Reinicio y Estabilidad del Servidor

```bash
# Reinicio seguro del servidor
sudo reboot
```

> [!TIP]
> **Uptime:** No es necesario reiniciar el servidor a menos que actualices el Kernel (e incluso así, configuramos **Livepatch** para evitar reinicios). Un servidor Linux puede estar meses encendido sin problemas.

> [!IMPORTANT]
> **Parámetros de Estabilidad Legacy (ML150 G5):**
> Para evitar que el servidor se congele en reposo prolongado (fines de semana), el kernel requiere en `/etc/default/grub`:
> `GRUB_CMDLINE_LINUX_DEFAULT="processor.max_cstate=1 intel_idle.max_cstate=1 pcie_aspm=off"`
> *(Ver detalle en [diagnostico_caida_proliant.md](file:///home/fr4nk/apps/proliant-local/diagnostico_caida_proliant.md)).*

---

## 8. Respaldo Eléctrico y UPS (NUT)

El servidor cuenta con protección eléctrica continua mediante el UPS **Member's Selection ST-1500MS** (1500VA / 900W) gestionado por **Network UPS Tools (NUT)**.

* **Revisión rápida de batería y carga:**
  ```bash
  upsc members-ups@localhost | grep -E 'battery\.(charge|voltage)|ups\.(status|load)|input\.voltage'
  ```
* **Estado de la política de auto-encendido:**
  ```bash
  sudo ipmitool chassis status | grep -i "Power Restore Policy"
  ```
  *(Debe indicar `always-on`)*.

Para detalles completos sobre la calibración de drivers, umbrales de apagado automático y solución de problemas, consulta la [guia_ups_nut.md](file:///home/fr4nk/apps/proliant-local/guia_ups_nut.md).

