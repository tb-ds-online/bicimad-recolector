# Mantenimiento

Notas para el equipo docente.

## Cómo funciona

| Workflow | Cuándo | Qué hace |
|---|---|---|
| Recoger BiciMAD (`recoger.yml`) | Minutos 7, 22, 37 y 52 de cada hora | Lee `station_status` y `station_information` del feed GBFS y guarda una fila por estación en Postgres (Neon) |
| Exportar día a Parquet (`exportar.yml`) | 04:20 en Madrid en invierno, 05:20 en verano | Exporta el día anterior a `datos/lecturas/`, actualiza `datos/estaciones.parquet` y borra de Postgres los días de más de 30 días que ya están en Parquet |

- Feed: `https://madrid.publicbikesystem.net/customer/gbfs/v2/es/` (GBFS 2.3, sin clave).
- Postgres: proyecto `bicimad` en Neon, plan gratuito. Un día ocupa unos 7,5 MB; el plan da 1 GB por proyecto.
- La conexión está en el secreto `DATABASE_URL` del repositorio, con la cadena directa de Neon (sin `-pooler`).
- Los commits diarios los firma `github-actions[bot]`. También evitan que GitHub desactive los workflows tras 60 días sin actividad.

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
