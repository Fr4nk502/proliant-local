# Guía Paso a Paso para Restaurar el Proyecto QRcode en Aorus

Esta guía detalla el proceso para restaurar el proyecto **qrcode** con todo su historial de Git, ramas, archivos `.env`, credenciales y modificaciones locales intactas utilizando el archivo comprimido `qrcode_backup.tar.gz` en tu memoria USB.

---

### Paso 1: Conectar y Montar la Memoria USB en Aorus
Asegúrate de que la memoria USB está conectada y móntala en el WSL Ubuntu de la Aorus:

```bash
sudo mkdir -p /mnt/u
sudo mount -t drvfs U: /mnt/u
```
*(Si en Windows la USB tomó otra letra como la E:, reemplaza `U:` por `E:`)*.

---

### Paso 2: Descomprimir el Proyecto en `/home/fr4nk/apps/`
Dado que el respaldo está guardado como un archivo Linux comprimido (`.tar.gz`), al descomprimirlo en tu Aorus **se preservarán exactamente todos los permisos de Linux, enlaces simbólicos e historial de Git**:

```bash
# Crear la carpeta de aplicaciones si no existe
mkdir -p /home/fr4nk/apps

# Descomprimir el respaldo directamente en la carpeta de aplicaciones
tar -xzf /mnt/u/qrcode_backup.tar.gz -C /home/fr4nk/apps/
```

---

### Paso 3: Descargar las Dependencias (`node_modules`)
Como excluimos las carpetas pesadas para agilizar la copia, ahora debemos volver a descargar las dependencias.

1. **Instalar dependencias del servidor (Back-end):**
   ```bash
   cd /home/fr4nk/apps/qrcode
   npm install
   ```

2. **Instalar dependencias del cliente (Front-end):**
   ```bash
   cd /home/fr4nk/apps/qrcode/client
   npm install
   ```

---

### Paso 4: Desmontar la Memoria USB
Libera la USB para poder expulsarla con seguridad en Windows:

```bash
sudo umount /mnt/u
```

---

¡Listo! Tu repositorio `qrcode` estará 100% configurado, con todas tus ramas locales, cambios pendientes, configuraciones `.env` y credenciales de Google OAuth listas para seguir programando.
