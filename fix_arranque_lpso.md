# Corrección de Auto-Arranque de `lpso` (`user@1002.service`) tras Reinicios en `proliant-server`

**Fecha:** 8 de Diciembre de 2026  
**Host:** `proliant-server` (Ubuntu 24.04.5 LTS, kernel `6.8.0-155-generic`)  
**Alcance:** Cambio exclusivo en systemd a nivel de host. **No se modificó ningún archivo de la app `lpso`, su `/home/lpso`, su Docker rootless, sus contenedores ni `lpso-nft.service`.**

---

## 1. Resumen (TL;DR)

Tras los reinicios del servidor del **1 de Diciembre** y **8 de Diciembre de 2026**, el usuario `lpso` (`UID 1002`) quedaba con `user@1002.service` en estado `inactive` y su stack Docker rootless (`dockerd`, `mysqld`, `caddy`, `redis-server`, `node dist/server.js`) apagado, **a pesar de que `loginctl` tenía `Linger=yes` correctamente configurado** (`/var/lib/systemd/linger/lpso`).

La causa **no fue un fallo de `lpso` ni de `lpso-nft.service`**, sino una **condición de carrera en el arranque del host** provocada por el servicio del watchdog de hardware (`/etc/systemd/system/itco-wdt.service`), que ejecutaba `systemctl --no-block daemon-reexec` en paralelo con `systemd-logind.service`.

Se aplicó un drop-in de systemd para garantizar que `systemd-logind.service` arranque **después** de `itco-wdt.service`, y se levantó `user@1002.service`.

---

## 2. Diagnóstico y Evidencia

### Estado observado tras el reinicio del 8 de Diciembre (`08:45 CST`)
- `/var/lib/systemd/linger/lpso` existía (`Nov 30 14:41`, `Linger=yes`).
- `lpso-nft.service` terminó correctamente (`Finished lpso-nft.service`).
- `loginctl show-user lpso` reportaba `State=closing` y `user@1002.service` quedó `inactive`.
- `user@1001.service` (`azulinc`) sí levantó normalmente segundos después.

### Secuencia exacta en `journalctl -b` (`08:45:07` – `08:45:09`)
```text
Dec 08 08:45:07 proliant-server systemd[1]: Starting itco-wdt.service - Cargar el watchdog de hardware Intel TCO (iTCO_wdt) y activarlo en systemd...
Dec 08 08:45:07 proliant-server systemd[1]: Starting lpso-nft.service - Reglas de red de lpso (nftables)...
Dec 08 08:45:07 proliant-server systemd[1]: Starting systemd-logind.service - User Login Management...
Dec 08 08:45:07 proliant-server systemd[1]: Reexecuting requested from client PID 923 ('systemctl') (unit itco-wdt.service)...
Dec 08 08:45:09 proliant-server systemd-logind[908]: Failed to start user service 'user@1002.service', ignoring: Message recipient disconnected from message bus without replying
Dec 08 08:45:09 proliant-server systemd[1]: Finished lpso-nft.service - Reglas de red de lpso (nftables).
Dec 08 08:45:09 proliant-server systemd[1]: Finished itco-wdt.service - Cargar el watchdog de hardware Intel TCO (iTCO_wdt) y activarlo en systemd.
Dec 08 08:45:09 proliant-server dbus-daemon[894]: [system] Successfully activated service 'org.freedesktop.systemd1'
Dec 08 08:45:09 proliant-server systemd[1]: Created slice user-1001.slice - User Slice of UID 1001.
Dec 08 08:45:09 proliant-server systemd[1]: Starting user@1001.service - User Manager for UID 1001...
```

### Por qué ocurría
1. `/etc/systemd/system/itco-wdt.service` tenía `After=basic.target` y `ExecStartPost=/bin/systemctl --no-block daemon-reexec`, por lo que se lanzaba al mismo tiempo que `systemd-logind.service`.
2. Al ejecutarse `daemon-reexec`, PID 1 se desconectaba brevemente de D-Bus (~1.5 s) justo cuando `systemd-logind` enviaba la petición de inicio para el primer usuario con *linger* que leía de `/var/lib/systemd/linger/` (`lpso`, `user@1002.service`).
3. `systemd-logind` registraba `Failed to start user service 'user@1002.service', ignoring` y continuaba con `azulinc` (`user@1001.service`), que ya encontraba a PID 1 de regreso en D-Bus y sí lograba arrancar.

*(Nota histórica: en el reinicio del 1 de Diciembre también había ocurrido un `daemon-reload` simultáneo disparado por `nut-driver-enumerator.service`, el cual ya fue deshabilitado ese mismo día).*

---

## 3. Cambios Aplicados en `proliant-server`

1. **Se creó el drop-in de systemd** `/etc/systemd/system/systemd-logind.service.d/after-itco-wdt.conf`:
   ```ini
   [Unit]
   After=itco-wdt.service
   ```
