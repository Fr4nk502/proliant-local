# Guía y Operación del UPS (Member's Selection ST-1500MS) con NUT

Esta guía documenta la integración, configuración y comandos operativos del sistema de alimentación ininterrumpida (**UPS**) conectado al servidor **HP ProLiant ML150 G5**.

---

## 1. Ficha Técnica del Hardware

| Componente | Especificación / Valor |
| :--- | :--- |
| **Equipo UPS** | Member's Selection ST-1500MS (Fabricado por *Forza Power Technologies*) |
| **Capacidad** | 1500 VA / 900 Watts |
| **Topología** | Línea Interactiva con AVR (Regulación Automática de Tensión) |
| **Baterías Internas** | 24V nominal (2x 12V 9Ah en serie), float charge ~27.5V |
| **Carga Típica del ProLiant** | ~14% de la capacidad total del UPS (~120W) |
| **Autonomía Estimada** | 45 a 65 minutos de respaldo en reposo/carga normal |
| **Identificador USB** | `Bus 002 Device 003: ID 0665:5161 Cypress Semiconductor USB to Serial` |
| **Nombre del UPS en NUT** | `members-ups` |

---

## 2. Comandos Útiles para la Terminal

Todos estos comandos se ejecutan directamente en tu sesión SSH en el ProLiant:

### A. Consultas Rápidas de Estado y Batería

* **Ver el historial de cortes de luz y eventos registrados:**
  ```bash
  cat /var/log/ups-events.log
  ```
  *(Muestra fecha, hora exacta, evento de corte o restablecimiento, % de batería y voltaje).*

* **Ver resumen clave en vivo (Estado, Batería, Carga y Voltaje de entrada):**
  ```bash
  upsc members-ups@localhost | grep -E 'battery\.(charge|voltage)|ups\.(status|load)|input\.voltage'
  ```

* **Ver el porcentaje de batería actual:**
  ```bash
  upsc members-ups@localhost battery.charge
  ```

* **Ver la carga que el ProLiant le exige al UPS (%):**
  ```bash
  upsc members-ups@localhost ups.load
  ```

* **Ver el voltaje que viene del tomacorriente de la pared:**
  ```bash
  upsc members-ups@localhost input.voltage
  ```

* **Ver TODOS los datos, sensores y variables del UPS:**
  ```bash
  upsc members-ups@localhost
  ```

---

### B. Gestión y Estado de los Servicios

* **Verificar que los servicios de monitoreo estén activos:**
  ```bash
  systemctl status nut-server nut-monitor nut-driver@members-ups --no-pager
  ```

* **Reiniciar los servicios de NUT (si cambiaste alguna configuración):**
  ```bash
  sudo systemctl restart nut-driver@members-ups nut-server nut-monitor
  ```

* **Ver los registros en tiempo real (logs) del monitor:**
  ```bash
  sudo journalctl -u nut-monitor -u nut-server -f
  ```

---

### C. Estado del Encendido Automático (IPMI / BIOS)

* **Ver la política actual de encendido del servidor:**
  ```bash
  sudo ipmitool chassis status | grep -i "Power Restore Policy"
  ```
  *(Debe mostrar siempre: `Power Restore Policy : always-on`)*.

* **Reestablecer la política a encendido obligatorio (si se reseteara la BIOS):**
  ```bash
  sudo ipmitool chassis policy always-on
  ```

---

## 3. ¿Cómo funciona la Automatización?

### A. Apagado Automático Ordenado (Corte de Luz Prolongado)

