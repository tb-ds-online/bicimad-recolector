-- Esquema del recolector de BiciMAD.
-- Se puede lanzar varias veces: no borra nada que ya exista.

CREATE TABLE IF NOT EXISTS estaciones (
    station_id            TEXT PRIMARY KEY,
    codigo                TEXT,              -- short_name del feed, el número que se ve en la estación
    nombre                TEXT,
    direccion             TEXT,
    lat                   DOUBLE PRECISION,
    lon                   DOUBLE PRECISION,
    capacidad             INTEGER,
    capacidad_geovallada  INTEGER,
    es_virtual            BOOLEAN,
    vista_por_primera_vez TIMESTAMPTZ NOT NULL DEFAULT now(),
    actualizada           TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Una fila por estación y lectura. La clave evita duplicados si una lectura se repite.
CREATE TABLE IF NOT EXISTS lecturas (
    momento            TIMESTAMPTZ NOT NULL,  -- last_updated del feed, en UTC
    station_id         TEXT        NOT NULL,
    bicis              SMALLINT,              -- num_bikes_available
    anclajes_libres    SMALLINT,              -- num_docks_available
    bicis_averiadas    SMALLINT,              -- num_bikes_disabled
    anclajes_averiados SMALLINT,              -- num_docks_disabled
    bicis_desbordadas  SMALLINT,              -- num_bikes_overflow (aparcadas en la zona geovallada)
    capacidad          SMALLINT,              -- capacity de station_information en ese momento
    en_servicio        BOOLEAN,               -- status = 'IN_SERVICE'
    alquila            BOOLEAN,               -- is_renting
    devuelve           BOOLEAN,               -- is_returning
    ultimo_reporte     TIMESTAMPTZ,           -- last_reported de la estación
    PRIMARY KEY (station_id, momento)
);

CREATE INDEX IF NOT EXISTS lecturas_momento_idx ON lecturas (momento);
