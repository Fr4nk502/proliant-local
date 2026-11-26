# Límites de Recursos en Contenedores Docker

## ¿Por qué se configuraron límites?

Por defecto, Docker no pone ningún límite al uso de CPU o RAM de sus contenedores. Eso significa que si una aplicación tiene un error, es atacada, o simplemente se sobrecarga, podría consumir todos los recursos del servidor y tumbar todo lo demás — incluyendo PostgreSQL y el resto de las aplicaciones.

Los **Cgroups** (Control Groups) son una función del kernel de Linux que permite establecer límites duros de hardware por contenedor, garantizando que el servidor siempre tenga recursos disponibles para el sistema operativo y los demás servicios.

---

## Recursos del servidor

| Recurso | Total disponible |
|---|---|
| CPU | 8 núcleos (Intel Xeon E5405) |
| RAM | 15 GB |

---

## Límites aplicados

| Contenedor | Archivo docker-compose | CPUs máx. | RAM máx. |
|---|---|---|---|
| `sync_stock_app` | `/opt/lapalma/sync_stock/docker-compose.yml` | 2 | 2 GB |
| `sync_stock_worker` | `/opt/lapalma/sync_stock/docker-compose.yml` | 2 | 2 GB |
| `lapalma_app` | `/opt/lapalma/docker-compose.yml` | 1 | 1.5 GB |
| `postgres_maestro` | `/opt/lapalma/postgres_master/docker-compose.yml` | 2 | 4 GB |
| **Total asignado** | | **7 CPUs** | **9.5 GB** |
| **Reservado para el sistema** | | **1 CPU** | **~5.5 GB** |

PostgreSQL recibe más RAM porque las bases de datos se benefician del caché en memoria. El sistema operativo siempre conserva al menos 1 CPU y varios GB libres.

---

## Cómo se implementó

Se agregó la sección `deploy.resources.limits` a cada servicio en sus respectivos archivos `docker-compose.yml`:

```yaml
deploy:
  resources:
    limits:
      cpus: '2.0'
      memory: 2G
```

Luego se reinició cada servicio con `docker compose up -d` para aplicar los cambios. Los contenedores se recrearon automáticamente con los nuevos límites, con una interrupción de servicio de pocos segundos.

---

## Cómo verificar que están activos

```bash
docker inspect sync_stock_app sync_stock_worker lapalma_app postgres_maestro \
  --format '{{.Name}}: CPUs={{.HostConfig.NanoCpus}} MemLimit={{.HostConfig.Memory}}'
```

Un valor de `0` en cualquier campo significa que ese contenedor no tiene límite configurado.

---

## Fecha de implementación

12 de mayo de 2026
