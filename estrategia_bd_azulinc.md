# 🥷 Estrategia de Base de Datos: Proyectos Personales (`azulinc`)

Este documento define la arquitectura de bases de datos recomendada para los proyectos alojados bajo el usuario aislado `azulinc` en el servidor ProLiant.

Dado que el entorno de `azulinc` opera "en las sombras" utilizando **Docker Rootless**, la prioridad es mantener los proyectos ligeros, portátiles y completamente separados de los recursos corporativos (`/opt/lapalma`).

---

## 🌱 Fase 1: Prototipado y Desarrollo Ágil (La Bala de Plata)

**Tecnología:** `SQLite`
**Cuándo usar:** Al iniciar cualquier idea nueva, bot, MVP (Producto Mínimo Viable) o proyecto de prueba (Side Project).

### ¿Por qué SQLite?

1. **Cero Infraestructura:** No requiere levantar ni configurar ningún contenedor de Docker. No consume puertos de red ni memoria RAM estática del servidor.
2. **Todo en un Archivo:** La base de datos entera vive en un archivo local (ej. `dev.db`) dentro de la carpeta de tu proyecto.
3. **Invisibilidad Máxima:** Al no haber un motor de base de datos corriendo, el servidor no tiene procesos extraños en segundo plano que delaten la existencia del proyecto.
4. **Respaldo Inmediato:** Transfiere la carpeta a tu laptop y te llevas el código y la base de datos completa.

### Ficha Técnica (Node.js / Prisma)

Si usas un ORM como Prisma en Node.js, tu configuración inicial en `schema.prisma` luciría así:

```prisma
datasource db {
  provider = "sqlite"
  url      = "file:./dev.db"
}
```

---

## 🚀 Fase 2: Crecimiento a "Producción Personal"

**Tecnología:** `PostgreSQL` (Dentro de Docker Rootless)
**Cuándo usar:** Cuando un proyecto de `azulinc` atrae tráfico real, requiere alta concurrencia de lectura/escritura, o las transacciones complejas superan la capacidad de un archivo estático.

### El Salto Arquitectónico

No debes usar la base de datos corporativa de la empresa. En su lugar, levantarás un contenedor de **PostgreSQL aislado y exclusivo para azulinc**, inyectado dentro del demonio de Docker Rootless de ese usuario.

### Beneficios del Modelo Rootless Postgres:

1. **Aislamiento Total:** Este motor de Postgres correrá como un proceso sin privilegios (hijo del usuario `azulinc`). El Docker oficial del sistema y sus administradores no pueden ver sus tablas.
2. **Red Aislada:** El proyecto web (Node/Express/Vite) hablará con este Postgres interno a través de una red "bridge" privada que solo existe dentro de la sesión de `azulinc`.
3. **Seguridad contra Breakouts:** Si un atacante descubre una vulnerabilidad de Día Cero en PostgreSQL e infecta el contenedor, al intentar escapar al servidor ProLiant solo obtendrá los permisos limitados de `azulinc`, protegiendo los datos corporativos de la Ferretería.

### El Traspaso (De Fase 1 a Fase 2)

Casi todos los ORMs modernos (Prisma, Drizzle, TypeORM) hacen que migrar de SQLite a Postgres implique cambiar solo una línea de código y el archivo `.env`.

```prisma
datasource db {
  provider = "postgresql"
  url      = env("DATABASE_URL") // Ej: postgresql://azul_admin:passwordSecreta@localhost:5432/mi_proyecto_exitoso
}
```

---

## 🧭 Resumen de la Doctrina `azulinc`

> Empieza siempre pequeño, local e invisible con **SQLite**.
> Solo escala a un contenedor dedicado de **PostgreSQL Rootless** cuando las métricas de carga del proyecto (y no la expectativa tecnológica) realmente te lo exijan.

---

## 🛠️ Anexo: Guía de Implementación Paso a Paso (Rootless PostgreSQL)

