# 🛡️ Guía: Cloudflare Zero Trust para `azulinc`

Esta guía detalla cómo exponer servicios internos de `azulinc` hacia el internet de forma ultra-segura utilizando el dominio `azulinc-app.com` y protección de identidad (Zero Trust).

---

## 🏗️ Paso 1: Configuración del Túnel (Capa de Transporte)

El túnel conecta tu servidor ProLiant con la red de Cloudflare sin abrir puertos en tu router.

1.  **Entra a tu Panel de Cloudflare Zero Trust:** [one.dash.cloudflare.com](https://one.dash.cloudflare.com)
2.  **Navega a:** `Networks` -> `Tunnels`.
3.  **Selecciona tu Túnel actual** (o crea uno nuevo llamado `proliant-azulinc`).
4.  **Añadir un Public Hostname:**
    *   **Subdomain:** `vortex` (o el nombre de tu app).
    *   **Domain:** `azulinc-app.com`.
    *   **Service Type:** `HTTP`.
    *   **URL:** `localhost:3000` (o el puerto donde corra tu app).

---

## 🔐 Paso 2: Protección con Contraseña (Capa de Acceso)

Aquí es donde configuramos que Cloudflare pida una identificación antes de dejar pasar a alguien.

1.  **Navega a:** `Access` -> `Applications`.
2.  **Haz clic en "Add an Application"** -> Selecciona `Self-hosted`.
3.  **Configuración de la Aplicación:**
    *   **Application name:** `Vortex Alpha`.
    *   **Domain:** `vortex.azulinc-app.com`.
4.  **Configuración de Políticas (Policies):**
    *   **Policy name:** `Solo para el Jefe`.
    *   **Action:** `Allow`.
    *   **Configure a rule (Include):**
        *   **Selector:** `Emails`.
        *   **Value:** `tu-correo@ejemplo.com` (Pon aquí el correo que revisas en tu celular).

---

## 📱 Paso 3: Cómo entrar desde Internet

Una vez configurado, el flujo de acceso será el siguiente:

1.  Escribes `https://vortex.azulinc-app.com` en cualquier navegador del mundo.
2.  **Cloudflare te detiene:** Verás una pantalla oficial de Cloudflare pidiéndote tu correo.
3.  **Código Seguro:** Cloudflare te enviará un código de 6 dígitos a tu correo (MFA).
4.  **Acceso Concedido:** Ingresas el código y ¡PUM!, estarás dentro de tu app alojada en el ProLiant.

---

### 💡 Beneficio de este método
A diferencia de una contraseña tradicional (que puede ser adivinada o robada), este método de **Zero Trust** asegura que solo alguien con acceso a tu correo electrónico pueda ver la aplicación. Además, tu servidor ProLiant sigue siendo invisible para el resto del internet.
