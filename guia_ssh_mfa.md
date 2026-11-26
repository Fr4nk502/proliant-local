# 🔐 Guía de Gestión: SSH Multifactor (MFA)

Esta guía explica cómo gestionar el acceso con Google Authenticator para asegurar que nunca te quedes fuera del servidor ProLiant.

## 1. Funcionamiento del Acceso

Para entrar por SSH, ahora el servidor exige **dos cosas**:

1.  **Tu llave privada:** (Gestionada por GNOME Keyring en tu WSL/Windows).
2.  **Código de 6 dígitos:** (Generado por la app Google Authenticator en tu celular).

## 2. Qué hacer si pierdes el celular

> [!IMPORTANT]
> **Plan de Rescate:** Si pierdes el acceso a la app, debes usar los **Emergency Scratch Codes** que se generaron al instalar el sistema.

Si tienes los códigos:

1.  Inicia sesión normal: `ssh proliant`.
2.  Cuando pida `Verification code`, introduce uno de tus códigos de emergencia (cada uno sirve una sola vez).

## 3. Cambiar o Sincronizar un nuevo Celular

Si vas a cambiar de teléfono, debes generar un nuevo código QR:

1.  Entra al servidor con tu celular actual.
2.  Ejecuta: `google-authenticator`.
3.  Sigue los pasos (di que sí a todo: `y`) y escanea el nuevo código QR con tu nuevo teléfono.
4.  **IMPORTANTE:** Borra la cuenta vieja de tu app para no confundirte.

## 4. Desactivación de Emergencia (Requiere Sudo)

Si necesitas entrar y NO tienes ni el celular ni los códigos, deberás pedirle a otro administrador o entrar físicamente al servidor para comentar estas líneas en `/etc/ssh/sshd_config`:

```bash
# Comentar estas líneas para desactivar el MFA temporalmente
# AuthenticationMethods publickey,keyboard-interactive
# KbdInteractiveAuthentication yes
```

Luego reinicia el servicio: `sudo systemctl restart ssh`.

---

> [!WARNING]
> Nunca compartas tu archivo `~/.google_authenticator`. Ese archivo contiene la llave maestra que genera tus códigos.
