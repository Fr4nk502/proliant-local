# Diagnóstico de Caída Repentina - Servidor HP ProLiant ML150 G5

Este documento presenta el análisis técnico y diagnóstico de la caída del servidor **ProLiant ML150 G5** ocurrida la madrugada del **24 de junio de 2026**.

---

## 1. Resumen Ejecutivo
El servidor ProLiant ML150 G5 experimentó una pérdida total de conexión y respuesta a las **03:22:31 CST**. El sistema no respondió a solicitudes de red ni locales hasta que se realizó un **apagado forzado físico** y posterior encendido a las **07:07:19 CST**.

El análisis de los registros internos del sistema y de las métricas de rendimiento descarta por completo una sobrecarga de recursos (CPU, memoria o disco). La caída se clasifica como un **bloqueo repentino a nivel de hardware o kernel (Hard Lockup)**, altamente consistente con la degradación física de los componentes de un servidor con aproximadamente 18 años de antigüedad.

---

## 2. Cronología del Suceso (Timeline)

| Hora (CST) | Evento / Estado | Detalles del Registro / Observaciones |
| :--- | :--- | :--- |
| **03:20:05** | Última actividad de servicio | El servicio `sysstat-collect.service` se ejecuta y finaliza correctamente. El sistema registra métricas normales. |
| **03:22:31** | **Último Registro en OS** | `tailscaled[30895]: magicsock: derp-16 does not know about peer [kaBiq], removing route` |
| **03:22:32 - 07:07:18** | **Silencio Absoluto (Congelamiento)** | **Sin registros en el sistema.** Servicios recurrentes (como cron de cada 10 minutos) no se ejecutaron. El sistema estaba completamente inerte pero encendido. |
| **07:07:19** | **Reinicio del Sistema** | Primera entrada del kernel en el nuevo arranque: `x86/cpu: VMX (outside TXT) disabled by BIOS` |
| **07:12:33** | Verificación de Uptime | El servidor ya se encuentra en línea y operativo. Uptime: 5 minutos. |

---

## 3. Métricas de Rendimiento antes de la Caída
Gracias al recolector de actividad del sistema (`sysstat`), pudimos extraer las métricas exactas del servidor en los momentos previos al congelamiento:

### A. Uso de CPU (00:00 - 03:20)
El procesador se encontraba prácticamente sin carga alguna, operando en un estado de reposo casi total:

| Hora (CST) | % User (Usuario) | % System (Sistema) | % IOWait (Espera Disco) | **% Idle (Inactivo)** |
| :--- | :---: | :---: | :---: | :---: |
| **03:00:05** | 0.06% | 0.04% | 0.05% | **99.84%** |
| **03:10:05** | 0.07% | 0.05% | 0.05% | **99.84%** |
| **03:20:05** | 0.06% | 0.04% | 0.04% | **99.86%** |
| **Promedio Diario** | **0.06%** | **0.04%** | **0.05%** | **99.85%** |

### B. Uso de Memoria RAM
La memoria RAM se mantuvo completamente estable y sin indicios de fugas de memoria (*memory leaks*):
* **Memoria Total:** 16 GB (15,991 MB)
* **Memoria Usada:** ~863 MB (5.27% de uso constante)
* **Memoria Disponible:** ~14.9 GB
* **Uso de SWAP:** 0% (0 MB usados de 4 GB)

### C. Carga del Sistema (Load Average)
* **Carga (1 min / 5 min / 15 min):** `0.00 / 0.00 / 0.00`
* **Procesos Bloqueados (Blocked):** 0

> [!NOTE]
> Estos datos confirman que **no hubo ningún pico de tráfico, bucle infinito, ni falta de memoria (OOM)** que provocara la caída. El servidor estaba "durmiendo" plácidamente cuando se interrumpió su funcionamiento.

---

## 4. Análisis Técnico y Posibles Causas

Un congelamiento repentino y absoluto sin registro de pánico de kernel (*Kernel Panic*) ni volcados de memoria (*Core Dumps*) en el disco apunta a tres posibles escenarios físicos, potenciados por la arquitectura del **HP ProLiant ML150 G5** (lanzado originalmente al mercado alrededor de 2007-2008):

### 1. Inestabilidad Eléctrica / Degradación de la Fuente (PSU)
* **Mecánica:** Los capacitores electrolíticos de las fuentes de poder envejecen y pierden capacidad de filtrado. Con el tiempo, esto genera micro-caídas de voltaje o "ruido" en las líneas de alimentación (especialmente en la línea de 12V que alimenta al procesador).
* **Resultado:** Si el voltaje cae por debajo del umbral mínimo aunque sea por un milisegundo, la CPU entra en un estado de protección térmica/eléctrica instantáneo o se congela el bus del sistema, impidiendo al sistema operativo procesar instrucciones o escribir logs.

### 2. Bloqueo del Controlador de Almacenamiento (SAS/RAID)
* **Mecánica:** El servidor utiliza el controlador LSI SAS/SATA a través del driver `mptsas`. Si este componente físico o el bus PCI-Express asociado sufre un fallo térmico o eléctrico repentino, el sistema pierde instantáneamente el acceso a los discos.
* **Resultado:** El kernel de Linux sigue intentando funcionar en memoria RAM por unos segundos, pero al no poder leer ni escribir en el disco duro, no puede registrar el fallo en `/var/log/syslog` o `journald`. El sistema queda congelado en un bucle infinito esperando respuesta del disco.

### 3. Fatiga Térmica e Instabilidad de la Placa Base
* **Mecánica:** Tras casi dos décadas de ciclos térmicos (calor/frío), las soldaduras BGA de los chips (como el puente norte/sur de la placa base) o los capacitores de la placa base alrededor del socket del procesador (VRMs) sufren fatiga de material.
* **Resultado:** Fallo espontáneo del hardware que detiene los relojes del sistema (*system clocks*), provocando un congelamiento instantáneo.

---

## 5. Recomendaciones y Siguientes Pasos

Dado que el servidor ya tiene un rol activo y ha vuelto a funcionar normalmente tras el ciclo de energía, se sugieren las siguientes acciones para mitigar y prevenir futuros incidentes:

### 1. Inspección Física del Servidor (Mantenimiento Preventivo)
* **Limpieza de Polvo:** El polvo acumulado en los disipadores de los procesadores Xeon y en la fuente de poder puede causar micro-sobrecalentamientos invisibles para el sistema operativo.
* **Inspección Visual de Capacitores:** Abrir la tapa lateral y verificar que no existan capacitores "hinchados", deformados o con líquido derramado en la placa base.
* **Cambio de Pasta Térmica:** Si nunca se ha realizado, la pasta térmica de los procesadores (que probablemente sea la original de hace más de 15 años) estará completamente seca y solidificada, perdiendo conductividad térmica.

### 2. Monitoreo de Hardware a Nivel Físico (BMC/IPMI)
* El ProLiant ML150 G5 incluye un chip de administración remota **LO100i (Lights-Out 100i)** compatible con el estándar **IPMI 2.0**.
* **Acción:** Si la interfaz de red del LO100i está conectada y configurada, es posible acceder a su consola web o interrogarla mediante la red interna para revisar el **System Event Log (SEL)** del hardware, el cual registra fallos de energía, fallos de ventiladores o alertas de temperatura incluso si el sistema operativo se congeló.

### 3. Plan de Contingencia / Obsolescencia
* **Consideración Crítica:** Un servidor de generación G5 ha superado por mucho su vida útil de diseño (típicamente 5-7 años). Aunque son máquinas sumamente robustas, la probabilidad de un fallo catastrófico permanente en la placa base o la fuente de poder se incrementa exponencialmente cada año.
* **Recomendación:** Asegurar que las tareas de sincronización y los servicios que corren en este servidor tengan respaldos externos diarios y automatizados. Se aconseja ir planificando la migración de estos servicios a un hardware más moderno o una máquina virtualizada.

---

# 🚨 Incidente #2: Congelamiento en Fin de Semana (14 de Agosto de 2026)

## 1. Resumen del Suceso
El servidor volvió a presentar un congelamiento total durante el fin de semana al quedar en reposo completo tras el cierre de operaciones. El equipo no respondió a la red hasta que se realizó un reinicio forzado el lunes 17 de agosto a las **07:26 CST**.

## 2. Cronología y Métricas

| Hora (CST) | Evento / Estado | Observaciones |
| :--- | :--- | :--- |
| **Viernes 14 Ago - 14:02:25** | Desconexión SSH | Cierre de sesión remota de usuario. El servidor queda en reposo absoluto. |
| **Viernes 14 Ago - 18:40:00** | Métricas SAR previas | **CPU:** 99.9% libre (`%idle: 99.90%`), **RAM:** 5.13% en uso (~15 GB libres), **Carga:** 0.00. |
| **Viernes 14 Ago - 18:45:01** | **Último Registro en OS** | `CRON: (root) CMD (command -v debian-sa1 > /dev/null && debian-sa1 1 1)` |
| **14 Ago 18:45 - 17 Ago 07:26** | **Hard Freeze (Silencio)** | Ningún servicio recurrente ni log se registró durante más de 60 horas. |
| **Lunes 17 Ago - 07:26:28** | Reinicio Manual | Encendido físico por botón tras hard reset. |

## 3. Causa Raíz Identificada: Incompatibilidad de C-States / Ahorro de Energía en Reposo