A continuación, documentamos la secuencia exacta de comandos ejecutada en el servidor para levantar exitosamente la Base de Datos PostgreSQL de `azulinc` de forma secreta en el puerto `5433`.

### 1. Activar Persistencia de Docker para `azulinc`

Desde un usuario sudoer normal (ej. `fr4nk`), necesitamos obligar a Linux a correr el motor de contenedores de `azulinc` incluso cuando él no está con sesión activa:

```bash
# Mantén el perfil del usuario activo en segundo plano
sudo loginctl enable-linger azulinc

# Inicia su demonio Docker privado
sudo -u azulinc bash -c 'export XDG_RUNTIME_DIR=/run/user/$(id -u azulinc) && systemctl --user start docker'

# Haz que inicie automáticamente tras reiniciar el servidor
sudo -u azulinc bash -c 'export XDG_RUNTIME_DIR=/run/user/$(id -u azulinc) && systemctl --user enable docker'
```

### 2. Configurar el Entorno del Usuario

Entramos como el usuario aislado `azulinc` y configuramos su terminal para que siempre encuentre su Docker oculto:

```bash
# Cambiar la identidad temporalmente
sudo -i -u azulinc

# Enseñar a bash dónde encontrar el socket (enchufe) privado de Docker
echo "export XDG_RUNTIME_DIR=/run/user/\$(id -u)" >> ~/.bashrc
echo "export DOCKER_HOST=unix://\$XDG_RUNTIME_DIR/docker.sock" >> ~/.bashrc

# Recargar configuración
source ~/.bashrc
```

### 3. Crear Estructura e Iniciar (Docker Compose)

Aislamos la carpeta en `~/apps/databases/postgres_ninja`.  
Asegurarnos de que el `docker-compose.yml` de la base de datos apunte exclusívamente al puerto privado interno de la red (ej. `127.0.0.1:5433:5432`).

```bash
# Asumiendo que docker-compose.yml está configurado
cd ~/apps/databases/postgres_ninja

# Levantar silenciosa y aisladamente
docker compose up -d
```

### 🧠 Entendiendo Namespace: El Súperpoder de `docker unshare`

Al listar los archivos de la carpeta del proyecto (`ls -la ./data`), notarás que el sistema arroja `Permission denied`. **Esto no es un error, es la máxima prueba de seguridad Rootless.**

Linux miente a propósito a tu usuario `azulinc`. Docker ha mapeado el ID del dueño de los archivos de la base de datos a un UID ficticio e inexistente en el sistema principal (por ejemplo, `100070`). Esto significa que si un virus entrara a tu sesión de `azulinc`, no podría jamás leer o escribir la base de datos, porque los archivos pertenecen a un fantasma hiper-restringido.

**¿Cómo administras estos archivos manualmente si es necesario?**
Debes pedirle a Docker que te "preste" esos permisos ficticios temporalmente entrando a su dimensión (Namespace). El comando es:

```bash
# Listar los archivos protegidos como si fueras el motor Rootless
docker unshare ls -la ./data

# Borrar todo (Peligro extremo) si se corrompiera
docker unshare rm -rf ./data
```

---

## 🔌 Anexo: Conexión Visual (DBeaver) a `azulinc`

Dado que la base de datos `postgres_ninja` está aislada en `127.0.0.1` dentro del servidor, un cliente visual externo (como DBeaver) no puede alcanzarla directamente a través de la IP de Tailscale. La solución profesional y segura es usar **Port Forwarding (Túneles SSH locales)**.

### Paso 1: Abrir el portal en tu computadora (WSL/Terminal Local)

No uses la pestaña interna de "SSH" de DBeaver (suele fallar si tienes protecciones MFA estrictas en el servidor). En su lugar, abre una terminal local en tu computadora y ejecuta:

```bash
ssh -L 5433:127.0.0.1:5433 proliant
```

_(Ingresa tu llave y código MFA si te lo pide. Una vez logueado, **minimiza esa ventana**, no la cierres. El túnel está vivo mientras esa ventana exista)._

