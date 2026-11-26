# 🕵️ Guía de Auditoría Forense con `auditd`

Esta guía contiene los comandos esenciales para investigar qué ha pasado en tu servidor ProLiant utilizando el demonio de auditoría.

## 1. Investigar Comandos Ejecutados (`ausearch`)

Para ver los comandos (`sudo`, `bash`, etc.) que se han ejecutado, usamos la bandera `-m USER_CMD`.

| Comando                                   | Descripción                                                        |
| :---------------------------------------- | :----------------------------------------------------------------- |
| `sudo ausearch -ts yesterday -m USER_CMD` | Ver comandos ejecutados desde ayer.                                |
| `sudo ausearch -ts today -m USER_CMD`     | Ver comandos ejecutados hoy.                                       |
| `sudo ausearch -m USER_CMD -c "docker"`   | Buscar específicamente comandos que contengan la palabra "docker". |

> [!TIP]
> **Decodificación Hexadecimal:** Si ves comandos con códigos como `cmd=6D762...`, es porque `auditd` los guarda en hexadecimal por seguridad. Yo puedo ayudarte a decodificarlos si me los pegas aquí.

## 2. Monitoreo de Archivos Críticos

Ayer configuramos reglas para vigilar archivos vitales. Puedes ver si alguien intentó modificarlos usando sus "llaves" (`keys`):

| Llave            | Archivo Monitoreado       | Comando de Búsqueda               |
| :--------------- | :------------------------ | :-------------------------------- |
| `shadow_monitor` | `/etc/shadow` (Passwords) | `sudo ausearch -k shadow_monitor` |
| `passwd_monitor` | `/etc/passwd` (Usuarios)  | `sudo ausearch -k passwd_monitor` |
| `sshd_monitor`   | `/etc/ssh/sshd_config`    | `sudo ausearch -k sshd_monitor`   |

## 3. Reportes Resumidos (`aureport`)

Si prefieres ver estadísticas rápidas en lugar de logs detallados:

- **Resumen de comandos:** `sudo aureport -u -i` (Muestra qué usuarios ejecutaron qué programas).
- **Resumen de autenticación:** `sudo aureport -au` (Muestra intentos de login exitosos y fallidos).
- **Resumen de llaves:** `sudo aureport -k` (Muestra cuántas veces se activaron nuestras reglas de monitoreo).

---

> [!IMPORTANT]
> Los logs de `auditd` son la "Caja Negra" del servidor. Se guardan en `/var/log/audit/audit.log` y son la fuente de verdad absoluta para cualquier auditoría de seguridad.
