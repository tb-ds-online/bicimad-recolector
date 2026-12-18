"""Guarda una lectura del feed de BiciMAD en Postgres.

Uso: DATABASE_URL=postgresql://... uv run recoger
"""

import os
import sys
from pathlib import Path

import psycopg

from recolector.feed import descargar, filas_estaciones, filas_lecturas

ESQUEMA = Path(__file__).resolve().parents[2] / "sql" / "esquema.sql"

SQL_ESTACIONES = """
INSERT INTO estaciones (station_id, codigo, nombre, direccion, lat, lon,
                        capacidad, capacidad_geovallada, es_virtual)
VALUES (%(station_id)s, %(codigo)s, %(nombre)s, %(direccion)s, %(lat)s, %(lon)s,
        %(capacidad)s, %(capacidad_geovallada)s, %(es_virtual)s)
ON CONFLICT (station_id) DO UPDATE SET
    codigo = EXCLUDED.codigo, nombre = EXCLUDED.nombre, direccion = EXCLUDED.direccion,
    lat = EXCLUDED.lat, lon = EXCLUDED.lon, capacidad = EXCLUDED.capacidad,
    capacidad_geovallada = EXCLUDED.capacidad_geovallada, es_virtual = EXCLUDED.es_virtual,
    actualizada = now()
"""

SQL_LECTURAS = """
INSERT INTO lecturas (momento, station_id, bicis, anclajes_libres, bicis_averiadas,
                      anclajes_averiados, bicis_desbordadas, capacidad, en_servicio,
                      alquila, devuelve, ultimo_reporte)
VALUES (%(momento)s, %(station_id)s, %(bicis)s, %(anclajes_libres)s, %(bicis_averiadas)s,
        %(anclajes_averiados)s, %(bicis_desbordadas)s, %(capacidad)s, %(en_servicio)s,
        %(alquila)s, %(devuelve)s, %(ultimo_reporte)s)
ON CONFLICT (station_id, momento) DO NOTHING
"""


def guardar(conexion: psycopg.Connection, estado: dict, informacion: dict) -> int:
    """Escribe estaciones y lecturas en una sola transacción. Devuelve las lecturas nuevas."""
    # El esquema va en su propia transacción: CREATE INDEX IF NOT EXISTS bloquea la tabla
    # aunque el índice ya exista, y así no se cruza con la poda ni con otra recogida.
    conexion.execute(ESQUEMA.read_text())
    conexion.commit()
    with conexion.transaction(), conexion.cursor() as cur:
        cur.executemany(SQL_ESTACIONES, filas_estaciones(informacion))
        cur.executemany(SQL_LECTURAS, filas_lecturas(estado, informacion))
        return cur.rowcount  # filas insertadas; las repetidas no cuentan


def main() -> None:
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Falta la variable de entorno DATABASE_URL")
    estado = descargar("station_status")
    informacion = descargar("station_information")
    with psycopg.connect(url, connect_timeout=30) as conexion:
        nuevas = guardar(conexion, estado, informacion)
    print(f"{nuevas} lecturas nuevas de {len(estado['data']['stations'])} estaciones")
    if nuevas == 0:
        # El feed no ha cambiado desde la última lectura: que se vea en Actions.
        sys.exit("El feed devuelve la misma lectura que la ejecución anterior")


if __name__ == "__main__":
    main()
