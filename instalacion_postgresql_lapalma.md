# 🐘 Plan de Implementación: PostgreSQL Corporativo (Docker)

El objetivo de este plan es levantar un único contenedor maestro de **PostgreSQL Oficial** dentro del directorio `/opt/lapalma`. Este motor de base de datos servirá como la columna vertebral de almacenamiento para las aplicaciones internas de Ferretería La Palma (como `sync_stock` y proyectos futuros).

Este despliegue se realiza bajo el usuario `fr4nk` (ya autorizado en el grupo Docker) para garantizar el arranque automático con el sistema y alto rendimiento.

---

## 🏗️ Fase 1: Arquitectura de Archivos

Dentro de tu carpeta oficial, crearemos un espacio dedicado solo para la base de datos maestro. Esto mantiene el código de tus aplicaciones separado de la infraestructura.

Abre tu terminal del servidor (`fr4nk@proliant-server`) y ejecuta ordenadamente:

```bash
# 1. Movernos al directorio oficial
cd /opt/lapalma

# 2. Crear una carpeta dedicada para la infraestructura de datos
mkdir -p postgres_master
cd postgres_master
```

---

## 🔐 Fase 2: Configuración (Infrastructure as Code)

Utilizaremos **Docker Compose** para definir la infraestructura y asegurar que los discos duros persistentes se conecten correctamente, evitando la pérdida de información si el servidor se reinicia.

### 1. Variables de Entorno (Credenciales Secretas)

Debemos guardar las contraseñas fuera del código para mayor seguridad.
Ejecuta esto para crear un archivo oculto `.env` con las variables iniciales:

```bash
cat << 'EOF' > .env
POSTGRES_USER=admin_lapalma
POSTGRES_PASSWORD=lapalma_secure_db_2026
POSTGRES_DB=db_sync_stock
EOF
```

_(Nota: Cambia la contraseña por una que solo tú sepas utilizando un editor como `nano .env` si lo deseas)._

### 2. Archivo de Composición (El Plano del Edificio)

Este archivo le dice a Docker exactamente cómo armar el motor de base de datos.
Ejecuta esto para crear el archivo `docker-compose.yml`:

```bash
cat << 'EOF' > docker-compose.yml
version: '3.8'

services:
  db:
    image: postgres:16-alpine
    container_name: postgres_maestro
    restart: always # Auto-arranque si se va la luz
    env_file:
      - .env
    ports:
      - "5432:5432" # Puerto estándar expuesto al servidor
    volumes:
      - pgdata:/var/lib/postgresql/data # El Volumen Salvavidas
    networks:
      - lapalma_net

volumes:
  pgdata: # Definición del disco persistente

networks:
  lapalma_net:
    name: red_corporativa
    driver: bridge
EOF
```

---

## 🚀 Fase 3: Despliegue y Verificación

Con los planos listos, solo hace falta darle a Docker la orden de construcción.

Dado que en los pasos anteriores ya te agregaste al grupo de Docker (y tras haber salido y vuelto a entrar al SSH), **no necesitas usar `sudo` para el siguiente comando**:

```bash
# Estando dentro de /opt/lapalma/postgres_master, ejecuta:
docker compose up -d
```

Docker hará lo siguiente de forma automática:

1. Descargará la versión oficial de Postgres 16 (en su variante `alpine`, que es más ligera y segura).
2. Configurará la red interna (`red_corporativa`) para que tus futuras apps se puedan conectar fácilmente.
3. Creará el contenedor `postgres_maestro` dejándolo corriendo en segundo plano (`-d`).

### Verificación

Para confirmar que la base de datos está saludable y operando:

```bash
docker ps
```

Deberías ver a `postgres_maestro` en la lista con un estado _"Up X seconds"_.

También puedes ver los detalles de inicio en sus registros internos:

```bash
docker logs postgres_maestro
```

Si ves en el texto final una frase como `"database system is ready to accept connections"`, significa que ¡el corazón de producción de la Ferretería ya está latiendo fuertemente!

---

## 🔌 Anexo: Conexión Visual con DBeaver

Para administrar todas las bases de datos que alojes en este servidor maestro sin necesidad de tocar la terminal, te recomendamos usar un cliente SQL visual (como **DBeaver Community Edition** o **TablePlus**) instalado en tu máquina local.

Como este contenedor cuenta con la protección de la VPN de Tailscale, puedes conectarlo de forma directa, rápida y 100% segura usando IP privada.

### Pasos para Conectar DBeaver:

1. Abre DBeaver en tu máquina local.
2. Crea una **Nueva Conexión** (ícono de enchufe con un "+") y selecciona **PostgreSQL**.
3. En la pestaña principal (**General**), rellena exactamente los siguientes datos (asegúrate de que coincidan con los de tu `.env`):
   - **Host:** `172.16.11.202` _(La IP de Tailscale de tu ProLiant)_ 100.79.144.77
   - **Port:** `5432` _(Puerto oficial que expusimos en el docker-compose)_
   - **Database:** `db_sync_stock`
   - **Username:** `admin_lapalma`
   - **Password:** `lapalma_secure_db_2026`
4. _(Opcional)_: Activa la casilla **"Save password"** (Guardar contraseña).
5. Dale clic al botón **Test Connection** (Probar Conexión).

