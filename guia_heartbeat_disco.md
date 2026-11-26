# 💓 Guía de Mantenimiento: Heartbeat Anti-Freeze de Disco (ProLiant)

Esta guía explica el funcionamiento, la verificación y la administración del mecanismo **Heartbeat de Disco**, implementado para prevenir los congelamientos en reposo (*Idle Lockups*) en el servidor HP ProLiant ML150 G5.

---

## 1. ¿Por qué es necesario este Heartbeat?

El hardware del servidor (procesadores Xeon LGA771 de 2008, chipset Intel 5100 y controlador SAS LSI `mptsas`) sufre inestabilidad cuando el sistema operativo moderno entra en periodos de inactividad prolongada (fines de semana y madrugadas).

Al no haber actividad de disco durante horas:
- El bus PCI y el controlador SAS reducen su consumo eléctrico y pueden desincronizarse o "dormirse".
- Cuando un proceso (como SSH o Docker) intenta acceder al disco tras horas de reposo, se produce un bloqueo irreversible (*I/O Lockup / Estado D*).

### La Solución:
Un latido periódico (**Heartbeat**) cada 5 minutos que realiza una micro-escritura en disco y fuerza un vaciado de búfer físico (`sync`), manteniendo el bus de almacenamiento y el controlador SAS siempre activos y despiertos.

---

## 2. Configuración del Heartbeat

La tarea está definida en `/etc/cron.d/heartbeat-disk`:

```cron
2-59/5 * * * * root /usr/bin/touch /var/log/.heartbeat && /usr/bin/sync /var/log/.heartbeat
```

| Componente | Función |
| :--- | :--- |
| `2-59/5 * * * *` | Se ejecuta cada 5 minutos desplazado +2 min (`:02, :07, :12...`) para no coincidir con `sysstat-collect` ni los cron de minuto `:00/:05`. |
| `root` | Ejecuta la tarea con privilegios suficientes para escribir en `/var/log`. |
| `/usr/bin/touch /var/log/.heartbeat` | Actualiza la marca de tiempo (*timestamp*) de un archivo oculto en el disco. |
| `/usr/bin/sync /var/log/.heartbeat` | Sincroniza físicamente **solo** ese archivo en el SSD sin forzar un vaciado global de búferes de PostgreSQL/Docker. |

---

## 3. Comandos de Verificación Rápida

Para comprobar que el heartbeat está operando correctamente, ejecuta en el servidor:

### A. Verificar la fecha y hora del archivo Heartbeat
La hora mostrada debe coincidir con los últimos 5 minutos:
```bash
ls -l /var/log/.heartbeat
```
*(Ejemplo de salida: `-rw-r--r-- 1 root root 0 ago 24 07:45 /var/log/.heartbeat`)*

### B. Ver los registros de ejecución de Cron
Para ver el historial de disparos del cron:
```bash
sudo journalctl -u cron -n 20 --no-pager | grep heartbeat-disk
```

### C. Verificar el estado del servicio Cron
```bash
sudo systemctl status cron
```

---

## 4. Gestión y Mantenimiento

### Pausar o deshabilitar temporalmente
Si en algún momento necesitas desactivar el heartbeat:
```bash
sudo mv /etc/cron.d/heartbeat-disk /etc/cron.d/heartbeat-disk.bak
```

### Reactivar
```bash
sudo mv /etc/cron.d/heartbeat-disk.bak /etc/cron.d/heartbeat-disk
```
