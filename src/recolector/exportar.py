"""Exporta un día de lecturas a Parquet y libera espacio en Postgres.

Uso: DATABASE_URL=postgresql://... uv run exportar [AAAA-MM-DD]
Sin fecha, exporta el día de ayer en hora de Madrid.

Cada día va a datos/lecturas/fecha=AAAA-MM-DD.parquet y la tabla de estaciones
a datos/estaciones.parquet. Las lecturas con más de DIAS_EN_POSTGRES días solo
se borran de Postgres si su Parquet ya existe.
"""

import os
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg
import pyarrow as pa
import pyarrow.parquet as pq

MADRID = ZoneInfo("Europe/Madrid")
RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "datos"
DIAS_EN_POSTGRES = int(os.environ.get("DIAS_EN_POSTGRES", "30"))

ESQUEMA_LECTURAS = pa.schema([
    ("momento", pa.timestamp("us", tz="UTC")),
    ("station_id", pa.string()),
    ("bicis", pa.int16()),
    ("anclajes_libres", pa.int16()),
    ("bicis_averiadas", pa.int16()),
    ("anclajes_averiados", pa.int16()),
    ("bicis_desbordadas", pa.int16()),
    ("capacidad", pa.int16()),
    ("en_servicio", pa.bool_()),
    ("alquila", pa.bool_()),
    ("devuelve", pa.bool_()),
    ("ultimo_reporte", pa.timestamp("us", tz="UTC")),
])


ESQUEMA_ESTACIONES = pa.schema([
    ("station_id", pa.string()),
    ("codigo", pa.string()),
    ("nombre", pa.string()),
    ("direccion", pa.string()),
    ("lat", pa.float64()),
    ("lon", pa.float64()),
    ("capacidad", pa.int32()),
    ("capacidad_geovallada", pa.int32()),
    ("es_virtual", pa.bool_()),
    ("vista_por_primera_vez", pa.timestamp("us", tz="UTC")),
    ("actualizada", pa.timestamp("us", tz="UTC")),
])


def ruta_dia(dia: date) -> Path:
    return CARPETA / "lecturas" / f"fecha={dia.isoformat()}.parquet"


def limites(dia: date) -> tuple[datetime, datetime]:
    """Inicio y fin del día en hora de Madrid (cubre los cambios de hora)."""
    inicio = datetime.combine(dia, time.min, tzinfo=MADRID)
    fin = datetime.combine(dia + timedelta(days=1), time.min, tzinfo=MADRID)
    return inicio, fin


def exportar_dia(conexion: psycopg.Connection, dia: date) -> int:
    inicio, fin = limites(dia)
    columnas = ", ".join(ESQUEMA_LECTURAS.names)
    with conexion.cursor() as cur:
        filas = cur.execute(
            f"SELECT {columnas} FROM lecturas WHERE momento >= %s AND momento < %s "
            "ORDER BY momento, station_id",
            (inicio, fin),
        ).fetchall()
    if not filas:
        return 0
    tabla = pa.Table.from_pylist(
        [dict(zip(ESQUEMA_LECTURAS.names, f)) for f in filas], schema=ESQUEMA_LECTURAS
    )
    destino = ruta_dia(dia)
    destino.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(tabla, destino, compression="zstd")
    return len(filas)


def exportar_estaciones(conexion: psycopg.Connection) -> int:
    """Guarda la tabla de estaciones con un esquema fijo. Si está vacía, no toca el fichero."""
    columnas = ", ".join(ESQUEMA_ESTACIONES.names)
    with conexion.cursor() as cur:
        filas = cur.execute(f"SELECT {columnas} FROM estaciones ORDER BY station_id").fetchall()
    if not filas:
        return 0
    tabla = pa.Table.from_pylist(
        [dict(zip(ESQUEMA_ESTACIONES.names, f)) for f in filas], schema=ESQUEMA_ESTACIONES
    )
    CARPETA.mkdir(parents=True, exist_ok=True)
    pq.write_table(tabla, CARPETA / "estaciones.parquet", compression="zstd")
    return len(filas)


def podar(conexion: psycopg.Connection, hoy: date) -> int:
    """Borra de Postgres los días antiguos que ya están completos en Parquet.

    Un día solo se borra si su Parquet existe y tiene al menos tantas filas como
    quedan de ese día en Postgres. Si el fichero se exportó antes de que llegaran
    todas las lecturas, el día se conserva hasta que se vuelva a exportar.
    """
    borradas = 0
    limite = hoy - timedelta(days=DIAS_EN_POSTGRES)
    with conexion.transaction(), conexion.cursor() as cur:
        dias = cur.execute(
            "SELECT (momento AT TIME ZONE 'Europe/Madrid')::date AS dia, count(*) "
            "FROM lecturas WHERE momento < %s GROUP BY dia",
            (limites(limite)[0],),
        ).fetchall()
        for dia, filas_postgres in dias:
            ruta = ruta_dia(dia)
            if not ruta.exists() or pq.read_metadata(ruta).num_rows < filas_postgres:
                continue
            inicio, fin = limites(dia)
            cur.execute("DELETE FROM lecturas WHERE momento >= %s AND momento < %s",
                        (inicio, fin))
            borradas += cur.rowcount
    return borradas



def main() -> None:
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Falta la variable de entorno DATABASE_URL")

    hoy = datetime.now(MADRID).date()
    solo_podar = sys.argv[1:] == ["--podar"]

    if solo_podar:
        with psycopg.connect(url, connect_timeout=30) as conexion:
            b = podar(conexion, hoy)
        print(f"{b} filas antiguas borradas de Postgres")
        return

    dia = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else hoy - timedelta(days=1)

    with psycopg.connect(url, connect_timeout=30) as conexion:
        n = exportar_dia(conexion, dia)
        e = exportar_estaciones(conexion)

    print(f"{dia}: {n} lecturas exportadas, {e} estaciones")

if __name__ == "__main__":
    main()
