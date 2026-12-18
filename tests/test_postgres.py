"""Pruebas contra un Postgres real. Se saltan si no hay TEST_DATABASE_URL."""

import json
import os
from datetime import timedelta
from pathlib import Path

import pyarrow.parquet as pq
import pytest

psycopg = pytest.importorskip("psycopg")
URL = os.environ.get("TEST_DATABASE_URL")
# Estas pruebas borran las tablas. Nunca deben correr contra la base de producción.
ES_PRODUCCION = bool(URL) and (URL == os.environ.get("DATABASE_URL") or "neon.tech" in URL)
pytestmark = [
    pytest.mark.skipif(not URL, reason="sin TEST_DATABASE_URL"),
    pytest.mark.skipif(ES_PRODUCCION, reason="TEST_DATABASE_URL apunta a producción"),
]

from recolector import exportar  # noqa: E402
from recolector.feed import a_fecha  # noqa: E402
from recolector.recoger import guardar  # noqa: E402

MUESTRA = json.loads((Path(__file__).parent / "datos" / "muestra_feed.json").read_text())


@pytest.fixture
def conexion():
    with psycopg.connect(URL) as c:
        c.execute("DROP TABLE IF EXISTS lecturas, estaciones")
        c.commit()
        yield c


def test_guardar_es_idempotente(conexion):
    assert guardar(conexion, MUESTRA["status"], MUESTRA["information"]) == 5
    assert guardar(conexion, MUESTRA["status"], MUESTRA["information"]) == 0
    assert conexion.execute("SELECT count(*) FROM estaciones").fetchone()[0] == 5


def test_exportar_y_podar(conexion, tmp_path, monkeypatch):
    monkeypatch.setattr(exportar, "CARPETA", tmp_path)
    guardar(conexion, MUESTRA["status"], MUESTRA["information"])
    dia = a_fecha(MUESTRA["status"]["last_updated"]).astimezone(exportar.MADRID).date()

    assert exportar.exportar_dia(conexion, dia) == 5
    tabla = pq.read_table(exportar.ruta_dia(dia))
    assert tabla.num_rows == 5 and tabla.schema == exportar.ESQUEMA_LECTURAS
    assert exportar.exportar_estaciones(conexion) == 5
    estaciones = pq.read_table(tmp_path / "estaciones.parquet")
    assert estaciones.schema == exportar.ESQUEMA_ESTACIONES   # UTC aunque la sesión use otra zona

    # Con el Parquet ya escrito, la poda borra ese día cuando queda fuera de la ventana.
    hoy = dia + timedelta(days=exportar.DIAS_EN_POSTGRES + 1)
    assert exportar.podar(conexion, hoy) == 5
    assert conexion.execute("SELECT count(*) FROM lecturas").fetchone()[0] == 0
