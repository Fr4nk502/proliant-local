# 🛑 Cómo Revertir el Acceso Directo a `azulinc`

Si en el futuro deseas eliminar el acceso directo ("portal") que configuramos hoy por razones de seguridad o auditoría, sigue estos pasos precisos:

## 1. Eliminar Permisos en el Servidor (ProLiant)
Este es el paso más importante. Quita la autorización para que `fr4nk` pueda convertirse en `azulinc` sin contraseña.

**Comando (ejecutar dentro de ProLiant):**
```bash
sudo rm /etc/sudoers.d/azulinc-access
```

---

## 2. Eliminar el Alias en tu Computadora (Windows/WSL)
Este paso elimina el comando "corto" de tu terminal local.

**Comando (ejecutar en tu terminal de Windows/Ubuntu):**
```bash
# Opción A: Abrir el archivo y borrar la línea manualmente
nano ~/.bashrc
# (Busca la línea que dice "alias azulinc=..." y bórrala. Guarda con Ctrl+O y sal con Ctrl+X).

# Opción B: Comando rápido para borrarlo automáticamente
sed -i '/alias azulinc/d' ~/.bashrc && source ~/.bashrc
```

---

### Resultado esperado:
Después de hacer esto, si intentas escribir `azulinc`, tu terminal te dirá `command not found` o, si intentas el comando manual de ssh, el servidor te pedirá la contraseña de `azulinc` (la cual es secreta/desconocida), bloqueando el acceso de nuevo.
