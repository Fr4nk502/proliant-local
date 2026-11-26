# 🐳 Guía de Instalación: Docker Oficial (System-Wide) para Servidores de Empresa

Esta guía documenta los pasos oficiales para instalar Docker Engine a nivel de sistema en Ubuntu 24.04 LTS.

Este tipo de instalación ("System-Wide") está diseñada específicamente para cargas de trabajo corporativas (como las aplicaciones de `/opt/lapalma`), permitiendo a `systemd` gestionar los contenedores en el arranque y a los usuarios con permisos (grupo `docker`) operarlos administrativamente.

---

## ⚠️ Advertencia de Privilegios

La instalación y configuración inicial de **Docker no-rootless** (Docker Normal) toca componentes profundos del núcleo de Linux (redes virtuales, montajes de discos), por lo que todos los comandos de instalación deben ser ejecutados por un usuario con privilegios de `sudo`, en este caso el usuario administrador `fr4nk`.

---

## 🛠️ Fase 1: Limpieza e Instalación desde el Repositorio Oficial (Apt)

Para garantizar que obtenemos la versión más reciente y segura (no la versión nativa desactualizada de Ubuntu), descargaremos la llave del repositorio propio de Docker Inc.

Copia y pega este bloque completo en la terminal de tu servidor:

```bash
# 1. Preparar el sistema e instalar certificados de seguridad
sudo apt-get update && sudo apt-get install ca-certificates curl -y

# 2. Descargar e instalar la clave GPG oficial criptográfica de Docker
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

# 3. Insertar el repositorio oficial a las fuentes de actualización de Ubuntu
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 4. Refrescar paquetes e instalar Docker Engine, CLI y Compose
sudo apt-get update
sudo apt-get install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin -y
```

---

## 👤 Fase 2: Configuración de Permisos (Post-Instalación)

Por defecto, solo el superusuario (`root`) puede usar el comando `docker`. Al ser `fr4nk` el administrador técnico de los proyectos en `/opt/lapalma`, debemos darle autorización para que pueda manejar el software sin estar escribiendo la contraseña de `sudo` constantemente.

Ejecuta el siguiente comando para agregar tu usuario a la lista blanca del grupo de administradores de Docker:

```bash
sudo usermod -aG docker fr4nk
```

> [!IMPORTANT]
> **Refrescar la Sesión:** El sistema de permisos de Linux en grupos solo se asigna al _comenzar una sesión_. Dado que ya estás conectado, el grupo `docker` actual no ha hecho efecto en tu terminal abierta.
> **Debes escribir obligatoriamente `exit` para cerrar tu sesión remota, y volver a entrar con `ssh proliant`**.

---

## 🏛️ Fase 3: Aprovisionamiento del Entorno Corporativo

Siguiendo el estándar de Linux puro (Filesystem Hierarchy Standard), todo software empresarial o código fuente que no pertenezca al sistema operativo principal debe hospedarse en la carpeta `/opt`.

Aquí instalaremos todo lo referente a la Ferretería:

```bash
# 1. Crear el directorio oficial
sudo mkdir -p /opt/lapalma

# 2. Cambiar al usuario "dueño" legítimo para no requerir sudo al programar.
sudo chown -R fr4nk:fr4nk /opt/lapalma
```

---

## ✅ Fase 4: Verificación Final del Entorno

Después de haber salido (`exit`), vuelto a entrar y creado la carpeta. Ejecutamos nuestra prueba de contacto maestra para verificar que `fr4nk` puede pedirle contenedores al Engine corporativo.

```bash
docker run hello-world
```

Si el servidor arroja el mensaje `"Hello from Docker!"`, el backend arquitectónico dual está terminado y operativo. Todo lo que corra desde `/opt/lapalma` se comportará de manera sólida a nivel sistema, mientras no toca en absoluto los proyectos en la sombra que corren bajo el usuario aislado `azulinc`.
