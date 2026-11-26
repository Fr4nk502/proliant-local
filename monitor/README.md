# Monitor del proliant (Healthchecks.io)

Servicio que corre **en el propio proliant, fuera de Docker**, y envía un latido a [Healthchecks.io](https://healthchecks.io) cada 5 minutos. Si los latidos dejan de llegar, Healthchecks envía un correo. Detecta justo lo que `ping` no ve: servidor con el kernel vivo pero el disco colgado.

## Qué comprueba
| Check en Healthchecks | Latido «OK» solo si… | Si falla |
| :--- | :--- | :--- |
| **Proliant - servidor** | la escritura + `fsync` en disco responde en < 30 s · los 5 contenedores están arriba · HTTP local (`5000` y `3000`) responde (< 500) · el watchdog de hardware está `active` · **el UPS (NUT) está `OL` y responde** · **el kernel no registró paradas ni errores del disco desde la ronda anterior** | `/fail` con el motivo; si se cuelga, **no envía nada** y la alarma salta por falta de latidos |
| **Proliant - sync_stock** | el último «Ciclo completado» de `sync_history.log` tiene < 45 min (con 15 min de gracia tras arrancar) | `/fail` con el motivo |

**Aviso de reinicio.** Al arrancar compara con el arranque anterior (`journalctl -b -1`): si no terminó con un cierre ordenado (`systemd-shutdown` / `Journal stopped`), envía `/fail` al check del servidor con el texto *«REINICIO INESPERADO»*. Mira además el registro del BMC (`ipmitool sel elist`): con pulsación del botón de encendido lo marca como **reinicio manual forzado**; sin ella, como *«probablemente el watchdog (o un corte de luz)»*. El latido normal se omite en la primera ronda para que la alerta se mantenga y la recuperación llegue 5 minutos después (cuando el servidor lleva sano un rato). Un reinicio ordenado no genera alerta.

**Veredicto orientativo (desde el 6/10/2026).** El correo de un reinicio inesperado incluye dos pistas para distinguir un corte de energía de un congelamiento con reinicio del watchdog:
- **Brecha** entre el último registro del arranque anterior y el kernel del nuevo. Referencias medidas en este servidor: ~113 s con corte inmediato (incidente del 6/10) y ~155 s con congelamiento + watchdog (prueba de pánico del 5/10, el watchdog tarda ~40 s). Umbral: 135 s.
- **Contador de ciclos de energía del SSD** (`Power_Cycle_Count`, vía `smartctl`): el monitor lo guarda en `/var/lib/proliant-monitor/state.json` en cada arranque y lo compara con el siguiente. Solo una pérdida de alimentación lo hace subir (hipótesis basada en los datos del 5 y 6/10; sigue validándose con cada incidente), junto con el de apagados inesperados.
Veredictos: *probable corte de energía* (SSD perdió alimentación + brecha corta), *probable congelamiento con reinicio por watchdog* (SSD alimentado + brecha larga), *reinicio manual* (botón en el BMC) o *indeterminado*. Es orientativo, no una prueba.

**Eventos del disco (desde el 12/10/2026).** Cada ronda lee el registro del kernel desde la ronda anterior y busca paradas o errores del disco: `ata*: exception`, `failed command`, `hard resetting link`, `SRST failed`, `limiting speed`, `I/O error`, `EXT4-fs error`, etc. (no `SATA link up/down`, que son normales al arrancar). Si hay alguno envía `/fail` con las primeras 8 líneas y, en la ronda siguiente, el latido normal produce el correo de recuperación. Sirve para las paradas que el disco **supera solo** (como la del 8/10 a las 11:01) y que la prueba de escritura de 30 s no ve. La hora de la última lectura se guarda en `/var/lib/proliant-monitor/disk_scan.txt` para no repetir ni perder eventos tras un reinicio. Para simular sobre un intervalo: `monitor.py disk-events --since 'AAAA-MM-DD HH:MM:SS' [--until ...]`.

## Archivos
- `monitor.py` → `/opt/lapalma/proliant-monitor/monitor.py` (solo librería estándar de Python).
- `proliant-monitor.service` → `/etc/systemd/system/proliant-monitor.service` (`Restart=always`).
- `/etc/proliant-monitor.env` (**secreto**, modo 600, solo en el servidor): URL de aviso `HC_SERVIDOR` y `HC_SYNC_STOCK`, `INTERVAL`, `SYNC_MAX_AGE_MIN`, `DISK_TIMEOUT`, `CONTAINERS`. Las URL originales están en `../.env`.

## Operación
```bash
sudo systemctl status proliant-monitor
sudo journalctl -u proliant-monitor -f                     # ver los avisos (nunca imprime las URL)
sudo python3 /opt/lapalma/proliant-monitor/monitor.py check --dry-run          # ronda simulada
sudo python3 /opt/lapalma/proliant-monitor/monitor.py boot-report --boot -1 --dry-run   # qué diría el informe de arranque
```
Si cambias la lista de contenedores del servidor, edita `CONTAINERS` en `/etc/proliant-monitor.env` y `sudo systemctl restart proliant-monitor`; si no, saltará una alerta por contenedor «caído».

## Configuración en Healthchecks
Dos checks de tipo **Simple**, periodo **5 minutos**, gracia **10 minutos**, con la integración de correo activada. La alerta llega unos 15 minutos después del último latido bueno. Plan gratuito: 20 checks y 100 entradas de historial por check (≈ 8 h a un latido cada 5 min); las alertas por correo no dependen de ese historial.

## Limitaciones
- Comparte la suerte del servidor: si el servidor muere, **la ausencia de latidos es la alarma**.
- No distingue con certeza un reinicio del watchdog de un corte de luz: da un veredicto orientativo (ver arriba), calibrado con solo dos casos.
- Si Healthchecks.io o la salida a Internet fallan, no hay alerta (reintenta 3 veces por aviso).
- `postfix` del servidor está roto y no se usa: los correos los envía Healthchecks.
