# bicimad-recolector

Recoge cada 15 minutos el estado de las estaciones de BiciMAD y lo guarda para el bloque de Machine Learning del curso de Data Science & IA de The Bridge.

**Datos: Powered by [EMT de Madrid](https://www.emtmadrid.es).** Fuente: feed GBFS público de BiciMAD, reutilizado según los [términos de uso de EMT](https://mobilitylabs.emtmadrid.es/sip/terms-of-use). Cada fichero de datos conserva la fecha de su extracción.

## Qué hace

| Paso | Cuándo | Qué hace |
|---|---|---|
| `recoger` | Cada 15 minutos (minutos 7, 22, 37 y 52) | Lee `station_status` y `station_information` y añade una fila por estación a Postgres |
| `exportar` | Cada día a las 04:20, hora de Madrid | Guarda el día anterior en `datos/lecturas/fecha=AAAA-MM-DD.parquet` y la tabla de estaciones en `datos/estaciones.parquet`. Borra de Postgres los días de más de 30 días que ya están en Parquet (unos 7,5 MB al día; el plan gratuito de Neon da 1 GB por proyecto) |

Los dos pasos los lanza GitHub Actions (`.github/workflows/`). Postgres está en [Neon](https://neon.com), en el plan gratuito.

## Tablas

**`estaciones`**: una fila por estación con su código, nombre, dirección, coordenadas y capacidad.

**`lecturas`**: una fila por estación y lectura.

| Columna | Origen en el feed |
|---|---|
| `momento` | `last_updated` de `station_status` (UTC) |
| `station_id` | `station_id` |
| `bicis` | `num_bikes_available` |
| `anclajes_libres` | `num_docks_available` |
| `bicis_averiadas` | `num_bikes_disabled` |
| `anclajes_averiados` | `num_docks_disabled` |
| `bicis_desbordadas` | `num_bikes_overflow` (aparcadas en la zona geovallada) |
| `capacidad` | `capacity` de `station_information` en ese momento |
| `en_servicio` | `status = 'IN_SERVICE'` |
| `alquila`, `devuelve` | `is_renting`, `is_returning` |
| `ultimo_reporte` | `last_reported` de la estación (UTC) |

El feed tiene datos raros a propósito de la realidad: estaciones fuera de servicio, capacidad 0, bicis desbordadas o un `ultimo_reporte` de hace semanas. No se limpian aquí: se limpian y se validan en el curso.

## Puesta en marcha

1. Crear un proyecto en Neon y copiar su cadena de conexión.
2. En el repositorio: **Settings → Secrets and variables → Actions → New repository secret**, con nombre `DATABASE_URL`.
3. En **Actions**, lanzar a mano «Recoger BiciMAD» con **Run workflow** y comprobar que el log termina con `lecturas nuevas de … estaciones`.

## En local

```bash
uv sync
export DATABASE_URL="postgresql://..."
uv run recoger
uv run exportar 2026-12-19
uv run pytest          # con TEST_DATABASE_URL también prueba contra Postgres
```

## Avisos

- GitHub puede retrasar o saltarse alguna ejecución programada en horas de mucha carga. Los huecos se ven en `momento` y se tratan en el curso.
- Si el repositorio pasa 60 días sin actividad, GitHub desactiva los workflows programados. El commit diario de `exportar` lo evita.