* **Arquitectura:** Procesadores **Intel Xeon E5405 (Harpertown / LGA771)** con Chipset Intel 5100 y BIOS HP (fecha 2009).
* **Mecánica del fallo:** Los kernels modernos de Linux (Ubuntu 24.04 con Linux 6.8) implementan controladores de energía avanzados (`intel_idle`, `acpi_idle`, PCIe ASPM). Cuando el servidor permanece inactivo por horas, el kernel intenta llevar la CPU y el bus PCIe a estados de suspensión profunda (*Deep C-States / C3 / C6*).
* El microcódigo y chipset de 2008-2009 no soportan adecuadamente estas transiciones en reposo extremo, provocando un bloqueo de hardware inmediato (*hard CPU lockup*) donde el procesador detiene la ejecución de instrucciones sin poder registrar un *kernel panic*.

## 4. Solución Aplicada (17 de Agosto de 2026)

Se desactivaron los estados C profundos y el ahorro de energía PCIe en el kernel para forzar al procesador a mantenerse en estado C1 estable (sin caídas de voltaje de reposo):

1. **Configuración en `/etc/default/grub`:**
   ```bash
   GRUB_CMDLINE_LINUX_DEFAULT="processor.max_cstate=1 intel_idle.max_cstate=1 pcie_aspm=off"
   ```
2. **Aplicación:**
   ```bash
   sudo update-grub
   sudo reboot
   ```
