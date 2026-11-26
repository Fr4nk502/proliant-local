# Guía de Instalación: Fastfetch en Ubuntu 24.04 LTS (ProLiant Server)

Esta guía documenta los pasos necesarios para instalar `fastfetch` en un servidor Ubuntu 24.04 LTS (Noble Numbat), como el HP ProLiant, donde la herramienta no está disponible en los repositorios oficiales base.

## ⚠️ Contexto Importante para Ubuntu 24.04

A diferencia de versiones futuras (como Ubuntu 25.04) donde `fastfetch` ya está en el repositorio oficial `universe`, en Ubuntu 24.04 es necesario utilizar un **PPA (Personal Package Archive)** de la comunidad para obtenerlo. Esto asegura que el servidor reciba la herramienta de forma segura y se mantenga actualizada con los comandos estándar de mantenimiento.

---

## Proceso de Instalación

Sigue estos pasos dentro de la terminal de tu servidor (`fr4nk@proliant-server`):

### Paso 1: Agregar el Repositorio PPA

Ejecuta el siguiente comando para agregar el repositorio oficial recomendado por los desarrolladores de Fastfetch.

> [!NOTE]
> El sistema te pedirá tu contraseña de `sudo` y luego te solicitará presionar `ENTER` para confirmar la adición del repositorio.

```bash
sudo add-apt-repository ppa:zhangsongcui3371/fastfetch
```

### Paso 2: Actualizar la Lista de Paquetes

Es crucial decirle al servidor que refresque su catálogo interno para que reconozca el nuevo repositorio que acabamos de agregar.

```bash
sudo apt update
```

### Paso 3: Instalar Fastfetch

Con el sistema actualizado, procede a instalar la herramienta de manera directa. El sufijo `-y` le dice al sistema que acepte automáticamente cualquier confirmación de espacio en disco.

```bash
sudo apt install fastfetch -y
```

---

## Configuración de Ejecución Automática (Autorun)

Para que el hermoso resumen del sistema aparezca automáticamente cada vez que inicies sesión por SSH, debes agregar el comando al final de tu archivo de configuración personal (profile).

### Método Automático

Ejecuta este único comando para añadir `fastfetch` al final de tu archivo `.bashrc`:

```bash
echo 'fastfetch' >> ~/.bashrc
```

### (Opcional) Método Manual

1. Abre el archivo con el editor nano: `nano ~/.bashrc`
2. Ve hasta la última línea del archivo (puedes usar `Alt + /`).
3. Agrega una nueva línea y escribe únicamente la palabra: `fastfetch`
4. Guarda y sal (Presiona `Ctrl + O`, luego `ENTER`, y finalmente `Ctrl + X`).

---

## Verificación

Para comprobar que todo funciona, simplemente puedes escribir el comando de nuevo en tu terminal actual o cerrar sesión (con el comando `exit`) y volver a entrar:

```bash
fastfetch
```

¡Deberías ver inmediatamente el logotipo de tu sistema operativo y las especificaciones de hardware en colores!
