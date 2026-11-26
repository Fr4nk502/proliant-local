# Guía Paso a Paso para Restaurar Claude en Aorus

Esta guía detalla el proceso exacto para transferir tu configuración, sesiones e historial de Claude desde la memoria USB al WSL Ubuntu de tu nueva computadora **Aorus**.

---

### Paso 1: Conectar la Memoria USB
Conecta la memoria USB física a tu computadora **Aorus**.
* Windows la reconocerá y le asignará una letra de unidad (por ejemplo: `D:`, `E:`, `F:`, `U:`, etc.).
* **Anota la letra asignada** en Windows (usaremos `U:` como ejemplo en esta guía; si en tu Aorus se asigna otra letra, simplemente cámbiala en los comandos de abajo).

---

### Paso 2: Abrir la Terminal de WSL Ubuntu
Abre la aplicación de **Ubuntu** (WSL) en tu computadora Aorus.

---

### Paso 3: Crear el Punto de Montaje y Montar la Memoria USB
En tu terminal de Ubuntu de la Aorus, ejecuta los siguientes comandos:

1. **Crear la carpeta donde se montará la USB:**
   ```bash
   sudo mkdir -p /mnt/u
   ```
   *(Te pedirá tu contraseña de `sudo`, la cual es `0421`)*.

2. **Montar la memoria USB en esa carpeta:**
   ```bash
   sudo mount -t drvfs U: /mnt/u
   ```
   *(Si la unidad en Windows se asignó a otra letra que no sea la U, por ejemplo la E:, cambia `U:` por `E:` en este comando)*.

---

### Paso 4: Copiar los Archivos a `/home/fr4nk/`
Ahora copiaremos la carpeta `.claude` y los archivos de configuración `.claude.json` a tu directorio personal en la Aorus:

1. **Copiar la carpeta completa de datos (`.claude`):**
   ```bash
   cp -r /mnt/u/claude_backup/.claude /home/fr4nk/
   ```

2. **Copiar los archivos de configuración (`.claude.json` y su copia de seguridad):**
   ```bash
   cp /mnt/u/claude_backup/.claude.json* /home/fr4nk/
   ```

---

### Paso 5: Verificar que la Copia fue Exitosa
Para asegurarte de que todo se copió en la ubicación correcta, ejecuta este comando:

```bash
ls -la /home/fr4nk/ | grep .claude
```

Deberías ver una salida parecida a esta en pantalla:
```text
drwxr-xr-x  18 fr4nk fr4nk   4096 May 23 20:40 .claude
-rw-r--r--   1 fr4nk fr4nk  24895 May 23 20:40 .claude.json
-rw-r--r--   1 fr4nk fr4nk 189902 May 23 20:40 .claude.json.backup
```

---

### Paso 6: Desmontar y Expulsar la Memoria USB de forma Segura
Una vez terminada la copia, libera el dispositivo de la terminal para que Windows te permita expulsarlo físicamente:

1. **Desmontar en WSL Ubuntu:**
   ```bash
   sudo umount /mnt/u
   ```

2. **Expulsar en Windows:**
   Ya puedes ir a la barra de tareas de Windows, dar clic derecho al icono de la USB y seleccionar **"Expulsar de forma segura"**.

¡Listo! A partir de este momento, cuando inicies Claude Code en tu nueva Aorus, tendrás todas tus credenciales, configuraciones y el historial de tus proyectos intactos.