1. **Estado Normal:** El UPS reporta `ups.status: OL` (*Online* / Conectado a la red eléctrica).
2. **Corte de Energía:** El UPS cambia automáticamente a modo batería (`OB` / *On Battery*). El servidor sigue funcionando sin interrupción.
3. **Batería Baja Crítica:** Si el corte dura tanto que la batería alcanza el umbral de advertencia (`LB` / *Low Battery*), el demonio **`upsmon`** toma el control:
   * Envía un mensaje de alerta a todas las terminales activas (`wall`).
   * Ejecuta la orden de apagado limpio del sistema: `/sbin/shutdown -h +0`.
   * El sistema operativo detiene los contenedores Docker (`sync_stock`, `postgres_maestro`, etc.), vacía los búferes a disco (`sync`) y desmonta el SSD de forma segura.
   * Crea la bandera de apagado de energía `/etc/killpower` para notificar al UPS que corte las tomas (`ups.delay.shutdown: 30 segundos`).

### B. Encendido Automático (Retorno de la Luz)

1. La red eléctrica se restablece.
2. El UPS espera el tiempo de estabilización (`ups.delay.start: 180 segundos` / 3 minutos) para proteger el servidor de sobretensiones o "rebotes" de luz.
3. El UPS vuelve a energizar los tomacorrientes de respaldo.
4. Como el hardware del ProLiant tiene la política de chasis configurada en **`always-on`**, la fuente de poder detecta el paso de corriente y **arranca el servidor automáticamente**.
5. Linux levanta todos los contenedores y los servicios de producción sin requerir intervención presencial.

---

## 4. Archivos de Configuración en el Servidor

Todos los archivos se ubican en `/etc/nut/` (modo de permisos `640`, propietario `root:nut`):

* **`/etc/nut/nut.conf`**: Configurado en `MODE=standalone`.
* **`/etc/nut/ups.conf`**:
  ```ini
  pollinterval = 10
  maxretry = 5

  [members-ups]
      driver = nutdrv_qx
      port = auto
      vendorid = "0665"
      productid = "5161"
      desc = "Members Selection ST-1500MS"
  ```
* **`/etc/nut/upsd.conf`**: Escucha local segura en `LISTEN 127.0.0.1 3493` con `MAXAGE 30`.
* **`/etc/udev/rules.d/99-nut-cypress-no-autosuspend.rules`**: Desactiva el *autosuspend* USB del chip Cypress `0665:5161` (`ATTR{power/control}="on"`).
* **Auto-recuperación USB (`ups-watchdog.timer` + `/usr/local/bin/ups-recover.sh`):** Cada 2 minutos valida `upsc`; si el chip Cypress `0665:5161` traba su búfer (`Error: Data stale`, bug conocido en NUT 2.8.1), detiene el driver, aplica `/usr/bin/usbreset 0665:5161`, reinicia `nut-driver@members-ups` y registra `[AUTO-RECOVER]` en `/var/log/ups-events.log` (con enfriamiento de 10 minutos para no ocultar fallas reales).
* **Vigilancia integrada en Healthchecks.io (`proliant-monitor`):** Cada 5 minutos el monitor consulta `upsc members-ups@localhost`, adjunta la telemetría en los latidos OK (`OL 100%, carga 14%, red 120.3V`) y dispara alerta inmediata si el UPS entra en batería (`OB`) o pierde comunicación (`Data stale`).
* **`/etc/nut/upsd.users`**: Credenciales internas para el demonio monitor local (`monuser`).
* **`/etc/nut/upsmon.conf`**:
  ```ini
  MONITOR members-ups@localhost 1 monuser [password] primary
  MINSUPPLIES 1
  SHUTDOWNCMD "/sbin/shutdown -h +0"
  POLLFREQ 5
  POLLFREQALERT 2
  HOSTSYNC 15
  DEADTIME 15
  POWERDOWNFLAG /etc/killpower
  ```

---

## 5. Glosario de Estados Comunes (`ups.status`)

| Código | Significado | Comportamiento |
| :---: | :--- | :--- |
| **`OL`** | **Online** | Operando normal con corriente de la pared. Baterías en flotación/recarga. |
| **`OB`** | **On Battery** | Se fue la luz. El servidor está consumiendo de las baterías del UPS. |
| **`LB`** | **Low Battery** | Batería en nivel crítico. Se dispara el apagado de emergencia inmediato. |
| **`CHRG`** | **Charging** | Las baterías se están recargando activamente. |