2. **Se recargó systemd y se arrancó el servicio de usuario de `lpso`:**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl start user@1002.service
   ```

### Qué NO se tocó
- `/etc/systemd/system/itco-wdt.service` (el watchdog de hardware `iTCO_wdt` sigue intacto y activo).
- `/etc/systemd/system/lpso-nft.service` y `/etc/lpso/nftables-lpso.conf`.
- `/home/lpso`, la configuración de Docker rootless, volúmenes, imágenes y contenedores de `lpso`.

---

## 4. Verificación Realizada (`09:01 CST`)

- **Ordenamiento cargado en systemd:**
  ```text
  $ systemctl show -p After systemd-logind.service
  After=... itco-wdt.service dbus.socket
  ```
- **Estado de `lpso`:**
  - `user@1002.service`: **`active`**
  - Procesos activos verificados: `dockerd` (rootless), `mysqld`, `caddy`, `redis-server`, `node dist/server.js`.
- **Estado general del host:** `systemctl --failed` → `0 loaded units listed.`

---

## 5. Notas para el Agente de `lpso`

- **No se requiere ningún cambio en los scripts de despliegue ni en la app de `lpso`** por este incidente. *(Después se agregó una red de seguridad en el host: ver la sección 6.)*
- **Validación en el próximo reinicio:** el drop-in evita la carrera de arranque al retrasar `systemd-logind.service` hasta que termine `itco-wdt.service` (y su `daemon-reexec`). En el próximo reinicio programado del servidor, conviene confirmar que `systemctl is-active user@1002.service` sube solo en `active` sin intervención manual.
- Si en algún escenario excepcional hiciera falta levantar el stack manualmente desde el host, basta con `sudo systemctl start user@1002.service`.

---

## 6. Actualización del 8 de Diciembre de 2026 (`11:06 CST`): red de seguridad `lpso-arranque.service`

Escrita por el agente de `lpso`, tras revisar este documento con el journal de los últimos arranques.

### Hallazgos adicionales
- **La carrera ya ocurría antes y afecta a cualquier usuario con *linger*:**

  | Arranque | Usuario que logind perdió | Efecto |
  |---|---|---|
  | 1 de Diciembre `10:11` | `lpso` (`user@1002`) | `lpso` caído hasta que se levantó a mano a las `10:18`. |
  | 4 de Diciembre `07:40` | **`azulinc` (`user@1001`)** | `lpso` arrancó bien, por suerte. |
  | 8 de Diciembre `08:45` | `lpso` (`user@1002`) | `lpso` caído hasta las `09:01`. |

- **Del 4 al 8 de Diciembre, `azulinc` probablemente estuvo apagado.** En el journal de ese arranque (`journalctl -b -1`, del 4 de Diciembre `07:40` al 8 de Diciembre `08:43`) aparece `Failed to start user service 'user@1001.service', ignoring`, pero ningún `Starting user@1001.service`. Su stack de Docker rootless (`nginx`, `cloudflared`) parece haber estado apagado esos cuatro días. **Conviene confirmarlo y considerar la misma red de seguridad para `azulinc`.**
- El orden de red de `lpso` es correcto: `lpso-nft.service` está `Before=network.target`, y `user@.service` está `After=systemd-user-sessions.service`, que a su vez está `After=network.target`. Docker de `lpso` nunca arranca sin sus reglas de nftables.

### Por qué una red de seguridad además del drop-in
El drop-in `after-itco-wdt.conf` corrige esta carrera en particular. Pero el arranque de los usuarios con *linger* sigue dependiendo de una sola petición por D-Bus de `systemd-logind`, que se pierde sin reintento si systemd se reejecuta o recarga en ese momento: lo hizo `nut-driver-enumerator` el 1 de Diciembre y lo hace `itco-wdt` en cada arranque. Si otro servicio hace un `daemon-reload` o un `daemon-reexec` durante el arranque, vuelve a pasar.

No se usó `systemctl add-wants multi-user.target user@1002.service`: `user-runtime-dir@.service` consulta a logind por D-Bus y solo está `After=dbus.service`, así que podría arrancar antes que logind.

### Cambio aplicado: `/etc/systemd/system/lpso-arranque.service`
El original está versionado en el repositorio de `lpso`, en `deploy/lpso-arranque.service` (instalado con `install -m 644`, dueño `root`, habilitado con `systemctl enable lpso-arranque`):

```ini
[Unit]
Description=Arrancar el servicio de usuario de lpso (respaldo del linger)
After=systemd-logind.service systemd-user-sessions.service itco-wdt.service lpso-nft.service

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'exec /bin/systemctl --no-block start "user@$(id -u lpso).service"'

