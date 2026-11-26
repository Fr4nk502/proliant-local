# 🛡️ Guía de Detección de Intrusos con `AIDE`

AIDE (Advanced Intrusion Detection Environment) es como una "alarma de seguridad" que toma una foto de todos los archivos importantes del servidor y te avisa si algo cambia.

## 1. Funcionamiento Básico

AIDE funciona en dos pasos:

1.  **Base de Datos (La Foto):** Guarda el estado actual de los archivos (tamaño, fecha, dueño, contenido).
2.  **Chequeo (La Comparación):** Compara los archivos reales contra esa foto.

## 2. Comandos Esenciales

| Acción                       | Comando                                           |
| :--------------------------- | :------------------------------------------------ |
| **Chequeo de Integridad**    | `sudo aide --check --config /etc/aide/aide.conf`  |
| **Inicializar/Recrear Foto** | `sudo aideinit`                                   |
| **Actualizar Foto**          | `sudo aide --update --config /etc/aide/aide.conf` |

> [!IMPORTANT]
> **El Error de Configuración:** En Ubuntu, siempre debes usar la bandera `--config /etc/aide/aide.conf` para que el programa sepa qué reglas seguir.

## 3. Cómo Leer el Reporte

Cuando el comando termina, verás un resumen como este:

```text
AIDE found differences between database and filesystem!!

Summary:
  Total number of files:        125430
  Added files:                  15
  Removed files:                2
  Changed files:                5
```

### ¿Qué hacer si hay cambios?

1.  **Si los cambios los hiciste TÚ:** (Por ejemplo, instalaste un programa o cambiaste un alias). Debes "aceptar" los cambios actualizando la base de datos para que AIDE no siga avisando:

    ```bash
    sudo aide --update --config /etc/aide/aide.conf
    sudo mv /var/lib/aide/aide.db.new /var/lib/aide/aide.db
    ```

2.  **Si NO hiciste cambios:** ¡Alerta! Alguien o algo ha modificado el servidor sin tu permiso. Debes revisar la lista detallada que imprime AIDE debajo del resumen para ver qué archivos fueron alterados.

---

> [!TIP]
> AIDE es ideal para detectar cambios "silenciosos" que podrían pasar desapercibidos en el uso diario.