### Paso 2: Configurar DBeaver

1. Crea una nueva conexión PostgreSQL.
2. En la pestaña principal (**General**), configura lo siguiente:
   - **Host:** `localhost` _(DBeaver creerá que la base está en tu compu)_
   - **Port:** `5433`
   - **Database:** `ninja_master_db`
   - **Username:** `ninja_admin`
   - **Password:** `SecretNinjaPassword123!`
3. Asegúrate de que en la pestaña **SSH** esté apagada o desmarcada la opción "Use SSH Tunnel".
4. Presiona **Probar conexión**.

El tráfico viajará invisíblemente desde DBeaver -> Túnel WSL Local -> Servidor ProLiant -> Base de Datos Aislada.

---

## 🛠️ Anexo: Creación de Nuevas Bases de Datos y Usuarios

Al igual que en la base de datos corporativa, el contenedor `postgres_ninja` es un **Servidor Completo**. No necesitas crear más contenedores para otros proyectos secretos, puedes alojarlos todos aquí adentro.

### Método 1: La Vía Gráfica (DBeaver) - _Recomendado_

Con DBeaver conectado vía Túnel SSH, la gestión es idéntica a cualquier otra base de datos:

**Para crear una Base de Datos:**

1. Despliega la conexión en DBeaver.
2. Clic derecho sobre la carpeta **"Databases"** -> **"Create New Database"**.
3. Asigna el nombre (ej. `bot_trading`) y haz clic en "OK".

**Para crear un Usuario (Rol) Nuevo:**

1. Clic derecho sobre la carpeta **"Roles"** -> **"Create New Role"**.
2. Dale un nombre y contraseña. Presiona `Ctrl + S` para guardar.

### Método 2: La Vía Terminal (Hacker Mode Rootless)

Si prefieres la terminal, recuerda que el de azulinc es un contenedor aislado. Para inyectarle un comando de creación, debes estar _logueado como `azulinc`_.

Desde tu terminal (`fr4nk`), corre este comando completo para crear una base de datos nueva llamada `nuevo_proyecto`:

```bash
sudo -u azulinc bash -c 'export XDG_RUNTIME_DIR=/run/user/$(id -u azulinc) && export DOCKER_HOST=unix://$XDG_RUNTIME_DIR/docker.sock && docker exec -it postgres_ninja createdb -U ninja_admin nuevo_proyecto'
```

---

## 🔑 Anexo: Cambio de Contraseña de `ninja_admin`

Si necesitas rotar la contraseña del superusuario aislado `ninja_admin`, recuerda que cambiar textualmeste el archivo `.env` o el `docker-compose.yml` no afectará la base de datos que ya está viva. Debes cambiarla primero internamente.

### Opción 1: Desde DBeaver (La más rápida)

1. Abre una ventana de **"SQL Editor"** en DBeaver mientras estás conectado a `localhost`.
2. Ejecuta este comando, personalizando la clave:

```sql
ALTER USER ninja_admin WITH PASSWORD 'Sexto_Sentido_Ninja_123';
```

### Opción 2: Desde la Terminal (Fuerza Bruta Rootless)

Si no puedes abrir DBeaver, ejecuta este monstruo de comando desde la cuenta de `fr4nk` para penetrar las distintas capas de aislamiento y cambiar la clave por dentro:

```bash
sudo -u azulinc bash -c 'export XDG_RUNTIME_DIR=/run/user/$(id -u azulinc) && export DOCKER_HOST=unix://$XDG_RUNTIME_DIR/docker.sock && docker exec -it postgres_ninja psql -U ninja_admin -d ninja_master_db -c "ALTER USER ninja_admin WITH PASSWORD '\''Sexto_Sentido_Ninja_123'\'';"'
```

### Paso Final Indispensable

Edita inmediatamente el archivo `docker-compose.yml` que creamos originalmente en `~/apps/databases/postgres_ninja` para que la variable de texto refleje la nueva contraseña. De lo contrario, los planos de tu base de datos vivirán en la mentira.
