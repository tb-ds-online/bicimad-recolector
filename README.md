# bicimad-recolector

Estado de las estaciones de BiciMAD cada 15 minutos, desde el 18 de diciembre de 2026.

**Datos: Powered by [EMT de Madrid](https://www.emtmadrid.es).** Salen del feed público de BiciMAD y se reutilizan según los [términos de uso de EMT](https://mobilitylabs.emtmadrid.es/sip/terms-of-use). Cada fichero lleva en el nombre el día que cubre.

## Ficheros

| Fichero | Contenido |
|---|---|
| `datos/lecturas/fecha=AAAA-MM-DD.parquet` | Todas las lecturas de un día, en hora de Madrid. Unas 65.000 filas: unas 680 estaciones por 96 lecturas |
| `datos/estaciones.parquet` | Una fila por estación: código, nombre, dirección, coordenadas y capacidad |

El fichero de un día aparece en el repositorio la madrugada siguiente.

```python
import pandas as pd

lecturas = pd.read_parquet("datos/lecturas")          # todos los días juntos
estaciones = pd.read_parquet("datos/estaciones.parquet")
```

## Columnas de `lecturas`

| Columna | Qué es |
|---|---|
| `momento` | Hora de la lectura, en UTC |
| `station_id` | Identificador de la estación; enlaza con `estaciones` |
| `bicis` | Bicis disponibles para alquilar |
| `anclajes_libres` | Anclajes libres para devolver una bici |
| `bicis_averiadas` | Bicis ancladas que no se pueden alquilar |
| `anclajes_averiados` | Anclajes que no funcionan |
| `bicis_desbordadas` | Bicis aparcadas en la zona de la estación, fuera de los anclajes |
| `capacidad` | Número de anclajes de la estación en ese momento |
| `en_servicio` | La estación funciona con normalidad |
| `alquila`, `devuelve` | Se puede sacar o dejar una bici |
| `ultimo_reporte` | Última vez que la estación envió datos, en UTC |

## Antes de analizar

Son datos reales y tienen los problemas de los datos reales:

- **Faltan lecturas.** Algunas ejecuciones programadas se retrasan o no llegan a lanzarse, así que entre dos `momento` seguidos puede haber más de 15 minutos.
- **Hay estaciones fuera de servicio** que siguen apareciendo, con `en_servicio = False`.
- **Hay estaciones con `capacidad` 0** o con más bicis que anclajes, por las bicis desbordadas.
- **`ultimo_reporte` puede ser de hace días o semanas.** En ese caso la lectura repite el último dato que se recibió de esa estación.
- **Las horas están en UTC.** Madrid va una hora por delante en invierno y dos en verano.