3. **Verificación post-reinicio:**
   ```bash

---

# 🚨 Incidente #3: Congelamiento de Madrugada en Reposo (24 de Agosto de 2026)

## 1. Resumen del Suceso
El servidor sufrió un congelamiento de espacio de usuario (*Userspace / I/O Lockup*) la madrugada del **lunes 24 de agosto a las 01:50:10 CST** tras operar continuamente durante más de 110 horas (desde el 19 de agosto). El sistema respondió al `ping` de red (interrupciones de kernel en RAM activas), pero los procesos de disco y autenticación SSH quedaron suspendidos hasta el hard reset manual a las **07:26 CST**.

## 2. Cronología y Métricas del Congelamiento

| Hora (CST) | Evento / Estado | Detalles del Registro / Métricas |
| :--- | :--- | :--- |
| **Mié 19 Ago - 13:06** | Inicio de Ciclo Operativo | Servidor encendido y en producción continua. |
| **Lun 24 Ago - 01:40** | Métricas SAR normales | **CPU:** 99.91% inactivo (`%idle: 99.91%`), **RAM:** 5.00% (~15 GB libres), **Carga I/O:** 0.76 tps. |
| **Lun 24 Ago - 01:50:10** | **Último Registro en OS** | `systemd[1]: Starting sysstat-collect.service - system activity accounting tool...` (No llegó a completarse). |
| **01:50:10 - 07:26:14** | **Bloqueo Zombie (5h 36m)** | Ping activo, pero `sshd` sin responder banner SSH. |
| **Lun 24 Ago - 07:26:28** | Reinicio Manual | Hard reset físico ejecutado por el usuario. Servidor operativo. |

## 3. Causa Raíz
A pesar del ajuste previo `max_cstate=1`, el hardware de 18 años (Xeon LGA771, chipset Intel 5100 y controlador SAS LSI `mptsas`) sufre inestabilidad cuando el sistema operativo entra en reposo extremo (*deep idle*) con temporizadores dinámicos (`nohz` / *tickless kernel*). Cuando la carga es cercana a 0W, las fluctuaciones de voltaje en la fuente y el apagado de relojes del bus PCI congelan el bus de almacenamiento SAS.

## 4. Acciones Correctivas
1. **Kernel Timer & Idle Tweaks (`/etc/default/grub`):** Forzar `nohz=off` e `intel_idle.max_cstate=0 processor.max_cstate=0` para que el reloj de interrupciones nunca se apague.
2. **Heartbeat de Mantenimiento:** Tarea recurrente cada 5 minutos que mantenga despierto el bus de almacenamiento.
3. **Regla de Rescate SSH en Red Local (UFW):** Permitir acceso SSH desde la subred local `172.16.0.0/16` para no depender exclusivamente de Tailscale durante fallos de red.

---

# 🚨 Incidente #4: Congelamiento de Fin de Semana (11 al 14 de Septiembre de 2026)

## 1. Resumen del Suceso
El servidor operó continuamente de lunes 7 a viernes 11 de septiembre (~106 horas continuas). El **viernes 11 de septiembre a las 17:53:26 CST** (al concluir la jornada laboral y cesar el tráfico de oficina), el sistema entró nuevamente en bloqueo de espacio de usuario / disco (*I/O Lockup*). Permaneció en estado "zombie" durante **66 horas y 46 minutos** (todo el fin de semana) hasta el reinicio físico forzado el lunes 14 de septiembre a las **12:39 CST**.

## 2. Cronología y Métricas

| Hora (CST) | Evento / Estado | Detalles del Registro / Métricas |
| :--- | :--- | :--- |
| **Lun 07 Sep - 07:53** | Inicio de Ciclo Operativo | Arranque del sistema con kernel 6.8.0-139-generic. |
| **Vie 11 Sep - 17:40 - 17:50** | Métricas SAR normales | **CPU:** 99.90% libre, **RAM:** 5.16% en uso (~15 GB libres), Carga: 0.00. |
| **Vie 11 Sep - 17:50:01** | Última ejecución Heartbeat | `CRON: (root) CMD (/usr/bin/touch /var/log/.heartbeat && /usr/bin/sync)` |
| **Vie 11 Sep - 17:53:26** | **Último Registro en OS** | `canonical-livepatch.canonical-livepatchd[1001]: Client information is recent, not refreshing.` |
| **11 Sep 17:53 - 14 Sep 12:39** | **Bloqueo Zombie (66h 46m)** | Ping ICMP y procesos en RAM activos; disco SAS/SSH suspendidos. |
| **Lun 14 Sep - 12:39:42** | Reinicio Manual | Hard reset físico ejecutado en oficina. Servidor 100% operativo. |

## 3. Diagnóstico Técnico
Se confirma que el congelamiento ocurre de forma consistente en el **punto exacto de transición de actividad a reposo extremo (viernes por la tarde)**. El microcódigo y chipset Intel 5100 sufren inestabilidad térmica/eléctrica en la transición abrupta de carga activa a reposo total tras el fin de la jornada laboral.

## 4. Solución Definitiva Implementada (14 de Septiembre de 2026)
* **Desactivación del Modo Sueño en `sync_stock`:**
  * En `/opt/lapalma/sync_stock/.env`: `ENABLE_SLEEP_MODE=false`.
  * En `/opt/lapalma/sync_stock/auto_sync.py`: Se añadió el bypass para operar en modo **24/7 continuo** (eliminando el sueño de 12 horas nocturnas y 41 horas de fin de semana).
  * **Efecto:** El servidor ejecuta una sincronización real cada 30 minutos permanentemente (ejercitando CPU, memoria, red y disco SAS), garantizando que el hardware nunca caiga en inactividad prolongada y manteniendo el stock de Shopify/BigCommerce actualizado las 24 horas.

---

# 🚨 Incidente #5: Congelamiento de Domingo (27 al 28 de Septiembre de 2026)

## 1. Resumen y Cronología
* **Momento del fallo:** **Domingo 27 de Septiembre a las 08:30:02 CST**.
* **Último registro del sistema:** `systemd[1]: Finished sysstat-collect.service - system activity accounting tool.`
* **Duración del congelamiento:** **23 horas seguidas** (desde las 08:30 AM del domingo hasta las 07:33 AM del lunes 28).

## 2. Causa Raíz Descubierta: `sync_stock` Seguía Durmiendo en Docker
Al auditar los registros internos de `/opt/lapalma/sync_stock/logs/sync_history.log`, se descubrió la causa exacta:
* El contenedor `sync_stock_worker` **siguió entrando en reposo profundo todos los días a las 19:00 y los fines de semana a las 14:00**:
  ```text
  2026-09-26 14:00:39 - INFO - 💤 MODO SUEÑO INTELIGENTE: Fuera de ventana operativa.
  2026-09-26 14:00:39 - INFO - 🔔 Próximo inicio: 2026-09-28 07:00:00
  2026-09-26 14:00:39 - INFO - 🛌 Durmiendo 41.0 horas...
  ```
* **¿Por qué?** En `docker-compose.yml`, el archivo `auto_sync.py` no estaba montado como volumen (`volumes: - ./logs:/app/logs`), sino "empaquetado" dentro de la imagen antigua de Docker. Al hacer `docker compose restart`, el contenedor siguió ejecutando el código viejo sin la directiva `ENABLE_SLEEP_MODE`.
* Al pasar más de 10 horas seguidas en silencio absoluto durante el domingo por la mañana, la placa base de 2008 volvió a sufrir el corte de reloj / congelamiento de bus.

## 3. Corrección Definitiva (Aplicada el 28 de Septiembre de 2026)
1. **Montaje de Volúmenes en `docker-compose.yml`:**
   Se agregaron los montajes directos para que el contenedor use el código y variables del servidor en vivo:
   ```yaml
   volumes:
     - ./logs:/app/logs
     - ./auto_sync.py:/app/auto_sync.py
     - ./.env:/app/.env
   ```
2. **Reconstrucción de Imagen y Contenedor:**
   Se ejecutó `docker compose up -d --build auto-sync-worker`, recreando la imagen y el contenedor.
3. **Verificación Exitosa:**
   * `docker exec sync_stock_worker grep ENABLE_SLEEP_MODE /app/auto_sync.py` confirmó que el código con bypass 24/7 está presente y activo.
   * `docker exec sync_stock_worker env` confirmó `ENABLE_SLEEP_MODE=false`.
   * El log en vivo confirmó el ciclo completado a las 07:41 CST, garantizando ciclos activos cada 30 minutos sin interrupción nocturna ni de fin de semana.

---

# 🚨 Incidente #6: Bloqueo por Auto-Refresh de Snapd (1 al 2 de Octubre de 2026)

## 1. Resumen y Cronología
* **Comportamiento de `sync_stock`:** Operó **impecablemente 24/7** cada 30 minutos (ciclos activos a las 21:13, 21:44, 22:14 CST). El modo 24/7 funcionó y no hubo reposo de la aplicación.
* **Momento exacto del fallo:** **Jueves 1 de Octubre a las 22:39:03 CST**.
* **Último registro en el sistema operativo:**
  ```text
  oct 01 22:38:54 proliant-server snapd[950]: storehelpers.go:919: cannot refresh: snap has no updates available...
  oct 01 22:39:01 proliant-server systemd[1]: Reloading requested from client PID 22194 ('systemctl') (unit snapd.service)...
  oct 01 22:39:03 proliant-server systemd[1]: Reloading finished in 1619 ms.
  oct 01 22:39:03 proliant-server systemd[1]: Mounting snap-snapd-28254.mount - Mount unit for snapd, revision 28254...
  oct 01 22:39:03 proliant-server kernel: loop6: detected capacity change from 0 to 91568
  oct 01 22:39:03 proliant-server systemd[1]: Mounted snap-snapd-28254.mount - Mount unit for snapd, revision 28254.
  ```
* **Duración del congelamiento:** **8 horas y 26 minutos** (desde las 22:39 PM del jueves hasta el reinicio físico a las 07:05 AM del viernes 2 de octubre).

## 2. Causa Raíz: Inestabilidad de `snapd` en Hardware Legacy
* La actualización automática de `snapd` se disparó en segundo plano a las 22:38 CST (`snap refresh`).
* Al descargar la revisión 28254 de `snapd`, el demonio invocó `systemctl daemon-reload`, creó el dispositivo de bucle `loop6` y montó el sistema de archivos squashfs.
* En la arquitectura de 2008 (driver LSI SAS `mptsas` y chipset Intel 5100), la recarga del árbol de dependencias de `systemd` (PID 1) simultánea con el montaje de dispositivos loop bloqueó la cola VFS de E/S del controlador SAS, produciendo un **Hard Deadlock**.

## 3. Plan de Acción
1. **Desactivar el auto-refresh agresivo de Snap o eliminar Snapd por completo:**
   En este servidor, Snap solo aloja `canonical-livepatch`. Ni Docker, ni PostgreSQL, ni Python, ni Tailscale dependen de Snap.
2. Si se desea mantener `canonical-livepatch`, pausar los refrescos automáticos de Snap (`snap set system refresh.hold=...`) o migrar las actualizaciones de seguridad exclusivamente a `unattended-upgrades` nativo de APT.

> **Seguimiento:** `snapd` se eliminó por completo el 2 de octubre a las 07:15 (`apt-get purge -y snapd`). El congelamiento del Incidente #7 ocurrió **sin snapd en el sistema**, por lo que snapd no era la única causa.

---

# 🚨 Incidente #7: Congelamiento durante la revisión AIDE (4 de Octubre de 2026)

## 1. Resumen y Cronología
* **Momento del fallo:** **Domingo 4 de Octubre a las 02:45:01 CST** (último registro del sistema operativo: la tarea cron del heartbeat).
* **Reinicio:** hard reset manual el **lunes 5 de Octubre a las 07:08 CST** (registrado por el BMC como pulsación del botón de encendido; arranque a las 07:10:30).
* **Duración del congelamiento:** **28 horas 23 minutos.**
* **Estado de la red durante el congelamiento:** no se comprobó (no se verificó si respondía al `ping`).
* **Estado antes del fallo:** el servidor llevaba 1 día y 19 horas en línea (desde el 2 de octubre a las 07:06), con el kernel `6.8.0-142-generic` y los parámetros ya aplicados: `processor.max_cstate=0 intel_idle.max_cstate=0 nohz=off idle=poll pcie_aspm=off`. `sync_stock` operaba en modo 24/7 (último ciclo del worker a las 02:22:40, sin errores; el siguiente habría sido a las 02:52).

## 2. Evidencia recogida

| Comprobación | Resultado |
| :--- | :--- |
| **Registros del kernel / systemd** (boot anterior) | Sin pánico del kernel, sin errores de disco, sin `hung task`, `soft lockup`, `MCE` ni mensajes térmicos. Silencio total tras las 02:45:01. |
| **Métricas `sysstat` (sar)** | 02:20–02:40 CPU usuario 5–13 %, `iowait` hasta 0,73 %, memoria disponible ~14,5 GB, SWAP 0 %, carga 1,0. Sin falta de memoria. |
| **Memoria (EDAC)** | `ce_count=0` y `ue_count=0`: sin errores de memoria corregidos ni sin corregir. |
| **Temperatura CPU (`coretemp`)** | 38–48 °C en el arranque actual: sin indicio de sobrecalentamiento. |
| **Registro de eventos del BMC (SEL, LO100i)** | Leído por `/dev/ipmi0` (solo lectura). 383 entradas, el registro está **lleno (0 libres)** aunque sigue anotando. Desde junio de 2026 **solo hay pulsaciones del botón de encendido** (los hard resets); **no hay** eventos de fuente de poder, ventiladores, temperatura ni memoria. |
| **Hardware** | ProLiant ML150 G5, BIOS `O17` (15/01/2009). Controlador **LSI SAS1064ET (`mptsas`)**; disco del sistema **Kingston SA400S3 (SSD de consumo, firmware B1H5)** conectado a ese controlador. Los puertos SATA de la placa (ICH9) están libres (`SATA link down`). |
| **Driver `mptsas`** | En cada arranque aparecen avisos `UBSAN: array-index-out-of-bounds` en `mptsas.c` (defecto conocido del driver con este controlador y el kernel 6.8). No se vieron *resets* ni *timeouts* del controlador en el registro. |

## 3. Hallazgo clave: dos congelamientos coinciden con la revisión AIDE en curso

El servicio `dailyaidecheck` (AIDE) recorre todo el sistema de archivos durante unos **45 minutos** (≈43 min de CPU, mucha lectura de disco) y su hora de inicio cambia cada día (entre las 02:15 y las 08:01).

| Congelamiento | Último registro | AIDE |
| :--- | :--- | :--- |
| **4 Oct** | 02:45:01 | **Inició a las 02:15:41 y nunca terminó** (30 min en ejecución). |
| **29 Sep** | 03:55:01 | **Inició a las 03:35:39 y nunca terminó** (20 min en ejecución). |
| 1 Oct | 22:39:03 | AIDE ya había terminado ese día; coincide con el montaje de `snapd` (Incidente #6). |
| 27 Sep | 08:30:02 | AIDE ya había terminado (03:14–04:01); sistema en reposo. |
| 26 Sep | 22:15:01 | AIDE ya había terminado (03:43–04:25); sistema en reposo. |

En los demás días AIDE terminó sin incidentes (entre 42 y 47 minutos), por lo que **no es la causa única**: es un disparador más.

## 4. Conclusión (hipótesis de trabajo, no confirmada)
* El patrón ya **no encaja solo con el reposo profundo** (C-states): los congelamientos ocurren también con carga sostenida de disco (AIDE) y con eventos de E/S (montaje de `snapd`), y ya no se resuelven con `idle=poll`, `max_cstate=0` ni `nohz=off`.
* El punto en común es la **ruta de almacenamiento**: controlador LSI SAS1064E (driver `mptsas`) + SSD de consumo. Un cuelgue del controlador o del bus impide escribir en el registro, lo que explica el silencio absoluto.
* El BMC no registró fallos eléctricos ni térmicos. Eso no descarta una micro-caída de voltaje (el BMC puede no capturarla), pero no hay evidencia a favor.
* Frecuencia: antes del 23 de septiembre hubo 9 días sin reinicio (14–23 Sep); desde el 23 de septiembre el servidor se congela cada **1 a 3 días** (26/09, 27/09, 29/09, 01/10, 04/10).

## 5. Acciones propuestas
1. ✅ **APLICADA el 5 de Octubre de 2026 (07:30 CST): AIDE en pausa hasta después de CyberDays (23/10/2026).** Permite comprobar si los congelamientos paran sin la carga de 45 minutos de AIDE.
   * **Qué se hizo:** `sudo systemctl disable --now dailyaidecheck.timer` y `sudo systemctl stop dailyaidecheck.service`. Al reiniciar el servidor el timer **no** vuelve a activarse (está deshabilitado, no solo detenido).
   * **Por qué hizo falta detener también el servicio:** el timer tiene `Persistent=true`, así que tras el reinicio manual lanzó la revisión atrasada a las 07:22:45; se interrumpió a los 8 minutos. No causó daño: la base de referencia `/var/lib/aide/aide.db` (del 07/09) no se tocó; solo quedó un `aide.db.new` vacío de esa ejecución interrumpida.
   * **Estado verificado:** timer `disabled/inactive`, sin procesos `aide`, sin entrada en `systemctl list-timers`.
   * **Para reanudar (después del 23/10/2026):**
     ```bash
     sudo systemctl enable --now dailyaidecheck.timer
     ```
     Considerar entonces dejarlo **semanal** y con prioridad baja de disco (`ionice -c3`) en lugar de diario.
   * **Efecto en seguridad:** durante la pausa no hay revisión de integridad de archivos. `auditd` y `fail2ban` siguen activos. Si el servidor se mantiene estable sin AIDE hasta el 23/10, AIDE es sospechoso de ser disparador del congelamiento; si se congela igual, se descarta como causa.
   * **Qué observar:** cualquier congelamiento nuevo mientras AIDE esté pausado se anota como Incidente #8, indicando la hora del último registro.
2. ✅ **APLICADA el 5 de Octubre de 2026 (apagado 09:04, encendido 09:42): SSD movido del controlador LSI a un puerto SATA de la placa (ICH9).**
   * **Procedimiento:** contenedores detenidos con `docker stop -t 60`, `sync`, `systemctl poweroff` (cierre limpio, registrado en el journal). Se cambió el cable y se encendió; arrancó sin tocar la BIOS.
   * **Antes:** disco en `pci 0000:01:00.0 / host4` (LSI SAS1064E, driver `mptsas`), enlace SATA a 1,5 Gb/s.
   * **Después:** disco en `pci 0000:00:1f.5 / ata4` (ICH9, driver `ata_piix`), enlace a **3,0 Gb/s**; `lsblk` igual, raíz LVM montada, 5 contenedores levantados solos, base de promociones íntegra, sin errores de disco/enlace en `dmesg`.
   * **`mptsas` en lista negra (5/10/2026 09:55):** tras el cambio el controlador LSI seguía en el bus y el driver `mptsas` se cargaba (`host4: mptsas`, sin discos detrás, con los avisos UBSAN). Se creó `/etc/modprobe.d/blacklist-mptsas.conf` (`blacklist mptsas` + `install mptsas /bin/false`) y se regeneró el initramfs (`update-initramfs -u -k 6.8.0-142-generic`; la regla aparece dentro del initramfs). Antes se comprobó que nada depende del controlador (`sda` está en `host3`/placa, ningún módulo usa `mptsas`). **CONFIRMADO tras el reinicio de las 10:01:** `mptsas` no se carga (`lsmod` vacío), cero mensajes `mptsas`/UBSAN en `dmesg`, y solo quedan los `scsi_host` de `ata_piix` (el controlador LSI ya no se inicializa). **Para revertir:** borrar ese archivo y `sudo update-initramfs -u`. Solo se regeneró el initramfs del kernel actual (142); el 139 conserva el suyo. Si algún día el disco vuelve al controlador LSI, hay que revertir esto primero.
   * **Observación:** la unidad de DVD (`sr0`) ya no aparece tras mover el cable; probablemente se usó su puerto SATA. Sin importancia si no se usa.
   * **Nota:** `postfix@-.service` falla en cada arranque (falta `/etc/postfix/main.cf`); ya fallaba antes, sin relación con este cambio.
   * **Ventana de observación:** a partir de ahora (con AIDE en pausa **y** el SSD en la placa) cualquier congelamiento se anota como Incidente #8. Si el servidor se mantiene estable hasta el 23/10, reanudar AIDE (semanal, `ionice -c3`) para ver si por sí solo lo vuelve a provocar.
3. 🟡 **`ipmitool` y `smartmontools` INSTALADOS (5/10/2026); falta vaciar el SEL.** Comandos útiles (como root): `ipmitool sensor`, `ipmitool sdr elist`, `ipmitool sel elist`, `ipmitool mc info`. El mensaje `Received a response with unexpected ID 0 vs. 11` es ruido inofensivo de la interfaz KCS en este BMC. Pendiente: `smartmontools` para revisar el SSD, y vaciar el SEL (está lleno, 383 entradas, 0 libres) para no perder eventos futuros (`ipmitool sel clear`; guardar antes una copia con `ipmitool sel elist > sel-AAAAMMDD.txt`).
   * **Lectura de sensores (5/10/2026, ~08:30, servidor con poca carga):**

     | Sensor | Valor | Estado |
     | :--- | :--- | :--- |
     | Voltajes: 12 V / 5 V / 3,3 V / −12 V | 12,10 / 5,05 / 3,29 / −12,06 V | ok |
     | Voltajes auxiliares: 3,3 / 2,5 / 1,8 / 1,2 V | 3,26 / 2,54 / 1,83 / 1,22 V | ok |
     | CPU0 / CPU1 VCCP | 1,07 / 1,07 V | ok |
     | Ventiladores CPU0 / CPU1 | 2834 / 2768 RPM | ok |
     | Ventiladores trasero / frontal | 1400 / 1460 RPM | ok (umbral inferior 1000 RPM) |
     | Temperaturas CPU (4 dominios) | 21–26 °C | ok (umbral crítico 100 °C) |
     | DIMM trasero / Entrada de aire / PCI | 39 / 22 / 36 °C | ok |
     | CPU Prochot, VRM hot, IERR, NMI | sin eventos | ok |
     | Memory ECC, Therm-Trip, Watchdog, POST Error | sin lectura | — |

   * **Hallazgo: el LO100i NO está presente.** El sensor `LO100 Present` dice `Device Absent`, y el BMC no tiene configuración de red en ningún canal (comandos LAN rechazados). El equipo solo tiene el BMC básico accesible desde el propio servidor (`/dev/ipmi0`): **no hay reinicio remoto ni consola por red** (haría falta el módulo opcional LO100i, si existe para este modelo).
   * **Hallazgo: fuente de poder única y sin monitoreo.** `PS1 Present`, `PS2 Present` y `Red PS Present` aparecen `Device Absent` y `PS1/PS2 Status` y `PS Redundancy` sin lectura: el BMC no puede ver el estado de la fuente. No se puede confirmar ni descartar con este equipo la hipótesis de degradación de la fuente (Incidente #1).
   * **Equipo con 2 sockets de CPU** (`CPU Socket 0` y `CPU Socket 1` presentes).
   * **Lectura de la instantánea:** voltajes, ventiladores y temperaturas están normales, lo que **descarta sobrecalentamiento y ventiladores averiados**. Una foto con poca carga no descarta caídas breves de voltaje (el BMC consulta lento y no capta microcortes).
   * **Revisión SMART del SSD (5/10/2026, `smartctl -a /dev/sda`):**

     | Dato | Valor | Lectura |
     | :--- | :--- | :--- |
     | Modelo | Kingston SA400S37240G, 240 GB, firmware SBFKB1H5 | SSD de consumo, sin protección contra cortes de energía |
     | Estado general | **PASSED** | ok |
     | Errores registrados | 0 (`No Errors Logged`) | ok |
     | Sectores reasignados / no corregibles / fallos de escritura y borrado | 0 / 0 / 0 | ok |
     | Errores CRC de interfaz y errores de PHY SATA | 0 | el cable/enlace no muestra errores |
     | Vida restante / desgaste | 96 % / 3 % usado | ok |
     | Escritura acumulada | 2.872 GiB (host) | muy lejos del límite del disco |
     | Horas encendido / ciclos de encendido | 8.629 h (~360 días) / 1.274 | ciclos altos para ese tiempo |
     | **Apagados inesperados (`Unsafe_Shutdown_Count`)** | **87** | cortes de luz, congelamientos y hard resets |
     | Bloques defectuosos | 18 (valor `0/18`) | vigilar que no crezca |
     | Temperatura | 26 °C (máx. histórica 50 °C) | ok |
     | Enlace SATA | negociado a **1,5 Gb/s** (el disco admite 6 Gb/s) | límite del controlador LSI SAS1064E; sin errores asociados |
     | Prueba automática corta (self-test, 5/10/2026 08:56) | **Completed without error** (1 min, 8629 h) | ok; el servidor siguió estable (carga 0,00) |

   * **Conclusión SMART:** el SSD está **sano** y no muestra errores de medio ni de enlace. Eso **debilita la hipótesis de un disco que falla** y apunta más al controlador, al chipset o a la energía. El dato a vigilar son los **87 apagados inesperados**: un SSD de consumo sin protección contra cortes puede dañar su tabla interna con cada uno; hacen falta **respaldos fuera del equipo** (`data/` y lo demás de valor) y un **UPS**. La prueba corta ya se ejecutó sin errores. Opcional y pendiente: prueba **extendida** (`sudo smartctl -t long /dev/sda`, lee todo el disco y genera mucha E/S sostenida; hacerla con alguien presente y **no mientras se observa el efecto de pausar AIDE**, para no mezclar causas).
4. ✅ **Watchdog de hardware: INSTALADO y activo el 5 de Octubre de 2026 (~07:45 CST); falta la prueba de reinicio real.**
   * **Hardware usado:** el temporizador TCO del chipset **Intel ICH9R** (módulo `iTCO_wdt`). `hpwdt` no aplica (es para iLO, este equipo tiene LO100i) y el watchdog IPMI quedó como alternativa. El módulo no se cargaba solo; la BIOS no lo bloquea (`nowayout=0`, versión TCO 2, `TCOBASE=0x0860`).
   * **Archivos creados:**
     * `/etc/systemd/system/itco-wdt.service` → carga `iTCO_wdt` con `modprobe` y pide a systemd retomar el watchdog (`daemon-reexec`). **Corrección del 5/10/2026 09:46:** la primera versión usaba `/etc/modules-load.d/itco-wdt.conf`, pero Ubuntu pone `iTCO_wdt` en lista negra (`/lib/modprobe.d/blacklist_linux_*.conf`) y `systemd-modules-load` la respeta (`Module 'iTCO_wdt' is deny-listed`), de modo que **tras el primer reinicio el watchdog NO estaba activo** (no existía `/dev/watchdog`). Ese archivo se eliminó. El servicio nuevo está habilitado y se verificó en caliente (estado `active`, el tiempo restante se renueva); **CONFIRMADO tras el reinicio limpio del 5/10/2026 09:50:** `iTCO_wdt` se cargó solo (09:52:07), `systemd` registró `Using hardware watchdog 'iTCO_wdt', version 2, device /dev/watchdog0`, el estado es `active` (60 s), los 5 contenedores subieron y el SSD volvió a ata4 (ICH9, 3,0 Gb/s).
     * **Comprobar tras cualquier reinicio:** `ls /dev/watchdog0 && cat /sys/class/watchdog/watchdog0/state` (debe decir `active`).
     * `/etc/systemd/system.conf.d/10-watchdog.conf` → `[Manager]` con `RuntimeWatchdogSec=60`.
   * **Cómo funciona:** systemd (PID 1) alimenta el temporizador cada ~30 s. Si el sistema se congela y deja de alimentarlo, el chipset reinicia el servidor por hardware en ≤ 60 s (el segundo vencimiento del TCO provoca el reinicio, así que puede tardar hasta ~2 minutos), sin depender de nadie en la oficina. `sync_stock` y los demás contenedores arrancan solos (`restart: always`).
   * **Verificado:** `systemctl show` → `RuntimeWatchdogUSec=1min`; `/sys/class/watchdog/watchdog0/state` = `active`; el tiempo restante sube y baja (55 → 34 → 45 s), es decir, systemd lo está alimentando. Los 5 contenedores siguieron funcionando.
   * **Cómo saber si el watchdog reinició el servidor:** tras un arranque, `cat /sys/class/watchdog/watchdog0/bootstatus` → distinto de `0` indica que el último reinicio fue provocado por el watchdog. También `last -x reboot` mostrará un reinicio sin `shutdown` previo y sin pulsación de botón en el BMC.
   * **Cómo desactivarlo:** borrar `/etc/systemd/system.conf.d/10-watchdog.conf` y `/etc/modules-load.d/itco-wdt.conf`, luego `sudo systemctl daemon-reexec`.
   * **Limitaciones conocidas:**
     1. Si el congelamiento es un **bloqueo de disco con el kernel y systemd todavía vivos** (como los Incidentes #3 y #4: respondía al `ping`, no al SSH), systemd puede seguir alimentando el watchdog y no habría reinicio. Un segundo nivel posible: el paquete `watchdog` con una prueba de escritura en disco (reinicia si el disco no responde).
     2. Si el propio chipset se bloquea (no solo el CPU o el disco), el TCO tampoco puede reiniciar y haría falta el reinicio manual.
   * **Decisión (5/10/2026):** esperar unos días con AIDE en pausa. **Si el servidor se vuelve a congelar**, se añade el **segundo nivel**: instalar el paquete `watchdog` (pasa a alimentar el temporizador en lugar de systemd, con `RuntimeWatchdogSec=off`) con una prueba de escritura+`sync` en disco cada ~10 s y 3 minutos de margen antes de reiniciar; sin límite de carga ni de memoria. Motivo: la mayoría de los congelamientos siguen respondiendo al `ping`, lo que apunta a un bloqueo de disco/procesos con el kernel vivo, caso que el watchdog de systemd por sí solo podría no detectar. Antes de apoyarse en él, probarlo con un fallo forzado de la prueba.
   * **PRUEBA REAL REALIZADA (5/10/2026): el watchdog reinició el servidor.** Procedimiento: contenedores detenidos y `sync`; `kernel.sysrq=1` temporal; `echo c > /proc/sysrq-trigger` a las **09:59:07** (pánico del kernel; con `kernel.panic=0` el kernel se queda colgado y nadie alimenta el TCO). Resultado:
     * Sin intervención humana, el servidor volvió a arrancar (kernel a las **10:01:42**) y SSH respondió a las 10:02:57; los 5 contenedores subieron solos, la base de promociones íntegra, `/dev/watchdog0` activo de nuevo.
     * El registro del arranque anterior termina a las 09:59:07 (el instante del pánico), sin cierre ordenado, y el BMC **no** registró pulsación de botón (último evento: 05/10 07:09). `last -x` muestra el reinicio sin `shutdown` previo. Como `kernel.panic=0` y no hay `kdump`, **nada salvo el watchdog de hardware pudo reiniciarlo**.
     * **Tiempo estimado hasta el reinicio por hardware: ~40 s tras el pánico** (≈09:59:45), calculado restando al inicio del kernel (10:01:42) los ~115 s que tarda la BIOS/POST en este equipo (medido en el reinicio limpio de las 09:50–09:52). Es una estimación de ±15 s. El tiempo total hasta tener servicio fue de ~3 min 50 s.
     * **Salvedades:** (1) `bootstatus` quedó en `0` (debería indicar reinicio por watchdog); la BIOS o el chipset parecen limpiar el indicador, así que no sirve como prueba y **no debe usarse** para saber si un reinicio fue del watchdog (usar `last -x` sin `shutdown` previo, el fin abrupto del journal y la ausencia de pulsación en el SEL). (2) La medición automática de tiempos en la prueba (`dejó de responder a +206 s`) no es fiable: la conexión SSH reutilizada (ControlMaster) tardó en expirar. (3) Esta prueba valida el caso «kernel colgado/pánico»; **no** valida el caso «bloqueo de disco con el kernel y systemd vivos» (ver Limitaciones), que requiere el segundo nivel con el paquete `watchdog`.
     * **Costo:** el contador de apagados inesperados del SSD sube en 1 (era 87).
   * **Pendiente (opcional):** `kdump`/consola serie para obtener un volcado la próxima vez.
5. **Actualizar BIOS/firmware** si existe una versión posterior para el ML150 G5 (la actual es de 2009).
6. **Plan de contingencia para CyberDays (19–23/10):** las promociones están en la base SQLite (`data/promociones.db`) con respaldos automáticos, y al arrancar el worker aplica el estado correcto. El riesgo es que un congelamiento coincida con el inicio (19/10 00:00) o el fin (23/10 23:59) y el precio no cambie hasta que alguien reinicie el servidor.
7. ✅ **Monitor con avisos por correo (Healthchecks.io): INSTALADO el 5 de Octubre de 2026 (10:44).** Motivo: los congelamientos suelen seguir respondiendo al `ping`, y si el watchdog reinicia el servidor cuando nadie está en la oficina no habría forma de saberlo.
   * **Qué es:** servicio `proliant-monitor.service` (systemd, fuera de Docker, Python estándar) que cada 5 min comprueba escritura+`fsync` en disco, los 5 contenedores y el estado del watchdog, y los latidos van a dos checks de Healthchecks.io («Proliant - servidor» y «Proliant - sync_stock», periodo 5 min, gracia 10 min). Si dejan de llegar (servidor o disco colgado, sin red, sin luz) o llega un `/fail`, Healthchecks envía el correo.
   * **Aviso de reinicio:** al arrancar compara con el arranque anterior; si no terminó con cierre ordenado envía `/fail` («REINICIO INESPERADO») y, mirando el SEL del BMC, indica si hubo pulsación del botón (manual) o no (probablemente watchdog o corte de luz). Verificado con el historial real: el arranque anterior al pánico de prueba se clasifica como inesperado y el del reinicio limpio de las 09:50 como normal.
   * **Archivos:** código y guía en `proliant-local/monitor/` (`monitor.py`, `proliant-monitor.service`, `README.md`); instalados en `/opt/lapalma/proliant-monitor/` y `/etc/proliant-monitor.env` (secreto, modo 600, con las URL de aviso; las originales están en `proliant-local/.env`).
   * **Prueba real:** al arrancar el servicio envió el informe del pánico forzado de las 09:59 como alerta; **confirmado por el usuario (5/10/2026 ~10:50): llegaron los dos correos** (el «down» de las 10:44 con el texto de reinicio inesperado y el «up» de las 10:49).
   * **Si cambian los contenedores del servidor,** actualizar `CONTAINERS` en `/etc/proliant-monitor.env` y reiniciar el servicio, o saltará una alerta falsa.
   * **Limitaciones:** comparte la suerte del servidor (la ausencia de latidos es la alarma); no distingue con certeza watchdog de corte de luz (desde el 6/10/2026 el correo trae un **veredicto orientativo** basado en la brecha hasta el arranque y el contador de ciclos de energía del SSD; ver `monitor/README.md`); no cubre una caída de Healthchecks.io ni de la salida a Internet.
8. ℹ️ **UPS (5/10/2026):** el servidor tiene conectado un UPS pequeño (el que proporcionó la empresa). El sistema **no lo ve** (no hay dispositivo USB de energía ni software NUT/apcupsd), así que no se sabe si entra en acción ni el estado de su batería, y no puede ordenar un apagado limpio ante un corte largo. Decisión: trabajar con lo que hay y observar. Pendiente opcional: anotar modelo/capacidad (VA/W) y antigüedad de la batería, comprobar que cubre el consumo del servidor (2 CPU, ~200–300 W estimados), y si tiene puerto USB, conectarlo para monitorearlo con NUT.

## 6. Verificación de `sync_stock` tras el reinicio
* La base de promociones pasa la comprobación de integridad (`promo_store.py check`) y conserva las 17 promociones; 7 respaldos en `/opt/lapalma/sync_stock/data/backups` (el último del 05/10 a las 07:10).
* Los contenedores arrancaron solos (`restart: always`) y el primer ciclo del worker fue normal: 0 vigentes, 16 programadas, próximo cambio el 19/10/2026 a las 00:00.
* `sync_stock` **no** es la causa: el worker estaba en espera (último ciclo a las 02:22:40) cuando el sistema dejó de responder.

---

# 🚨 Incidente #8: Reinicio inesperado a media mañana (6 de Octubre de 2026)

## 1. Resumen
* **Momento:** **martes 6 de Octubre, entre las 11:02:45 y las 11:03:05 CST** (último registro del kernel a las 11:02:45). El servidor volvió a arrancar **solo** (kernel a las 11:04:38) y **sin pulsación del botón** en el BMC.
* **Cómo se supo:** el monitor de Healthchecks.io envió el correo «down» (11:05:38, «REINICIO INESPERADO») y el «up» (11:10). **Es la primera vez que el aviso se usa en un incidente real.** Se tardó en revisar porque la sesión SSH maestra (con MFA) había expirado.
* **Estado tras el reinicio:** los 5 contenedores arriba y `sync_stock` ciclando cada 30 min (sin ciclos perdidos relevantes), base de promociones íntegra, sin recuperación del journal de ext4, watchdog `active`.
* **Condiciones previas:** el arranque anterior duraba **25 h** (desde el 5/10 10:01). El servidor estaba **casi en reposo** (carga 0,00, CPU 99,9 % inactiva), con **AIDE en pausa**, el **SSD ya en el SATA de la placa** y **`mptsas` fuera**. No fue de madrugada, ni con carga, ni por AIDE.

## 2. Evidencia
| Dato | Observación |
| :--- | :--- |
| Registro del kernel | Continuo hasta las 11:02:45 (una línea UFW de difusión cada ~20 s) y luego silencio total; sin pánico ni errores. |
| Cierre | Sin cierre ordenado (`unclean`). El BMC **no** registró botón. |
| **Brecha hasta el arranque** | 113 s entre el último registro y el kernel. En la prueba de watchdog (pánico forzado) fueron **155 s** (≈ 40 s hasta que el watchdog reinicia + ~115 s de BIOS). 113 s es **más corto**: el reinicio fue casi inmediato, no tras un periodo de congelamiento. |
| **Contador de ciclos de energía del SSD** | `Power_Cycle_Count` pasó de **1274** (5/10 08:42) a **1276**: +1 por el apagado planificado del 5/10 09:04 y **+1 más**. Los reinicios limpios y el reinicio por watchdog de la prueba no lo habían incrementado, lo que apunta a que **hoy el disco perdió alimentación**. `Unsafe_Shutdown_Count`: 89 (era 88). (Sin lectura intermedia después de la prueba de watchdog: esta pista no es concluyente.) |
| **Red de la oficina** | La laptop `hermes-lab` (en la misma red) dejó de recibir las difusiones del router (normalmente cada 20 s) durante **95 s: de 11:03:05 a 11:04:40**. Un evento externo afectó a más de una máquina a la vez: el servidor se cayó en esos mismos segundos y volvió justo al reanudarse el tráfico. |

## 3. Conclusión — **CONFIRMADA por el usuario el 6/10/2026: hubo un corte de energía** (un vehículo chocó un poste en la esquina de la calle de la empresa). Quedó descartado un nuevo congelamiento; el watchdog no intervino. Se espera **otro corte programado** para reparar el poste.
**Lo más probable era una interrupción eléctrica o un reinicio de equipos de red en la oficina alrededor de las 11:03, no un nuevo congelamiento espontáneo ni el watchdog.** Tres pistas independientes coinciden (brecha corta, contador de energía del SSD, hueco simultáneo en la red). El UPS pequeño conectado al servidor no evitó el corte. Si el servidor se hubiera congelado y reiniciado por watchdog, el reinicio habría tardado ~40 s más.

## 4. Pendiente / acciones
1. **Preguntar en la oficina** si hubo una variación de luz o un reinicio del router/switch a las ~11:03 del 6/10, y revisar si el UPS pitó o registró la transferencia.
2. **Revisar el UPS** (capacidad en VA/W frente al consumo del servidor, antigüedad de la batería, autoprueba). Un UPS con batería agotada no cubre ni microcortes.
3. **El monitor funcionó:** detectó el reinicio y avisó por correo. **Mejora aplicada el 6/10/2026 (13:03):** el correo de un reinicio inesperado ahora trae un veredicto orientativo (brecha hasta el arranque + contador de ciclos de energía del SSD). Con los datos de este incidente, el informe habría dicho «PROBABLE CORTE DE ENERGÍA». El estado de referencia queda guardado en `/var/lib/proliant-monitor/state.json` (ciclos de energía 1276, apagados inesperados 89 a las 13:03 del 6/10).
4. **No se cambia nada en el servidor por este incidente.** Se sigue con la observación (AIDE en pausa, SSD en la placa, watchdog activo) hasta el 23/10; este evento **no cuenta** como congelamiento del Incidente #7 salvo que se confirme lo contrario.
5. **Corte programado pendiente (aviso del 6/10/2026):** la compañía eléctrica volverá a cortar la corriente para reparar el poste. Plan: preguntar la fecha/hora y duración; si el corte es largo y hay alguien presente, **apagar el servidor de forma ordenada** antes de que se agote el UPS pequeño (`docker stop -t 60` de los 5 contenedores, `sync`, `systemctl poweroff`); al volver la luz hay que **encenderlo con el botón** (con apagado ordenado no se enciende solo; con corte brusco sí, por la política «restaurar el estado anterior» del BMC). Esperar correos de Healthchecks (sin latidos → «down»; al volver, «up»); opcionalmente pausar los dos checks en la web de Healthchecks durante el corte. El SSD sumó 1 apagado inesperado por el corte de hoy (contador 89).
6. **Cambio de toma de corriente (6/10/2026, 14:32–14:46):** apagado ordenado por el usuario (contenedores detenidos con `docker stop -t 60`, `sync`, `poweroff`) para conectar el servidor a otro enchufe; encendido con el botón a las 14:46. Verificación completa: SSD en el SATA de la placa (3,0 Gb/s), `mptsas` fuera, SMART PASSED, watchdog `active`, 5 contenedores arriba, base de promociones íntegra (21 programadas, 1 finalizada), monitor activo con informe de arranque «clean», sensores normales, AIDE sigue pausado. **Dato para calibrar el monitor:** este apagado ordenado subió `Power_Cycle_Count` de 1276 a **1277** pero **no** `Unsafe_Shutdown_Count` (se mantiene en 89); es decir, el contador de ciclos de energía sube con cualquier pérdida de alimentación (limpia o no), y el de apagados inesperados solo con las bruscas. Como el informe de arranque solo se envía como alerta tras un apagado no ordenado, la lectura sigue siendo válida.

---

# Observación del 12 de Octubre de 2026 (revisión de fin de semana)

* **Estado:** 5 días 16 h encendido sin reiniciarse (desde el 6/10 14:46), carga ~0,02, 5 contenedores arriba, watchdog y monitor activos, 0 intentos de SSH fallidos, 295 ciclos de `sync_stock` completos, latidos 572–574 por día, base de promociones íntegra, SMART PASSED (sin sectores reasignados ni errores CRC; apagados inesperados 89, ciclos de energía 1277 sin cambio).
* **⚠️ Evento ATA aislado: jueves 8/10 a las 11:01:21.** El kernel registró en `ata4` (el SSD, en el SATA de la placa) un `WRITE DMA` sin respuesta (`exception Emask 0x0 ... frozen`, `failed command: WRITE DMA`), seguido de tres `hard resetting link` con `SRST failed (errno=-16)` y la recuperación del enlace (`SATA link up 3.0 Gbps`, `EH complete`). **Sin errores de E/S ni del sistema de archivos**; el monitor y `sync_stock` no lo notaron (la parada duró menos que el tiempo de espera de 30 s de la prueba de disco). Los contadores PHY del SSD subieron (`PhyRdy→PhyNRdy` de 1 a 4, `COMRESET` de 2 a 3). Un evento en 5,7 días; es **la primera vez que el disco deja rastro** de una parada (con el controlador LSI nunca se vio nada, aunque entonces hubo cuelgues silenciosos).
  * **Hipótesis:** (a) cable/conector SATA o alimentación del disco (el servidor se movió de sitio el 6/10), (b) microparada del SSD (firmware SBFKB1H5), (c) modo IDE heredado de la placa (sin NCQ, `depth 0/32`), (d) sag de voltaje (fuente única y UPS pequeño).
  * **Ideas, de menor a mayor esfuerzo:** vigilar si se repite; reasentar el cable de datos y la alimentación del SSD; añadir al monitor la detección de `ata4: exception`/`hard resetting link` (correo al instante); cambiar el modo SATA de la BIOS a AHCI; sustituir el cable; probar otro puerto SATA o SSD.
* **Mantenimiento pendiente:** reinicio por kernel nuevo `6.8.0-146` (instalado, en uso el 142) y 9 paquetes por actualizar, entre ellos `docker-ce`, `containerd.io` y `tailscale`. Programar una ventana con apagado ordenado de los contenedores (no urgente; tras el 14/10 o después de CyberDays).
* **Temperaturas:** ventiladores de CPU subiendo (2.834 rpm el 5/10 → 3.553 el 8/10 → ~4.100 el 12/10) con aire de entrada de 27 °C: el cuarto de servidores se calienta; revisar su ventilación.
* **Promociones:** 6 SKU con promoción **no están activos en Shopify** y no se les podrá aplicar: `1610207, 1850004, 1850005, 1850006, 1850014, 1850168` (el usuario debe publicarlos/activarlos antes del 19/10).
* **Mejora del monitor (12/10/2026 07:26): aviso de eventos del disco.** Cada ronda (5 min) revisa el registro del kernel y envía `/fail` con el detalle si hay paradas o errores del disco (`ata*`, `hard resetting link`, `SRST failed`, `I/O error`, `EXT4-fs error`...). Validado con datos reales: detecta los 10 mensajes del evento del 8/10 (11:01:21) y **no da falsos positivos** en todos los arranques desde el 23/09 (incluidos el pánico de prueba, los cortes de luz y los reinicios). Detalles en `monitor/README.md`.


---

# 🚨 Incidente #9: Web y SSH sin respuesta; hard reset sin comprobaciones previas (16 de Octubre de 2026)

## 1. Resumen
* **Qué se vio:** al llegar a la oficina (mañana del viernes 16/10) la web de sync_stock no funcionaba y el SSH no respondía. No habían llegado correos del monitor. El usuario dio un **hard reset**.
* **Qué muestran los registros:** el servidor **no estaba congelado**. El último registro es del **16/10 a las 07:02:27 CST** y corresponde a un **apagado ordenado** iniciado por una **pulsación corta del botón de encendido** a las 07:02:26 (`systemd-logind: Power key pressed short`). El kernel nuevo arrancó a las 07:04:29 tras el hard reset.
* **Causa: NO DETERMINADA.** Por qué la web y el SSH no respondían desde el equipo del usuario no se puede saber con los datos disponibles (ver sección 4).
* **Limitación de la investigación:** **antes del hard reset no se hicieron las comprobaciones que habrían permitido distinguir el origen** (ping desde otro equipo, luces del puerto de red, consola con monitor y teclado). Esa evidencia ya no se puede recuperar. Se escribió la guía `guia_incidentes_proliant.md` para la próxima vez.

## 2. Evidencia (el servidor funcionaba por dentro hasta las 07:02)
| Dato | Observación |
| :--- | :--- |
| Arranque anterior | Del 6/10 14:47 al 16/10 07:02 (**9 días 16 h** sin reiniciar). |
| Latidos del monitor | `aviso OK enviado` cada 5 min **hasta las 07:01:23**, para los dos checks. Por eso **no hubo correo**: Healthchecks veía al servidor sano. |
| Worker de sync_stock | Ciclos cada 30 min **hasta las 06:35** (consulta a SAP de 7337 productos, Shopify y BigCommerce, sin errores). El siguiente era a las 07:05. |
| Red (`sar`, enp7s0) | Entrada estable de ~16–20 paquetes/s toda la noche y la mañana, **sin errores ni descartes**. Sin eventos de enlace (`Lost carrier`) en el sistema. |
| Disco (`sar`) | Espera de ~2 ms, utilización ~0,1 %, **0 procesos bloqueados**. Sin mensajes `ata`, E/S, EXT4, memoria agotada ni cuelgues del kernel en todo el arranque (el evento ATA del 8/10 **no se repitió**). |
| Carga | ~0,00 todo el tiempo. |
| `sshd` | **Ningún intento de conexión registrado esa mañana.** Último acceso: 15/10 15:30, desde la laptop por Tailscale (cerró 18:14). |
| Actualizaciones | El 15/10 06:29–06:31 el sistema actualizó automáticamente `openssh-server`, `systemd`, `udev` y el kernel `6.8.0-147` (instalado, sin arrancar) y retiró el `-146`. El 16/10 06:43 actualizó `curl`. SSH funcionó después de esas actualizaciones (acceso del 15/10 15:30). |
| Arranque de hoy | Kernel `6.8.0-147` en uso: el **reinicio pendiente por kernel quedó hecho**. 5 contenedores arriba, `ssh`, `docker`, `tailscaled` y el monitor activos. El monitor clasificó el arranque como `unclean` y envió el aviso de fallo (07:05:07) y luego el de recuperación (07:10:09). |

## 3. Descartado
* **Congelamiento del servidor** (como #1–#7): el sistema atendió el botón de encendido y ejecutó el apagado ordenado, y el disco, el worker y los latidos funcionaron hasta ese momento.
* **Disco colgado:** la prueba de escritura+`fsync` del monitor pasó a las 07:01 y las métricas de disco eran normales.
* **Corte de luz:** no hay reinicio ni brecha de registros antes de la pulsación del botón.
* **Falta de aviso por un fallo del monitor:** funcionó como está diseñado (ver sección 4).

## 4. Qué no se sabe y por qué no llegaron correos
* **Por qué fallaron la web y el SSH:** los registros del servidor solo cuentan lo que le llegó. Un fallo en el camino hasta él (cable, puerto del switch, Tailscale en el equipo del usuario) no deja rastro, y la aplicación web (gunicorn) **no guarda registro de peticiones**, así que no se puede saber si respondía. Es una hipótesis sin confirmar que el origen estuviera en la red entre el equipo del usuario y el servidor.
* **Limitación del monitor:** vigila la **salud de la máquina** (disco, contenedores, watchdog), **no** si se puede entrar por la web o el SSH. Un fallo de acceso con el servidor sano no genera alerta.

## 5. Pendiente / acciones
1. **Seguir la guía `guia_incidentes_proliant.md`** la próxima vez, antes de reiniciar: ping desde un segundo equipo, luces del puerto, consola VGA, y guardar `journalctl -b -1` después.
2. **Mejoras al monitor (no aplicadas):**
   * que pruebe también la web (`localhost:5000`), no solo los contenedores;
   * un chequeo desde **otra máquina** hacia el servidor (puertos 22 y 5000), para detectar fallos de acceso;
   * activar el registro de peticiones de gunicorn.
3. **Cuenta para el Incidente #7:** este evento **no cuenta como congelamiento**, así que **no se activa** el segundo nivel de watchdog con prueba de escritura en disco. Se mantiene la observación.
4. **Fechas próximas:** CyberDays 19–23/10; AIDE sigue pausado hasta después del 23/10; auditoría pendiente la semana del 26/10.

---

# 🚨 Incidente #10: Bloqueo de `sync_stock_worker` por petición HTTPS sin timeout a Shopify (27 de Octubre de 2026)

## 1. Resumen
* **Qué ocurrió:** Healthchecks.io disparó alerta de correo `DOWN | Proliant - sync_stock` a las 06:51 CST. Al revisar por SSH, el servidor físico estaba completamente operativo (6 días y 19 h de uptime), pero el check `sync_stock` reportaba falla.
* **Causa Raíz:** En `shopify_api.py`, la función `get_all_active_shopify_products()` utilizaba `requests.post()` para la consulta GraphQL sin parámetro `timeout`. A las 06:33 CST se produjo una desconexión silenciosa o retención de socket por parte de la API de Shopify, dejando al proceso de Python en estado `wait_woken` esperando indefinidamente respuesta sobre el socket TCP (`23.227.38.74:443`). El contenedor `sync_stock_worker` quedó congelado durante más de 7 horas sin avanzar de ciclo.
* **Impacto:** Ningún reinicio ni afectación al servidor físico. Se acumuló desfase de stock durante la mañana (5 artículos desfasados con SAP).

## 2. Acciones Correctivas Aplicadas (27 de Octubre de 2026 - 13:54 CST)
1. **Reinicio inmediato del contenedor:** Se ejecutó `docker restart sync_stock_worker`. Al reiniciar procesó SAP y Shopify, corrigió de inmediato las 5 desviaciones de stock y completó el ciclo con éxito. Healthchecks.io envió de inmediato la notificación de recuperación (`UP`).
2. **Corrección de Timeout en llamadas de API:**
   * En `/opt/lapalma/sync_stock/shopify_api.py`: Se añadió `timeout=REQUEST_TIMEOUT` (30 s) a `get_all_active_shopify_products()` y a `get_shopify_location_id()`.
   * En `/opt/lapalma/sync_stock/bigcommerce_api.py`: Se añadió `timeout=REQUEST_TIMEOUT` a `_get_variants_chunk()`.
3. **Persistencia en `docker-compose.yml`:**
   * Se agregaron los montajes directos de volumen `- ./shopify_api.py:/app/shopify_api.py` y `- ./bigcommerce_api.py:/app/bigcommerce_api.py` tanto en `auto-sync-worker` como en `sync-stock` para que los contenedores ejecuten siempre el código actualizado del servidor.
   * Se recrearon los contenedores con `docker compose up -d` y se verificó que el parámetro `timeout=REQUEST_TIMEOUT` esté activo dentro del contenedor.

---

# 🚨 Incidente #11: Reinicio por corte eléctrico en fin de semana (8 de Noviembre de 2026)

## 1. Resumen
* **Momento del corte:** **Domingo 8 de Noviembre de 2026 a las ~17:17 - 17:18 CST** (último registro en syslog a las 17:17:01 CST: sesión de cron root cerrada).
* **Cómo se supo:** Healthchecks.io emitió alerta por correo `DOWN | Proliant - servidor` a las **17:20:15 CST** («REINICIO INESPERADO») y recuperación `UP` a las **17:25:17 CST** (downtime total registrado: **5 minutos y 2 segundos**).
* **Uptime previo:** El servidor acumulaba **18 días, 23 horas y 5 minutos continuos** de funcionamiento impecable (encendido desde el 20 de Octubre a las 18:11 CST).
* **Estado tras el reinicio:** La totalidad de los 6 contenedores (`postgres_maestro`, `sync_stock_app`, `sync_stock_worker`, `lapalma_app`, `lapalma-tv`, `lapalma_registro_backend`) levantaron automáticamente en `Up` sin corrupción de bases de datos. Watchdog de hardware en estado `active`, SMART PASSED, sensores térmicos en rangos óptimos (CPU 27–29 °C).

## 2. Evidencia Técnica Recolectada por SSH

| Indicador | Valor Observado | Diagnóstico / Interpretación |
| :--- | :--- | :--- |
| **Recursos previos al corte** | CPU 99.82 % Idle, Carga 0.00, RAM 6.03 % usada (~14.8 GB libres) | Se descarta saturación, bucles de software o falta de memoria. |
| **Brecha temporal de reinicio** | **118 s** entre el último log y el kernel nuevo | Brecha corta coincidente con tiempo de POST (~113–120 s). Un bloqueo por watchdog habría tardado > 155 s (40 s adicionales de timeout). |
| **Contadores SMART del SSD** | `Power_Cycle_Count`: subió a **1280 (+1)**.<br>`Unsafe_Shutdown_Count`: subió a **92 (+1)** | **Prueba reina de corte eléctrico.** El hardware perdió la alimentación física en las líneas de voltaje. Si fuera un cuelgue de kernel o reset por watchdog, el bus SATA no pierde energía y el contador no incrementa. |
| **Registro BMC (IPMI SEL)** | Cero eventos de pulsación del botón frontal el 08/11/2026 | No hubo intervención humana física sobre el botón de encendido. |
| **Política de chasis** | `Power Restore Policy: previous` | Al volver el suministro eléctrico, la placa base encendió automáticamente el equipo. |
| **Registro de errores de disco** | Cero errores ATA, cero sectores reasignados, SMART PASSED | El apagón no dañó la integridad física del SSD ni provocó errores de journaling ext4. |

## 3. Conclusión y Causa Raíz
El servidor experimentó un **corte o microinterrupción de energía eléctrica externa** en el cuarto de servidores durante la tarde del domingo. El UPS pequeño no logró retener la carga del servidor (posible batería agotada o corte superior al tiempo de autonomía), provocando la pérdida instantánea de corriente en el SSD y la fuente. 

El sistema de monitorización local (`proliant-monitor`) funcionó con total precisión:
1. Detectó la falta de apagado ordenado.
2. Cruzó los ciclos de energía del SSD y la brecha temporal para emitir el veredicto orientativo exacto (*PROBABLE CORTE DE ENERGÍA*).
3. Notificó a Healthchecks.io y confirmó la recuperación a los 5 minutos cuando los servicios volvieron a estar saludables.

## 4. Acciones Pendientes
1. **Revisión del UPS físico:** Comprobar estado de batería y capacidad de respaldo ante cortes en el cuarto de servidores.
2. **Conexión de datos USB/NUT:** Gestionar un UPS con conexión USB para permitir el apagado ordenado automático ante fallas eléctricas.

---

# ⚠️ Evento ATA #2: Timeout `READ DMA` en SSD `ata4` sin caída de servicios (3 de Diciembre de 2026)

## 1. Resumen
* **Qué se observó:** Healthchecks.io envió correo `DOWN | Proliant - servidor` el **jueves 3 de Diciembre de 2026 a las 17:54:30 CST** (`received a failure signal`) y recuperación `UP` a las **17:59:32 CST** (ventana de alerta: **5 minutos y 1 segundo**). Durante ese lapso, el acceso a `sync_stock` desde el móvil vía Tailscale siguió funcionando con normalidad.
* **Por qué saltó la alerta sin caída real:** El servidor **no se reinició ni se congeló** (acumulaba `2 días, 7 h 43 min` encendido continuo desde el mantenimiento del 1 de Diciembre, con kernel `6.8.0-151-generic`). La alerta fue disparada intencionalmente por la regla de detección temprana de eventos de disco del monitor (`proliant-monitor.service`), que envía `/fail` cuando el kernel registra errores `ata*` o `hard resetting link`. En la ronda siguiente (5 min después), al no haber nuevos eventos, envió `OK`.
* **Antecedente:** Es el **segundo evento ATA aislado** en casi 2 meses sobre el mismo SSD principal `sda` (`KINGSTON SA400S37240G`, firmware `SBFKB1H5`, puerto `ata4` / ICH9 `ata_piix`). El primero fue el **8 de Octubre de 2026 a las 11:01:21** (`WRITE DMA`).

## 2. Evidencia del Kernel y Servicios
* **Registros del kernel (`journalctl -k`):**
  ```text
  Dec 03 17:52:22 proliant-server kernel: ata4.00: exception Emask 0x0 SAct 0x0 SErr 0x0 action 0x6 frozen
  Dec 03 17:52:22 proliant-server kernel: ata4.00: failed command: READ DMA
  Dec 03 17:52:22 proliant-server kernel: ata4.00: cmd c8/00:08:d8:c1:78/00:00:00:00:00/e3 tag 0 dma 4096 in
                                                   res 40/00:00:00:4f:c2/00:00:00:00:00/00 Emask 0x4 (timeout)
  Dec 03 17:52:22 proliant-server kernel: ata4.00: status: { DRDY }
  Dec 03 17:52:22 proliant-server kernel: ata4: hard resetting link
  Dec 03 17:52:27 proliant-server kernel: ata4: SATA link up 3.0 Gbps (SStatus 123 SControl 300)
  Dec 03 17:52:27 proliant-server kernel: ata4.00: configured for UDMA/133
  Dec 03 17:52:27 proliant-server kernel: ata4: EH complete
  ```
* **Duración e impacto:** Microparada de **5 segundos** (`17:52:22` → `17:52:27`). El kernel reinició el enlace SATA y completó la operación sin `I/O error` ni errores en EXT4. No hubo eventos posteriores hasta la revisión del 4 de Diciembre (07:25 CST).
* **UPS y energía:** `/var/log/ups-events.log` sin eventos el 3 de Diciembre; UPS `members-ups` estable en `OL`, batería `100%`, carga `14%`, red `118.2–121.3 V`.
* **Servicios (verificados el 4 de Diciembre, 07:25 CST):** Uptime `2 days, 21:14`, `0` unidades systemd fallidas, Docker Sistema (5/5 arriba), `azulinc`, `lpso` y `cloudflared` operando con normalidad.

## 3. Verificación SMART del SSD (`/dev/sda`, 4 de Diciembre de 2026 - 07:28 CST)

| Atributo SMART | Valor | Interpretación |
| :--- | :--- | :--- |
| **Salud general / Error Log** | `PASSED` / `No Errors Logged` | Sin fallos registrados en el disco |
| `231 SSD_Life_Left` | **96%** (`2965 GiB` escritos, `4971 GiB` flash, promedio 39 borrados) | Desgaste mínimo |
| `194 Temperature_Celsius` | **31 °C** (Min/Max: 21 / 50 °C) | Temperatura óptima |
| `1 Raw_Read_Error_Rate` / `187 Reported_Uncorrect` | **0** / **0** | Sin errores de lectura ni sectores incorregibles |
| `172/182 Erase_Fail` / `181 Program_Fail` | **0** / **0** | Sin fallos de borrado ni escritura NAND |
| `170 Bad_Blk_Ct_Lat/Erl` | **0 / 18** | `0` bloques malos nuevos (`18` de fábrica) |
| `196 Reallocated_Event_Count` | **0** | Sin reasignaciones de sectores |
| `168 SATA_Phy_Error_Count` | **0** | Sin errores PHY de enlace |
| `199 SATA_CRC_Error_Count` / `218 CRC_Error_Count` | **0** / **0** | Descarta cable SATA flojo o con ruido eléctrico |
| `9 Power_On_Hours` | **10065 h** | — |
| `12 Power_Cycle_Count` / `192 Unsafe_Shutdown_Count` | **1283** / **94** | Sin incremento atribuible al evento del 3/12 |

## 4. Conclusión y Criterio de Vigilancia
* **Diagnóstico:** Tanto el SSD como el enlace/cable SATA se encuentran sanos. El timeout aislado de `READ DMA` es consistente con una **microparada interna momentánea del Kingston A400 (`SBFKB1H5`, sin DRAM)** operando bajo el modo IDE heredado (`ata_piix`) de la placa ICH9.
* **Acción:** No se requiere intervención inmediata (2 eventos aislados en casi 2 meses, ambos recuperados automáticamente en segundos y sin pérdida de datos).
* **Cuándo actuar:** Si el evento comenzara a repetirse con frecuencia (p. ej., varias veces por semana) o incrementaran los atributos SMART `187 Reported_Uncorrect`, `196 Reallocated_Event_Count` o `199 SATA_CRC_Error_Count`, planear el reemplazo por un SSD con caché DRAM / grado empresarial o evaluar cambio de BIOS a modo AHCI.


