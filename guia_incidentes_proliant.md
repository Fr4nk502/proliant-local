# Guía rápida: qué hacer si el proliant "deja de responder"

Para cuando la web de sync_stock no abre y el SSH no contesta. Está pensada para seguirla en orden, sin experiencia previa.

**Regla principal: no reinicies de golpe.** Dedica 2 minutos a recoger pistas. Después del reinicio ya no se pueden recuperar.

Datos del servidor:

| Dato | Valor |
| :--- | :--- |
| IP en la LAN | `172.16.11.21` |
| IP en Tailscale | `100.79.144.77` |
| Web de sync_stock | `http://172.16.11.21:5000` |
| SSH | `ssh proliant` (clave + código de Google Authenticator) |
| Salida de video | VGA (se puede conectar monitor y teclado) |

## 1. ¿Es el servidor o es mi equipo?

Prueba desde un **segundo dispositivo** (el teléfono en el Wi-Fi de la oficina, otra PC):

```bash
ping -c 3 172.16.11.21
```

```bash
ping -c 3 100.79.144.77
```

Abre también `http://172.16.11.21:5000` en el navegador.

## 2. Mira el servidor

- **Luces del puerto de red** (enlace y actividad): ¿parpadean o están apagadas?
- **Consola:** conecta un monitor y teclado.
  - Si ves un login y responde al teclado, el sistema está vivo.
  - Si la pantalla está congelada o no responde, está colgado.

## 3. Cómo leerlo

| Qué ves | Qué sugiere |
| :--- | :--- |
| Responde al ping, pero ni SSH ni web | Posible bloqueo del disco con el kernel vivo (ya pasó antes) |
| No responde nadie y las luces de red están apagadas | Cable, switch o corriente |
| Falla solo desde tu PC, otros dispositivos entran | Tu red o Tailscale en tu equipo |
| Hay consola viva pero no hay red | Problema de red del servidor |

## 4. Si hay que reiniciar

1. **Una pulsación corta** del botón de encendido inicia un apagado ordenado. Espera hasta **3 minutos**.
2. Solo si no hay ningún avance (pantalla y luces sin cambios), mantén el botón **5 segundos**.

## 5. Después del reinicio

Antes de hacer nada más, conéctate y guarda esto (muestra qué pasó justo antes de caer):

```bash
ssh proliant "journalctl --list-boots | tail -3; journalctl -b -1 -n 40 --no-pager"
```

Revisa también el correo de Healthchecks (incluido spam): debe llegar un aviso de **reinicio inesperado** y luego uno de **recuperado**.

## 6. Apunta (aunque sea en el celular)

- La hora a la que lo notaste.
- Qué probaste y qué respondió cada prueba.
- Cómo estaban las luces y la pantalla.

Esos datos se cruzan con los registros del servidor para saber qué pasó.

## Contexto: lo que se descubrió el 16/10/2026

- El servidor **no estaba congelado**: hasta las 07:02 procesaba, escribía en disco y enviaba sus latidos.
- Por eso **no llegaron correos**: el monitor vigila la salud de la máquina, no si se puede entrar por la web o el SSH.
- Quedó sin explicar por qué la web y el SSH no respondían. La hipótesis es la red entre el equipo y el servidor, sin confirmar.

## Mejoras pendientes

1. Que el monitor pruebe también la web (`localhost:5000`), no solo los contenedores.
2. Un chequeo desde otra máquina hacia el servidor (puertos 22 y 5000).
3. Activar el registro de peticiones de gunicorn.
