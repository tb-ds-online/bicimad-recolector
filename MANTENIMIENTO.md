# Mantenimiento

Notas para el equipo docente.

## Cómo funciona

| Workflow | Cuándo | Qué hace |
|---|---|---|
| Recoger BiciMAD (`recoger.yml`) | Minutos 7, 22, 37 y 52 de cada hora, hora de Madrid | Lee `station_status` y `station_information` del feed GBFS y guarda una fila por estación en Postgres (Neon) |
| Exportar día a Parquet (`exportar.yml`) | 04:20, hora de Madrid | Exporta el día anterior a `datos/lecturas/`, actualiza `datos/estaciones.parquet` y borra de Postgres los días de más de 30 días que ya están en Parquet |

- Feed: `https://madrid.publicbikesystem.net/customer/gbfs/v2/es/` (GBFS 2.3, sin clave).
- Postgres: proyecto `bicimad` en Neon, plan gratuito. Un día ocupa unos 7,5 MB; el plan da 1 GB por proyecto.
- La conexión está en el secreto `DATABASE_URL` del repositorio, con la cadena directa de Neon (sin `-pooler`).
- Los commits diarios los firma `github-actions[bot]`.

## Quién lanza los workflows

Los lanza [cron-job.org](https://cron-job.org) llamando a la API de GitHub. El cron propio de GitHub (`schedule:`) nunca llegó a dispararse en este repo, y GitHub no garantiza que los workflows programados se ejecuten. Hay dos jobs en cron-job.org, con zona horaria Europe/Madrid:

| Job | Horario (crontab) | URL |
|---|---|---|
| Recoger | `7,22,37,52 * * * *` | `https://api.github.com/repos/tb-ds-online/bicimad-recolector/actions/workflows/recoger.yml/dispatches` |
| Exportar | `20 4 * * *` | `https://api.github.com/repos/tb-ds-online/bicimad-recolector/actions/workflows/exportar.yml/dispatches` |

Los dos usan `POST`, el cuerpo `{"ref":"main"}` y estas cabeceras:

- `Authorization: Bearer <token>`: token *fine-grained* solo para este repo, con el permiso **Actions: Read and write**.
- `Accept: application/vnd.github+json`
- `X-GitHub-Api-Version: 2022-11-28`

Si el token caduca o se revoca, GitHub responde 401 y no se recoge nada: hay que generar otro y cambiarlo en los dos jobs. En Actions, estas ejecuciones aparecen con el evento `workflow_dispatch`.

## Tareas habituales

- **Exportar un día concreto:** Actions → Exportar día a Parquet → Run workflow, con la fecha en `AAAA-MM-DD`.
- **Cambiar la contraseña de Neon:** sustituir el secreto `DATABASE_URL` (Settings → Secrets and variables → Actions).
- **Revisar el consumo:** panel de Neon. Si se acerca al límite de cómputo del plan gratuito, se espacia el cron de `recoger.yml`.

## En local

```bash
uv sync
export DATABASE_URL="postgresql://..."
uv run recoger
uv run exportar 2026-12-19
```

Las pruebas que usan Postgres borran las tablas, así que necesitan una base local de usar y tirar, nunca la de Neon. Si `TEST_DATABASE_URL` coincide con `DATABASE_URL` o apunta a Neon, se saltan.

```bash
TEST_DATABASE_URL="postgresql://postgres@localhost:5432/pruebas" uv run pytest
```
