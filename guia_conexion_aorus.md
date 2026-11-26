# 💻 Guía de Configuración: Conectar Nueva Computadora Aorus al Servidor ProLiant

Esta guía te guiará paso a paso para configurar tu nueva computadora **Aorus** para que tenga exactamente los mismos accesos y comodidades que tu computadora actual (HP).

Dado que el servidor ProLiant está fortificado con altos estándares de seguridad, la conexión consta de 5 sencillos pasos.

---

## 📋 Resumen del Flujo de Conexión

```mermaid
graph TD
    A[1. Instalar Tailscale en Aorus] --> B[2. Generar Llave SSH en Aorus]
    B --> C[3. Autorizar Llave en ProLiant]
    C --> D[4. Crear archivo config de SSH]
    D --> E[5. Configurar el alias 'azulinc']
```

---

## 🛠️ Paso a Paso

### 1. 🌐 Conectar la Aorus a Tailscale
El servidor ProLiant no está expuesto a la red pública; solo es visible a través de tu red privada de **Tailscale** (IP `100.79.144.77`).

1. Descarga e instala **Tailscale** en tu nueva Aorus desde [tailscale.com/download](https://tailscale.com/download).
2. Inicia sesión con la misma cuenta que usas en tu computadora actual.
3. Asegúrate de que Tailscale esté conectado (`Connected`).
4. Abre la terminal en tu Aorus y verifica que hay conexión con el servidor corriendo:
   ```bash
   ping 100.79.144.77
   ```
   *(Si responde, ¡vamos por excelente camino!)*

---

### 2. 🔑 Generar una Llave SSH en tu Aorus
Dado que la autenticación por contraseña está desactivada por seguridad, necesitas una llave criptográfica.

> [!TIP]
> **Mejor Práctica:** Es más seguro y limpio generar una llave nueva para cada dispositivo en lugar de copiar la llave de la computadora HP a la Aorus. Así, si en algún momento pierdes una de las laptops, solo revocas esa llave específica sin perder acceso desde la otra.

1. Abre la terminal en tu **Aorus** y ejecuta:
   ```bash
   ssh-keygen -t ed25519 -C "fr4nk@aorus"
   ```
2. Presiona `Enter` a todo para guardarla en la ruta por defecto (`~/.ssh/id_ed25519`) sin contraseña (o con contraseña si deseas protección extra en local).
3. Muestra en pantalla el contenido de tu nueva llave pública ejecutando:
   ```bash
   cat ~/.ssh/id_ed25519.pub
   ```
4. **Copia todo el texto que aparezca** (debe comenzar con `ssh-ed25519 ...`).

---

### 3. 📝 Autorizar tu nueva Aorus en el Servidor ProLiant
Ahora debemos decirle al servidor ProLiant que acepte la llave de tu Aorus. 

Como ya tienes acceso al servidor desde esta computadora (HP), el método más rápido y seguro es agregarlo desde aquí:

1. En **esta computadora HP** (donde estás ahora), abre la terminal.
2. Ejecuta el siguiente comando reemplazando `PEGAR_AQUI_LA_LLAVE_PUBLICA_DE_AORUS` por el texto que copiaste en el paso anterior (asegúrate de mantener las comillas simples):
   ```bash
   ssh proliant "echo 'PEGAR_AQUI_LA_LLAVE_PUBLICA_DE_AORUS' >> ~/.ssh/authorized_keys"
   ```
3. El servidor te pedirá el **Verification code** (MFA) habitual. Introdúcelo desde la app Google Authenticator de tu celular.

Una vez hecho esto, el servidor ProLiant ya reconocerá a tu nueva Aorus como un dispositivo de confianza.

---

### 4. ⚙️ Crear el Archivo de Configuración de SSH en la Aorus
Para evitar escribir `ssh fr4nk@100.79.144.77` cada vez y poder usar el comando corto `ssh proliant`, debes configurar el archivo SSH de la Aorus.

1. En tu **Aorus**, crea la carpeta para sockets de conexiones rápida:
   ```bash
   mkdir -p ~/.ssh/sockets
   ```
2. Abre o crea el archivo de configuración con un editor de texto (ej. `nano`):
   ```bash
   nano ~/.ssh/config
   ```
3. Pega el siguiente bloque de configuración:
   ```text
   Host proliant
       HostName 100.79.144.77
       User fr4nk
       ControlMaster auto
       ControlPath ~/.ssh/sockets/%r@%h:%p
       ControlPersist 10m
   ```
4. Guarda el archivo (En `nano`: presiona `Ctrl+O`, luego `Enter`, y sal con `Ctrl+X`).

---

### 5. 🐳 Configurar el Alias `azulinc` (Docker Rootless)
Para que puedas usar el comando rápido `azulinc` para gestionar tus proyectos en Docker sin sudo, agrega el alias en la terminal de la Aorus:

1. Abre el archivo de configuración de tu shell (normalmente `.bashrc` o `.zshrc` si usas Zsh):
   ```bash
   nano ~/.bashrc
   ```
2. Ve al final del archivo y añade la siguiente línea:
   ```bash
   alias azulinc='ssh proliant -t "sudo -i -u azulinc"'
   ```
3. Guarda y cierra (`Ctrl+O`, `Enter`, `Ctrl+X`).
4. Recarga la configuración de la terminal en la Aorus:
   ```bash
   source ~/.bashrc
   ```

---

## 🔒 2FA / Google Authenticator (MFA)
**¿Qué pasa con el código de 6 dígitos?**
¡No tienes que configurar nada nuevo! Dado que el MFA se configuró en el *servidor*, cuando te conectes por primera vez desde tu Aorus usando `ssh proliant`, el servidor te pedirá tu llave SSH (que ya configuramos) y luego te pedirá el `Verification code`. 

Simplemente abre la app **Google Authenticator** en tu celular y usa el mismo código que has estado usando hasta ahora. 📱✨

---

## 🐙 🌐 Conexión con GitHub y NameHero

Para configurar tu acceso a **GitHub** y **NameHero** en tu Aorus, tienes dos opciones muy claras:

### Opción A: Copiar tus Llaves Existentes (Recomendada por comodidad) ⚡
Como ya tienes estas llaves autorizadas en los servidores de GitHub y NameHero, si las copias a tu Aorus, **todo funcionará de inmediato** sin tener que configurar nada en sus páginas web.

Dado que tienes **Tailscale** activo en ambas computadoras, la forma más rápida y segura de transferirlas es usando **Taildrop** (la función integrada de Tailscale para enviar archivos entre tus propios dispositivos) o usando un pendrive/carpeta compartida.

#### Archivos que debes transferir desde tu HP a tu Aorus:
1. `~/.ssh/id_ed25519_github` (Llave privada de GitHub)
2. `~/.ssh/id_ed25519_github.pub` (Llave pública de GitHub)
3. `~/.ssh/id_ed25519_namehero` (Llave privada de NameHero)
4. `~/.ssh/id_ed25519_namehero.pub` (Llave pública de NameHero)

> [!IMPORTANT]
> **Permisos de Archivo obligatorios en Linux/WSL (Aorus):**
> Después de copiar los archivos en la carpeta `~/.ssh/` de tu Aorus, abre la terminal en la Aorus y ejecuta estos comandos para darles los permisos correctos (o SSH se negará a usarlos por seguridad):
> ```bash
> chmod 600 ~/.ssh/id_ed25519_github
> chmod 600 ~/.ssh/id_ed25519_namehero
> chmod 644 ~/.ssh/id_ed25519_github.pub
> chmod 644 ~/.ssh/id_ed25519_namehero.pub
> ```

---

### Opción B: Generar Llaves Nuevas en la Aorus (Recomendada por máxima seguridad) 🛡️
Si prefieres no mover llaves privadas entre laptops, puedes generar llaves nuevas específicas para la Aorus y agregarlas manualmente en cada servicio.

#### 1. Para GitHub:
1. En tu **Aorus**, ejecuta:
   ```bash
   ssh-keygen -t ed25519 -C "fr4nk@aorus-github" -f ~/.ssh/id_ed25519_github
   ```
2. Muestra la llave pública y cópiala:
   ```bash
   cat ~/.ssh/id_ed25519_github.pub
   ```
3. Ve a [github.com/settings/keys](https://github.com/settings/keys), haz clic en **New SSH Key** y pégala.

#### 2. Para NameHero:
1. En tu **Aorus**, ejecuta:
   ```bash
   ssh-keygen -t ed25519 -C "fr4nk@aorus-namehero" -f ~/.ssh/id_ed25519_namehero
   ```
2. Copia la llave pública que se muestra con:
   ```bash
   cat ~/.ssh/id_ed25519_namehero.pub
   ```
3. En **esta computadora HP** (donde ya tienes acceso a NameHero), ejecuta este comando para autorizar la nueva llave de la Aorus:
   ```bash
   ssh namehero "echo 'PEGAR_AQUI_LA_LLAVE_PUBLICA_DE_AORUS_NAMEHERO' >> ~/.ssh/authorized_keys"
   ```

---

## ⚙️ Replicar el SSH Config Completo en la Aorus
Una vez que tengas las llaves en tu Aorus (ya sean copiadas o nuevas), tu archivo `~/.ssh/config` en la Aorus debe quedar completo para dar soporte a los tres servicios.

Edita tu archivo `~/.ssh/config` en la Aorus y déjalo exactamente así:

```text
Host github.com
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519_github
    AddKeysToAgent yes

Host namehero
    HostName node306.namehero.net
    User cvrcom
    Port 37980
    IdentityFile ~/.ssh/id_ed25519_namehero
    AddKeysToAgent yes

Host proliant
    HostName 100.79.144.77
    User fr4nk
    ControlMaster auto
    ControlPath ~/.ssh/sockets/%r@%h:%p
    ControlPersist 10m
```

---

## 🧪 ¡A probar todas las conexiones en tu Aorus!
Una vez configurado todo, puedes probar que cada servicio responde de manera exitosa desde la terminal de tu **Aorus**:

1. **Servidor ProLiant:**
   ```bash
   ssh proliant
   ```
   *(Debería pedirte el código de verificación de Google Authenticator e iniciar sesión).*

2. **Entorno Docker ProLiant:**
   ```bash
   azulinc
   ```
   *(Debería llevarte directamente al entorno rootless).*

3. **GitHub:**
   ```bash
   ssh -T git@github.com
   ```
   *(Debería responder: "Hi fr4nk! You've successfully authenticated...")*

4. **NameHero:**
   ```bash
   ssh namehero
   ```
   *(Debería conectarse directamente al servidor de NameHero).*

