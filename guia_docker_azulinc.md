# 🐳 Guía: Docker Rootless (Usuario `azulinc`)

Esta guía explica cómo funciona docker dentro del entorno aislado de `azulinc`.

## 1. ¿Qué es Docker Rootless?

A diferencia del Docker tradicional, el modo **Rootless** permite correr contenedores sin privilegios de administrador (`sudo`).

- **Aislamiento:** Es mucho más seguro. Si un hacker lograra entrar a un contenedor de `azulinc`, no tendría acceso al resto del servidor.
- **Privacidad:** Los contenedores que corras aquí son invisibles para otros usuarios del sistema.

## 2. Cómo Entrar y Operar

Para gestionar estos contenedores, **debes** estar logueado como el usuario `azulinc`.

```bash
# 1. Convertirte en azulinc (si tienes el alias configurado)
azulinc

# 2. Verificar que Docker funciona para este usuario
docker ps
```

## 3. Comandos Importantes

| Acción                        | Comando                                                       |
| :---------------------------- | :------------------------------------------------------------ |
| **Ver logs de un contenedor** | `docker logs [NOMBRE_CONTENEDOR]`                             |
| **Reiniciar un servicio**     | `docker compose restart` (Dentro del directorio del proyecto) |
| **Levantar con cambios**      | `docker compose up -d --build`                                |

## 4. Cómo Crear un Nuevo Contenedor (Paso a Paso)

Para desplegar una nueva aplicación como `azulinc`, sigue este flujo de trabajo:

### Paso 1: Preparar los archivos

Crea una carpeta para tu proyecto y dentro coloca al menos dos archivos:

1.  **`Dockerfile`**: Define cómo se construye la imagen de tu app.
2.  **`docker-compose.yml`**: Define cómo se ejecuta el contenedor.

### Paso 2: Configurar el puerto

En el `docker-compose.yml`, asegúrate de usar un puerto mayor a **1024**.
_Ejemplo:_

```yaml
ports:
  - "3000:3000" # Mapea el puerto 3000 del servidor al 3000 del contenedor
```

### Paso 3: Construir y Levantar

Desde la carpeta del proyecto, ejecuta:

```bash
docker compose up -d --build
```

- `-d`: (Detached) Corre en segundo plano.
- `--build`: Fuerza a Docker a reconstruir la imagen si cambiaste algo en el código.

### Paso 4: Verificar

1.  `docker ps`: Debería aparecer tu contenedor con estado "Up".
2.  `docker logs -f [nombre]`: Para ver en tiempo real si la aplicación arrancó bien.

## 5. Diferencias Clave

- **Puertos Bajos:** `azulinc` no puede abrir puertos menores al 1024 (ej. puerto 80). Por eso usamos puertos altos como el 3000 y luego los sacamos a internet vía Cloudflare.
- **Variables de Entorno:** El demonio de Docker corre bajo el proceso del usuario. Si reinicias el servidor, Docker Rootless se iniciará automáticamente gracias al comando `loginctl enable-linger azulinc` que ejecutamos ayer.

---

> [!TIP]
> Si alguna vez te da un error de "Cannot connect to Docker daemon", asegúrate de que estás usando el usuario `azulinc` y no `fr4nk`.