Si DBeaver te pide descargar "Drivers" (controladores) de PostgreSQL la primera vez, haz clic en **Download** (Descargar).

Una vez que te confirme que está "Conectado", dale a **Finalizar**. ¡Ahora podrás ver las tablas, crear esquemas, y gestionar la información de tu inventario como si fuera un panel de control Excel avanzado!

---

## 🛠️ Anexo: Creación de Nuevas Bases de Datos y Usuarios

Al montar PostgreSQL en un contenedor de Docker (`postgres_maestro`), construimos un "Servidor de Bases de Datos" completo. Esto significa que **NO necesitas crear un nuevo contenedor Docker por cada nuevo proyecto**. Puedes crear docenas de bases de datos distintas (ej. `app_ventas`, `app_rh`) dentro del mismo espacio.

Existen dos vías principales para gestionar las bases de datos y accesos:

### Método 1: La Vía Gráfica (DBeaver) - _Recomendado_

Al estar conectado con el usuario administrador (`admin_lapalma`), DBeaver te permite gestionar toda la infraestructura con clics.

**Para crear una Base de Datos:**

1. Despliega la conexión del servidor en el panel izquierdo de DBeaver.
2. Localiza la carpeta con un ícono amarillo llamada **"Databases"** (Bases de datos).
3. Haz clic derecho sobre la carpeta -> **"Create New Database"** (Crear nueva base de datos).
4. Asigna el nombre (ej. `nuevo_proyecto`) sin espacios ni caracteres especiales. Clic en "OK".

**Para crear un Usuario (Rol) Nuevo:**

1. En la misma conexión desplegada en DBeaver, busca la carpeta **"Roles"**.
2. Haz clic derecho sobre la carpeta -> **"Create New Role"**.
3. Asigna el "Role Name" (nombre de usuario) y una "Password" (contraseña).
4. Dale clic al botón "Save" de abajo, o pulsa `Ctrl + S` para ejecutar la creación.

_Tip de Seguridad:_ Puedes asignar a este nuevo usuario para que solo tenga permisos sobre la base de datos de su proyecto específico editando sus "Permisos" dentro del panel de DBeaver.

### Método 2: La Vía Terminal (Hacker Mode)

Si necesitas desplegar una base de datos rápidamente sin abrir DBeaver, puedes inyectar un comando SQL de creación a través de tu túnel SSH directamente hacia el contenedor en ejecución de Docker.

**Creación de Base de Datos Vía Terminal:**
Desde la sesión de usuario de `fr4nk` en la terminal, ejecuta este comando y cambia `nuevo_proyecto` por el nombre que desees:

```bash
docker exec -it postgres_maestro createdb -U admin_lapalma nuevo_proyecto
```

_(Se te solicitará la contraseña del administrador: `lapalma_secure_db_2026`)._

Una vez creada, actualizarás la `DATABASE_URL` (en tu `.env` o código Node.js/Python) reemplazando `db_sync_stock` con el nombre de tu `nuevo_proyecto`:

```text
DATABASE_URL=postgresql://admin_lapalma:lapalma_secure_db_2026@172.16.11.202:5432/nuevo_proyecto
```

---

## 🔑 Anexo: Cambio de Contraseña de Administrador

Es muy importante entender que el archivo `.env` que creamos en la instalación inicial **solo es leído por Docker la primera vez que se crea la base de datos**. Si simplemente modificas el texto del archivo `.env` hoy para cambiar tu contraseña, la contraseña real _no cambiará_ en el servidor porque la bóveda interna ya fue inicializada.

Para cambiar la contraseña real de `admin_lapalma` en un contenedor que ya está vivo, tienes dos métodos:

### Opción 1: Desde DBeaver (La más rápida)

Si lograste conectar tu cliente visual, puedes cambiar la clave en 30 segundos:

1.Abre DBeaver y conéctate al servidor.
2.Abre una ventana de **"SQL Editor"** (Editor SQL) usando el ícono del menú superior.
3.Pega este comando cambiando `NUEVA_CONTRASENA_AQUI` por tu nueva clave:

```sql
ALTER USER admin_lapalma WITH PASSWORD 'NUEVA_CONTRASENA_AQUI';
```

4.Presiona el botón de ejecutar (Play) o las teclas `Ctrl + Enter`.

### Opción 2: Desde la Terminal (Hacker Mode)

Si estás conectado por SSH `fr4nk@proliant-server` y quieres inyectarle el comando maestro directamente al motor:

```bash
docker exec -it postgres_maestro psql -U admin_lapalma -d db_sync_stock -c "ALTER USER admin_lapalma WITH PASSWORD 'NUEVA_CONTRASENA_AQUI';"
```

### Paso Final e Indispensable (Mantener los registros)

Ese cambio arregló la base de datos viva, pero dejó los registros (el plano del edificio) desactualizados. Para mantener tu servidor inmaculado, edita tu archivo original para que coincida con tu nuevo cambio de contraseña:

```bash
# Entra al servidor y edita el archivo
nano /opt/lapalma/postgres_master/.env

# Cambia el valor de POSTGRES_PASSWORD para que empate con la real, guarda y sal
```

_(Recuerda también actualizar las propiedades de tu conexión dentro de DBeaver o TablePlus, o perderán el acceso la próxima vez)._