[Install]
WantedBy=multi-user.target
```

- Al final del arranque, cuando ya terminaron logind, `itco-wdt` y `lpso-nft`, pide a systemd que arranque el servicio de usuario de `lpso`. Si logind ya lo arrancó, no hace nada.
- **No toca** `itco-wdt.service`, el drop-in de logind, `lpso-nft.service` ni nada de `/home/lpso`.
- **Para quitarla:** `sudo systemctl disable lpso-arranque && sudo rm /etc/systemd/system/lpso-arranque.service && sudo systemctl daemon-reload`.

### Verificación (`11:06 CST`)
- `systemctl is-enabled lpso-arranque` → `enabled`.
- Se ejecutó una vez con `lpso` arriba: `Result=success`, `ExecMainStatus=0`, sin reiniciar nada. `user@1002.service` siguió `active`.
- `systemd-analyze verify` sin advertencias.

### En el próximo reinicio
- `systemctl is-active user@1002.service` → debe responder `active` sin intervención.
- `journalctl -b -u systemd-logind | grep "Failed to start user service"` debería salir vacío gracias al drop-in. Si aparece y `lpso` está arriba, lo levantó la red de seguridad; se confirma con `journalctl -b -u lpso-arranque`.
- Revisar también `systemctl is-active user@1001.service` (`azulinc`), que ahora también cuenta con su propia red de seguridad (ver sección 7).

---

## 7. Actualización del 8 de Diciembre de 2026 (`11:13 CST`): confirmación de `azulinc` y red de seguridad `azulinc-arranque.service`

- **Confirmación del incidente del 4 al 8 de Diciembre en `azulinc`:** se verificó en `journalctl -b -1` que el `4 de Diciembre a las 07:40:43` `systemd-logind` registró `Failed to start user service 'user@1001.service', ignoring` sin ningún arranque posterior durante todo ese boot. Tras el reinicio del 8 de Diciembre (`08:45`), `azulinc` (`user@1001.service`) sí subió normalmente con sus 4 contenedores (`next-server` `:3000`, `postgres` `:5433`, `nginx` `:8081` y `cloudflared`).
- **Cambio aplicado:** se instaló la misma red de seguridad en `/etc/systemd/system/azulinc-arranque.service` (`root:root`, `0644`):

```ini
[Unit]
Description=Arrancar el servicio de usuario de azulinc (respaldo del linger)
After=systemd-logind.service systemd-user-sessions.service itco-wdt.service

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'exec /bin/systemctl --no-block start "user@$(id -u azulinc).service"'

[Install]
WantedBy=multi-user.target
```

- **Verificación (`11:13 CST`):**
  - `systemctl is-enabled azulinc-arranque.service` → `enabled`.
  - Ejecución en caliente: `status=0/SUCCESS` sin reiniciar ningún servicio de `azulinc` (`user@1001.service` siguió `active` con `dockerd`, `cloudflared` y `nginx` en `OK`).
  - `systemd-analyze verify` sin advertencias y `systemctl --failed` en `0`.
- **Nota de AIDE:** tras incorporar `after-itco-wdt.conf`, `lpso-arranque.service` y `azulinc-arranque.service` en `/etc/systemd/system/`, actualizar la base de datos de AIDE para registrar las tres unidades como legítimas.

---

## 8. Validación en Frío Confirmada (`8 de Diciembre de 2026, 11:18 CST`)

Se ejecutó `sudo reboot` en `proliant-server` para validar la solución completa en arranque en frío (kernel `6.8.0-155-generic`):

```text
Dec 08 11:18:33 proliant-server systemd[1]: Starting itco-wdt.service ...
Dec 08 11:18:33 proliant-server systemd[1]: Starting lpso-nft.service ...
Dec 08 11:18:33 proliant-server systemd[1]: Reexecuting requested from client PID 917 ('systemctl') (unit itco-wdt.service)...
Dec 08 11:18:34 proliant-server systemd[1]: Using hardware watchdog 'iTCO_wdt', version 2, device /dev/watchdog0
Dec 08 11:18:35 proliant-server systemd[1]: Finished lpso-nft.service ...
Dec 08 11:18:35 proliant-server systemd[1]: Finished itco-wdt.service ...
Dec 08 11:18:35 proliant-server systemd[1]: Starting systemd-logind.service ...
Dec 08 11:18:35 proliant-server systemd[1]: Started systemd-logind.service ...
Dec 08 11:18:39 proliant-server systemd[1]: Starting azulinc-arranque.service ...
Dec 08 11:18:39 proliant-server systemd[1]: Starting lpso-arranque.service ...
Dec 08 11:18:39 proliant-server systemd[1]: Started user@1001.service - User Manager for UID 1001.
Dec 08 11:18:39 proliant-server systemd[1]: Started user@1002.service - User Manager for UID 1002.
```

### Resultado verificado (`11:23 CST`)
- **`systemd-logind`:** `0` errores de `Failed to start user service`.
- **`user@1001.service` (`azulinc`):** `active` (`dockerd`, `cloudflared`, `nginx`, `next-server` en `OK`).
- **`user@1002.service` (`lpso`):** `active` (`dockerd`, `mysqld`, `caddy`, `redis-server`, `node dist/server.js` en `OK`).
- **Docker Sistema:** 5/5 contenedores arriba (`postgres_maestro`, `lapalma-tv`, `lapalma_registro_backend`, `sync_stock_app`, `sync_stock_worker`).
- **Estado general:** `systemctl --failed` → `0`, boot log sin errores reales, watchdog `/dev/watchdog0` activo, heartbeat `/var/log/.heartbeat` al día y UPS `members-ups` en `OL` (`100%`, carga `15%`, red `120.3 V`).


