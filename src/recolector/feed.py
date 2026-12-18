"""Lectura y transformación del feed GBFS de BiciMAD."""

import http.client
import json
import time
import urllib.request
from datetime import UTC, datetime

URL_BASE = "https://madrid.publicbikesystem.net/customer/gbfs/v2/es/"
AGENTE = "bicimad-recolector (Iván Cordero; +https://github.com/tb-ds-online/bicimad-recolector)"


def descargar(feed: str, intentos: int = 3, espera: float = 10.0) -> dict:
    """Descarga un feed (station_status, station_information...) y lo devuelve como dict.

    Reintenta si el servidor falla o tarda: el feed se actualiza cada pocos segundos
    y un fallo puntual no debe perder la lectura.
    """
    peticion = urllib.request.Request(URL_BASE + feed, headers={"User-Agent": AGENTE})
    for intento in range(1, intentos + 1):
        try:
            with urllib.request.urlopen(peticion, timeout=30) as respuesta:
                return json.load(respuesta)
        # OSError cubre URLError, los timeouts y las conexiones cortadas; HTTPException,
        # las respuestas incompletas; ValueError, un cuerpo que no es JSON.
        except (OSError, http.client.HTTPException, ValueError):
            if intento == intentos:
                raise
            time.sleep(espera * intento)
    raise RuntimeError("no se alcanza nunca")


def a_fecha(segundos: int | None) -> datetime | None:
    """Convierte un timestamp Unix del feed en una fecha con zona UTC."""
    if segundos is None:
        return None
    return datetime.fromtimestamp(segundos, tz=UTC)


def filas_estaciones(informacion: dict) -> list[dict]:
    """Una fila por estación a partir de station_information."""
    return [
        {
            "station_id": e["station_id"],
            "codigo": e.get("short_name"),
            "nombre": e.get("name"),
            "direccion": (e.get("address") or "").strip() or None,
            "lat": e.get("lat"),
            "lon": e.get("lon"),
            "capacidad": e.get("capacity"),
            "capacidad_geovallada": e.get("geofenced_capacity"),
            "es_virtual": e.get("is_virtual_station"),
        }
        for e in informacion["data"]["stations"]
    ]


def filas_lecturas(estado: dict, informacion: dict) -> list[dict]:
    """Una fila por estación a partir de station_status, con la capacidad del momento."""
    momento = a_fecha(estado["last_updated"])
    capacidades = {e["station_id"]: e.get("capacity") for e in informacion["data"]["stations"]}
    return [
        {
            "momento": momento,
            "station_id": s["station_id"],
            "bicis": s.get("num_bikes_available"),
            "anclajes_libres": s.get("num_docks_available"),
            "bicis_averiadas": s.get("num_bikes_disabled"),
            "anclajes_averiados": s.get("num_docks_disabled"),
            "bicis_desbordadas": s.get("num_bikes_overflow"),
            "capacidad": capacidades.get(s["station_id"]),
            "en_servicio": s.get("status") == "IN_SERVICE",
            "alquila": s.get("is_renting"),
            "devuelve": s.get("is_returning"),
            "ultimo_reporte": a_fecha(s.get("last_reported")),
        }
        for s in estado["data"]["stations"]
    ]
