import http.client
import io
import json
from datetime import UTC, datetime
from pathlib import Path

from recolector import feed
from recolector.feed import a_fecha, filas_estaciones, filas_lecturas

MUESTRA = json.loads((Path(__file__).parent / "datos" / "muestra_feed.json").read_text())
ESTADO, INFO = MUESTRA["status"], MUESTRA["information"]


def test_una_lectura_por_estacion():
    filas = filas_lecturas(ESTADO, INFO)
    assert len(filas) == len(ESTADO["data"]["stations"]) == 5
    assert {f["momento"] for f in filas} == {a_fecha(ESTADO["last_updated"])}


def test_campos_de_una_lectura():
    callao = next(f for f in filas_lecturas(ESTADO, INFO) if f["station_id"] == "1406")
    assert callao["bicis"] == 6
    assert callao["anclajes_libres"] == 21
    assert callao["capacidad"] == 47
    assert callao["en_servicio"] is True
    assert callao["ultimo_reporte"] == datetime.fromtimestamp(1797597635, tz=UTC)


def test_casos_raros_del_feed():
    filas = {f["station_id"]: f for f in filas_lecturas(ESTADO, INFO)}
    assert filas["1410"]["bicis"] == 0 and filas["1410"]["en_servicio"] is True   # vacía
    assert filas["1428"]["en_servicio"] is False                                    # fuera de servicio
    assert filas["1456"]["capacidad"] == 0                                          # capacidad 0


def test_estaciones():
    estaciones = {e["station_id"]: e for e in filas_estaciones(INFO)}
    assert estaciones["1406"]["nombre"] == "2 - Metro Callao"
    assert estaciones["1406"]["codigo"] == "2"
    assert estaciones["1407"]["direccion"] == "Plaza Conde Surchill, 4"   # sin espacio final


def test_reintenta_si_la_conexion_se_corta(monkeypatch):
    fallos = [http.client.IncompleteRead(b"{"), ConnectionResetError("cortada")]

    def urlopen_falso(peticion, timeout):
        if fallos:
            raise fallos.pop(0)
        return io.BytesIO(b'{"ok": true}')

    monkeypatch.setattr(feed.urllib.request, "urlopen", urlopen_falso)
    assert feed.descargar("station_status", espera=0) == {"ok": True}
    assert not fallos
