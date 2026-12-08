"""Esquema SQL del catálogo, migraciones y configuración común de las conexiones SQLite.

Contiene:
    - MIGRATIONS: scripts SQL ordenados; cada uno lleva el catálogo de la versión
      N-1 a la N (el primero crea el esquema inicial completo).
    - SCHEMA_VERSION: versión actual del esquema (= número de migraciones). Se
      guarda dentro de cada catálogo en 'PRAGMA user_version'.
    - APPLICATION_ID: marca de los catálogos de esta aplicación ('PRAGMA application_id').
    - apply_migrations(): aplica a un catálogo las migraciones que le falten.
    - configure_connection(): PRAGMAs que hay que aplicar en cada conexión nueva.

Cómo añadir un campo (o una tabla) que se nos haya olvidado:
    1. Añadir UNA migración nueva AL FINAL de MIGRATIONS. Nunca editar las
       anteriores: los catálogos ya creados las aplicaron tal cual.
    2. SCHEMA_VERSION sube sola; no hay que tocarla.
    3. Si el campo se extrae del propio archivo, subir la versión del extractor
       del escáner: el reescaneo solo procesará las filas con 'scan_version'
       menor, rellenando únicamente lo nuevo.
    Limitaciones de 'ALTER TABLE ... ADD COLUMN' en SQLite: una columna NOT NULL
    necesita un DEFAULT constante, y no admite DEFAULT CURRENT_TIMESTAMP (para
    columnas de fecha nuevas: dejarlas NULL y rellenarlas con el reescaneo).
    Para cambiar una columna o una restricción hay que rehacer la tabla (crear otra,
    copiar, borrar la vieja y renombrar la nueva; después, sus índices y disparadores):
    'apply_migrations' desactiva las claves foráneas mientras migra, para que borrar la
    vieja no borre en cascada lo que cuelga de ella, y deshace la migración si deja
    referencias rotas (AUD 2.3). Por lo mismo, un DELETE de una migración no borra en
    cascada: los hijos se borran a mano.

Los datos específicos de cada tipo (EXIF de una foto, códec de un vídeo, álbum
de una canción...) van en tablas 1:1 con 'media_items' (photo_details,
video_details, audio_details...), no en la tabla general. Las que falten se
añadirán como migraciones nuevas, una por una.

2.9.0 Migración 9: las obras del módulo Vídeo (VID 2.1): tablas 'video_works' (la ficha),
      'video_genres', 'video_work_genres', 'video_people' y 'video_credits', y columnas nuevas
      en 'video_details' (la obra de cada archivo y, si es un episodio, una parte o una
      versión, cuál), vacías hasta VID 2.2.
2.8.0 Migración 8: los datos técnicos de los vídeos (VID 1.1): columnas nuevas en
      'video_details' (contenedor, profundidad de color, HDR y tasas de bits) y la tabla
      'video_tracks', con las pistas de audio y de subtítulos.
2.7.1 'apply_migrations', con las claves foráneas desactivadas mientras migra y su
      comprobación antes de confirmar cada migración (AUD 2.3): rehacer una tabla ya no
      borraría en cascada lo que cuelga de ella.
2.7.0 Migración 7: tabla 'audio_details', los datos propios de las canciones (campos,
      datos técnicos y carátula; docs/MOD_MUSICA.md §3.2, MUS 1.2), vacía hasta MUS 1.3.
2.6.0 Migración 6: tabla 'folders', las carpetas del catálogo (también las que no tienen
      archivos que se catalogan; CAT 5), rellenada con las de los archivos que ya había.
2.5.0 Migración 5: tabla 'file_operations', el registro de las operaciones con archivos
      (renombrar y mover; docs/PENDIENTE.md, CAT 4).
2.4.0 Migración 4: 'track_details.overview' (contorno simplificado de cada track, para el
      mapa).
2.3.0 Migración 3: 'gps_direction' pasa de 'photo_details' a 'media_items' (dato de
      ubicación, junto a la latitud, la longitud y la altitud; se podrá editar).
2.2.0 Función SQL 'arca_file_title' (título propio de un archivo), registrada en cada
      conexión por 'configure_connection'.
2.1.0 Migración 2: 'media_items.metadata_edit_pending' (metadatos descriptivos editados
      pendientes de escribir, un bit por campo) y su índice parcial.
2.0.0 Esquema consolidado: las 17 migraciones de la fase de pruebas pasan a ser una sola
      (v1), con cada columna en su sitio lógico. 'APPLICATION_ID' marca los catálogos de
      la aplicación; los anteriores no se migran (los rechaza 'open_catalog').
1.17.1 La función SQL de texto sin mayúsculas ni acentos pasa a llamarse 'arca_fold'
       (antes 'emc_fold'). Se registra en cada conexión: no está guardada en el catálogo.
1.17.0 Migración 17: 'keywords.last_used_at' (palabras recientes del inspector).
1.13.0 Migración 13: objetivo en 'video_details' ('lens_model', 'focal_length_35mm', 'f_number').
1.12.0 Migración 12: tabla 'video_details' (cámara, software, códec, fotogramas por segundo).
1.11.0 Migración 11: 'media_items.library_manual' (biblioteca corregida a mano).
1.10.0 Migración 10: bibliotecas ('media_items.library') y tipo de contenido de las
       carpetas ('folder_libraries').
1.9.0 Migración 9: columna 'media_items.in_quick_selection' (selección rápida).
1.8.0 'configure_connection' registra la función SQL 'emc_fold' (texto sin mayúsculas ni
      acentos, para las reglas de las colecciones inteligentes) y se añade 'fold_text'.
1.7.0 Migración 8: colecciones del usuario ('collections' y 'collection_items').
1.6.0 Migración 7: tabla 'track_details' (tracks GPS: distancia, desnivel, fechas...).

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.catalog_schema
"""

__version__ = "2.9.0"
__all__ = [
    "APPLICATION_ID",
    "BUSY_TIMEOUT_SECONDS",
    "FILE_TITLE_SQL_FUNCTION",
    "FOLD_SQL_FUNCTION",
    "MIGRATIONS",
    "SCHEMA_VERSION",
    "SchemaVersionError",
    "apply_migrations",
    "configure_connection",
    "fold_text",
]

# Librerías estándar
import sqlite3
import unicodedata
from collections import Counter

# Módulos del proyecto
from core.userdata.editable_fields import file_title

# Segundos que una conexión espera si otra tiene la base de datos bloqueada
# (en modo WAL solo puede escribir una conexión a la vez; las demás esperan).
BUSY_TIMEOUT_SECONDS: float = 20.0


class SchemaVersionError(RuntimeError):
    """El catálogo fue creado por una versión MÁS NUEVA de la aplicación.

    Esta versión del programa no conoce su esquema, así que no debe abrirlo ni
    modificarlo (podría corromper datos). Hay que actualizar la aplicación.
    """


# =============================================================================
# Migración 1: esquema inicial
# =============================================================================
# Consolidado el 05/11/2026: reúne las 17 migraciones de la fase de pruebas (cada
# columna, en su sitio lógico). Los catálogos anteriores no se migran: se rechazan al
# abrirlos (no llevan 'APPLICATION_ID'; ver 'catalog_opener.py') y se crean de nuevo.
#
# Convenciones del esquema:
#   - Fechas de registro: texto UTC 'YYYY-MM-DD HH:MM:SS' (formato de CURRENT_TIMESTAMP).
#     Excepciones: 'file_mtime_ns' (entero, nanosegundos, igual que os.stat) y
#     'content_created_at' (hora LOCAL del contenido, sin zona horaria: el EXIF
#     tampoco la trae; el desfase, si se conoce, va en 'timezone_offset').
#   - Booleanos: INTEGER 0/1.
#   - 'relative_path' siempre con '/' como separador (también en Windows), para
#     que el catálogo sea portable entre sistemas.
#   - Valores como media_type, library o color_label NO llevan CHECK en SQL: se validan
#     en Python, así añadir un tipo o un color nuevo no obliga a reconstruir la tabla.
#   - Los datos propios de cada tipo (EXIF de una foto, códec de un vídeo...) van en
#     tablas 1:1 con 'media_items' (photo_details, video_details, track_details...),
#     con la misma clave ('media_id') y ON DELETE CASCADE.
#
# Propietario de cada columna de 'media_items' (clave para los reescaneos; tabla
# completa en docs/MODELO_DE_DATOS.md):
#   - BLOQUE A (archivo en disco) y BLOQUE B (metadatos extraídos): los escribe
#     el escáner y un reescaneo puede sobrescribirlos.
#   - BLOQUE C (datos del usuario): el escáner NUNCA los toca. El INSERT ... ON
#     CONFLICT DO UPDATE del escáner debe nombrar solo columnas de los bloques A y B.
#   - BLOQUE D (caché y control interno): los gestionan el generador de miniaturas,
#     el escáner y el trabajo de escritura de los datos del usuario.
#   - BLOQUE E (marcas de trabajo): solo viven en el catálogo.
_MIGRATION_001_INITIAL_SCHEMA = """
-- =============================================================================
-- 1. Ubicaciones, elementos y errores
-- =============================================================================

-- Carpetas raíz / bibliotecas. Si cambia la letra de unidad o el punto de montaje,
-- solo hay que actualizar 'absolute_path' aquí: los elementos guardan rutas relativas
-- a esta carpeta.
CREATE TABLE storage_locations (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    name                TEXT NOT NULL,
    absolute_path       TEXT NOT NULL UNIQUE,
    default_media_type  TEXT,                 -- valor de MediaType
    is_online           INTEGER NOT NULL DEFAULT 1 CHECK(is_online IN (0, 1)),
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Tabla general: solo datos comunes a cualquier tipo de archivo.
CREATE TABLE media_items (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    storage_location_id     INTEGER NOT NULL,

    -- ===== BLOQUE A · Archivo en disco (el escáner lo actualiza siempre) =====
    relative_path           TEXT NOT NULL,    -- relativa a storage_locations.absolute_path
    file_name               TEXT NOT NULL,    -- con extensión (p. ej. DSC01234.JPG)
    file_extension          TEXT,             -- normalizada: minúsculas y sin punto (jpg, mp4, epub...)
    media_type              TEXT NOT NULL,    -- valor de MediaType (validado en Python)
    mime_type               TEXT NOT NULL,
    file_size               INTEGER NOT NULL, -- bytes
    file_mtime_ns           INTEGER NOT NULL, -- st_mtime_ns; junto con file_size detecta que el archivo cambió
    file_created_at         TEXT,             -- creación según el sistema (último recurso para ordenar)
    hash_partial            TEXT,             -- hash rápido (primeros y últimos KB); NULL hasta calcularlo
    hash_full               TEXT,             -- hash completo; NULL hasta calcularlo (es lento)
    hash_verified_at        TEXT,             -- cuándo se calculó/verificó hash_full (control de bit rot)
    is_missing              INTEGER NOT NULL DEFAULT 0 CHECK(is_missing IN (0, 1)),  -- 1 si el archivo ya no existe
    -- Fecha de modificación del sidecar .xmp cuando se leyó (la más reciente si hay dos;
    -- NULL = sin sidecar). Si otro programa (Lightroom) cambia el sidecar de un RAW, el
    -- RAW no cambia: así el escáner se entera y vuelve a leer los metadatos.
    sidecar_mtime_ns        INTEGER,

    -- ===== BLOQUE B · Metadatos extraídos del archivo (un reescaneo puede sobrescribirlos) =====
    title                   TEXT NOT NULL,    -- por defecto, el nombre sin extensión
    creator                 TEXT,             -- autor, artista, fotógrafo, director...
    description             TEXT,             -- sinopsis, pie de foto... (las notas propias van en user_notes)
    language                TEXT,             -- código BCP 47 (es, en-US...)
    copyright               TEXT,
    intellectual_genre      TEXT,             -- género intelectual (IPTC)
    scene                   TEXT,             -- escena (códigos IPTC)
    has_xmp_sidecar         INTEGER NOT NULL DEFAULT 0
        CHECK(has_xmp_sidecar IN (0, 1)),     -- 1 si hay un archivo .xmp junto al original

    -- Línea de tiempo
    content_created_at      TEXT,             -- 'YYYY-MM-DD HH:MM:SS' hora local; si solo se conoce el año o el mes se completa con 01/00
    content_date_precision  TEXT CHECK(content_date_precision IN ('year', 'month', 'day', 'second')),
    content_date_source     TEXT,             -- de dónde salió la fecha: 'exif', 'id3', 'epub', 'filename', 'file_mtime'...
    timezone_offset         TEXT,             -- ISO 8601, p. ej. '+02:00'
    iptc_created_at         TEXT,             -- "Fecha de creación" de IPTC/XMP

    -- Métricas (se guardan aquí para no hacer JOIN al pintar el grid)
    width                   INTEGER,          -- píxeles, YA rotados según 'orientation' (proporción real de la miniatura)
    height                  INTEGER,
    orientation             INTEGER NOT NULL DEFAULT 1 CHECK(orientation BETWEEN 1 AND 8),  -- código EXIF: 1 normal, 3 = 180°, 6 = 90° horario, 8 = 270° horario
    duration                REAL,             -- segundos (vídeo/audio/audiolibros)
    page_count              INTEGER,          -- ebooks y PDFs

    -- Geolocalización (los nombres, como los escriben Lightroom y otros programas en XMP/IPTC)
    latitude                REAL CHECK(latitude  BETWEEN  -90 AND  90),
    longitude               REAL CHECK(longitude BETWEEN -180 AND 180),
    altitude                REAL,             -- metros sobre el nivel del mar
    country_code            TEXT,             -- ISO 3166-1 alfa-2 (ES, FR...) para filtrar por lugar
    country                 TEXT,             -- nombre del país
    region                  TEXT,
    city                    TEXT,
    sublocation             TEXT,             -- ubicación secundaria (calle, paraje...)
    location_name           TEXT,             -- texto legible para mostrar

    -- ===== Biblioteca: qué módulo gestiona el elemento =====
    -- 'image', 'video', 'audio', 'ebook', 'tracks'; NULL = sin clasificar. Es distinta de
    -- 'media_type' (tipo técnico): un vídeo del móvil es de 'image'; una película, de
    -- 'video'. La escribe el escáner ('add_folder') según el tipo de contenido de la
    -- carpeta (ver core/catalog/libraries.py), salvo que el usuario la haya elegido a mano.
    library                 TEXT,
    -- 1 = biblioteca elegida a mano (menú "Biblioteca" de la cuadrícula): ni el escáner
    -- ('save_candidates') ni la detección automática la cambian; "Detectar
    -- automáticamente" la vuelve a 0. Vive SOLO en el catálogo (decisión del 29/10/2026:
    -- si hiciera falta que sobreviva a recrearlo, iría en el '.arca.json').
    library_manual          INTEGER NOT NULL DEFAULT 0 CHECK(library_manual IN (0, 1)),

    -- ===== BLOQUE C · Datos del usuario (el escáner NUNCA los toca) =====
    rating                  INTEGER NOT NULL DEFAULT 0 CHECK(rating BETWEEN 0 AND 5),
    flag                    INTEGER NOT NULL DEFAULT 0 CHECK(flag IN (-1, 0, 1)),  -- -1 rechazado, 0 sin marca, 1 aceptado
    color_label             TEXT,             -- etiqueta de color (NULL = sin etiqueta; validado en Python)
    is_favorite             INTEGER NOT NULL DEFAULT 0 CHECK(is_favorite IN (0, 1)),
    is_archived             INTEGER NOT NULL DEFAULT 0 CHECK(is_archived IN (0, 1)),
    user_notes              TEXT,             -- notas propias del usuario (distintas de 'description')
    play_count              INTEGER NOT NULL DEFAULT 0,
    last_played_at          TEXT,

    -- ===== BLOQUE D · Caché y control interno =====
    -- Miniaturas. La ruta NO se guarda: se calcula a partir del id (carpeta
    -- cache/<media_type>/...). Un archivo está "pendiente" si thumbnail_status = 0, si
    -- su thumbnail_version es menor que la actual o si thumbnail_mtime_ns no coincide
    -- con file_mtime_ns (ver core/thumbnails/job.py).
    thumbnail_status        INTEGER NOT NULL DEFAULT 0 CHECK(thumbnail_status IN (0, 1, 2)),  -- 0 pendiente, 1 lista, 2 error
    thumbnail_mtime_ns      INTEGER,          -- file_mtime_ns del archivo cuando se generó (si cambia, hay que regenerarla)
    -- Versión del motor que generó los archivos (THUMBNAIL_VERSION de
    -- core/thumbnails/generator.py; 0 = nunca): al subir la constante, se regeneran
    thumbnail_version       INTEGER NOT NULL DEFAULT 0,
    -- Origen que entregó la imagen de partida ('pillow', 'heif', 'raw_preview:PreviewImage'...):
    -- para diagnosticar y, más adelante, regenerar solo lo que salió de un origen mejorable
    thumbnail_source        TEXT,
    scan_version            INTEGER NOT NULL DEFAULT 0,  -- versión del extractor que rellenó esta fila (0 = nunca)
    last_scanned_at         TEXT,
    -- Datos del usuario aún no escritos en su destino (XMP, sidecar o '.arca.json'; ver
    -- core/userdata/), UN BIT POR CAMPO: 1 = rating, 2 = flag, 4 = color_label (0 = nada
    -- pendiente). Lo pone 'update_user_field' (solo el bit del campo que cambia) y lo
    -- quita el trabajo de escritura (core/userdata/sync.py) cuando el destino ya tiene ese
    -- valor. Mientras un bit está puesto, lo que se lea de los archivos NO pisa ESE campo
    -- (el cambio del usuario es más nuevo), pero sí los demás; y al escribir solo se tocan
    -- los campos pendientes (no se borra, p. ej., una valoración puesta en Lightroom
    -- porque en la aplicación se haya cambiado el color).
    user_data_pending       INTEGER NOT NULL DEFAULT 0 CHECK(user_data_pending BETWEEN 0 AND 7),
    -- 1 = las palabras clave del catálogo aún no están en el archivo (XMP o '.arca.json'):
    -- hasta escribirlas, lo que se lea del archivo no las pisa (core/userdata/sync.py).
    -- Va aparte de 'user_data_pending' porque las palabras se escriben siempre todas juntas.
    keywords_pending        INTEGER NOT NULL DEFAULT 0 CHECK(keywords_pending IN (0, 1)),
    added_at                TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at              TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- ===== BLOQUE E · Marcas de trabajo (solo en el catálogo) =====
    -- 1 = en la "Selección rápida" (la "Colección rápida" de Lightroom): el círculo de la
    -- esquina de la tarjeta. No se escribe en los archivos (no tiene bit en
    -- 'user_data_pending'). Es una columna, y no una colección más, porque la cuadrícula
    -- la necesita en cada tarjeta: así viene en la misma consulta, sin JOIN.
    in_quick_selection      INTEGER NOT NULL DEFAULT 0 CHECK(in_quick_selection IN (0, 1)),

    FOREIGN KEY (storage_location_id) REFERENCES storage_locations(id) ON DELETE CASCADE,
    -- Este UNIQUE ya crea un índice por (storage_location_id, relative_path),
    -- por eso no hace falta otro índice solo por storage_location_id.
    UNIQUE (storage_location_id, relative_path)
);

-- Índices para filtrar y ordenar rápido en la interfaz. Más índices = ingesta más
-- lenta: se añadirán (con una migración) cuando se midan consultas lentas.
--    Filtrar por tipo y ordenar por título (la consulta más habitual del grid)
CREATE INDEX idx_media_type_title ON media_items(media_type, title COLLATE NOCASE);
--    Filtrar por tipo y ordenar por fecha del contenido
CREATE INDEX idx_media_type_content_date ON media_items(media_type, content_created_at);
--    Filtrar por biblioteca y ordenar por fecha de captura (la línea de tiempo de los módulos)
CREATE INDEX idx_media_library_date ON media_items(library, content_created_at);
--    Detectar duplicados: primero candidatos por hash rápido + tamaño, luego hash completo
CREATE INDEX idx_media_partial_hash ON media_items(hash_partial, file_size) WHERE hash_partial IS NOT NULL;
CREATE INDEX idx_media_full_hash ON media_items(hash_full) WHERE hash_full IS NOT NULL;
--    Índices PARCIALES: solo contienen las pocas filas marcadas, así que ocupan muy poco
--    y contar o listar esas filas no recorre todo el catálogo
CREATE INDEX idx_media_favorite ON media_items(is_favorite) WHERE is_favorite = 1;
CREATE INDEX idx_media_user_data_pending ON media_items(id) WHERE user_data_pending <> 0;
CREATE INDEX idx_media_keywords_pending ON media_items(id) WHERE keywords_pending <> 0;
CREATE INDEX idx_media_items_quick_selection ON media_items(id) WHERE in_quick_selection = 1;

-- Actualiza 'updated_at' automáticamente en cada modificación.
-- (SQLite no ejecuta triggers de forma recursiva por defecto, así que este UPDATE
-- interno no vuelve a disparar el trigger.)
CREATE TRIGGER trg_media_items_updated_at
AFTER UPDATE ON media_items
FOR EACH ROW
BEGIN
    UPDATE media_items SET updated_at = CURRENT_TIMESTAMP WHERE id = OLD.id;
END;

-- Archivos que no se pudieron leer (no llegan a 'media_items'). Una fila por archivo y
-- fase: si se vuelve a escanear y falla otra vez se actualiza la fila existente; si por
-- fin funciona, el escáner la borra.
CREATE TABLE scan_errors (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    storage_location_id  INTEGER NOT NULL,
    relative_path        TEXT NOT NULL,
    stage                TEXT NOT NULL,       -- fase que falló: 'metadata', 'thumbnail'...
    message              TEXT NOT NULL,
    occurred_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (storage_location_id) REFERENCES storage_locations(id) ON DELETE CASCADE,
    UNIQUE (storage_location_id, relative_path, stage)
);

-- Qué contiene cada carpeta según el usuario ("¿Qué contiene esta carpeta?" al
-- añadirla): 'auto' o una biblioteca. Vale para la carpeta y sus subcarpetas (manda la
-- declaración más profunda); sin fila = 'auto'. Se borra con su ubicación.
CREATE TABLE folder_libraries (
    storage_location_id  INTEGER NOT NULL,
    folder               TEXT NOT NULL,       -- relativa a la ubicación, con '/' ('' = su raíz)
    content              TEXT NOT NULL,       -- 'auto' o una biblioteca (validado en Python)
    updated_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (storage_location_id, folder),
    FOREIGN KEY (storage_location_id) REFERENCES storage_locations(id) ON DELETE CASCADE
) WITHOUT ROWID;

-- =============================================================================
-- 2. Detalles por tipo (1:1 con 'media_items')
-- =============================================================================

-- Fotos (EXIF y campos de los paneles "EXIF" y "Ubicación" de Lightroom). Las rellena
-- la lista de campos de imagen (core/metadata/image/fields.py).
CREATE TABLE photo_details (
    media_id            INTEGER PRIMARY KEY,
    camera_make         TEXT,               -- fabricante ('Canon')
    camera_model        TEXT,               -- modelo ('Canon EOS R5')
    body_serial_number  TEXT,
    lens_model          TEXT,
    focal_length_mm     REAL,
    focal_length_35mm   REAL,               -- equivalente en formato de 35 mm
    f_number            REAL,               -- apertura (2.8)
    exposure_time_s     REAL,               -- segundos (1/250 = 0.004)
    iso                 INTEGER,
    exposure_bias_ev    REAL,               -- compensación de exposición
    brightness_value    REAL,               -- valor de brillo (APEX)
    exposure_program    INTEGER,            -- código EXIF: 2 = normal...
    metering_mode       INTEGER,            -- código EXIF: 5 = matricial...
    flash_fired         INTEGER CHECK(flash_fired IN (0, 1)),  -- NULL = no consta
    flash_code          INTEGER,            -- código EXIF completo del flash
    software            TEXT,
    user_comment        TEXT,
    gps_direction       REAL,               -- grados 0-360 (hacia dónde apunta)
    digitized_at        TEXT,               -- EXIF "fecha y hora digitalizadas"
    exif_modified_at    TEXT,               -- EXIF "fecha y hora" (modificación)
    -- «Dimensiones actuales» de Lightroom: se calculan al leer la foto a partir de los
    -- ajustes de revelado del XMP ('crs:Crop*', ver core/metadata/image/rules.py). Ya
    -- giradas, como 'width' y 'height' de 'media_items'. NULL = sin recorte (o recorte ya
    -- aplicado a los píxeles).
    crop_width          INTEGER,            -- ancho del recorte (px)
    crop_height         INTEGER,            -- alto del recorte (px)

    FOREIGN KEY (media_id) REFERENCES media_items(id) ON DELETE CASCADE
);
-- Para filtrar por cámara en la interfaz
CREATE INDEX idx_photo_camera ON photo_details(camera_make, camera_model);

-- Vídeos. La rellena el extractor de vídeo (core/metadata/video/). Lo común va en
-- 'media_items': fecha de captura, duración, tamaño (ya girado), GPS. La cámara sirve
-- también para clasificar los vídeos de las carpetas automáticas (con datos de cámara o
-- GPS -> Imagen; ver core/catalog/libraries.py). El objetivo (los iPhone lo guardan en
-- 'Keys'/'VideoKeys') usa los mismos nombres y unidades que en 'photo_details'.
CREATE TABLE video_details (
    media_id           INTEGER PRIMARY KEY,
    camera_make        TEXT,                -- fabricante ('Apple', 'Sony', 'GoPro'...)
    camera_model       TEXT,                -- modelo ('iPhone 15 Pro')
    lens_model         TEXT,                -- objetivo ('iPhone 17 Pro back triple camera 6.765mm f/1.78')
    focal_length_35mm  REAL,                -- focal equivalente en 35 mm (mm)
    f_number           REAL,                -- apertura (1.78 = f/1.78)
    software           TEXT,                -- versión del sistema o programa que lo grabó
    video_codec        TEXT,                -- códec del vídeo ('avc1' = H.264, 'hvc1' = H.265...)
    frame_rate         REAL,                -- fotogramas por segundo

    FOREIGN KEY (media_id) REFERENCES media_items(id) ON DELETE CASCADE
);

-- Tracks GPS (GPX). La rellena el extractor de tracks (core/metadata/track/extractor.py).
-- Lo común va en 'media_items': nombre del track en 'title', hora local de salida en
-- 'content_created_at', punto de salida en 'latitude'/'longitude'/'altitude' y duración
-- en 'duration'. Distancias y altitudes en METROS; fechas de inicio y fin en UTC (como
-- las de registro). La caja geográfica (min/max de latitud y longitud) servirá para el
-- futuro mapa: saber qué tracks se ven en la zona visible, o qué fotos caen dentro.
CREATE TABLE track_details (
    media_id            INTEGER PRIMARY KEY,
    distance_m          REAL,             -- distancia en 2D (suma de los tramos de cada segmento)
    elevation_gain_m    REAL,             -- desnivel acumulado de subida (con umbral anti-ruido)
    elevation_loss_m    REAL,             -- desnivel acumulado de bajada (positivo)
    elevation_min_m     REAL,
    elevation_max_m     REAL,
    started_at          TEXT,             -- hora UTC del primer punto
    ended_at            TEXT,             -- hora UTC del último punto
    point_count         INTEGER,          -- puntos del recorrido
    segment_count       INTEGER,          -- segmentos (pausas del GPS)
    track_count         INTEGER,          -- elementos <trk> del archivo
    route_count         INTEGER,          -- elementos <rte> (rutas planificadas)
    waypoint_count      INTEGER,          -- puntos de interés (<wpt>)
    is_planned_route    INTEGER CHECK(is_planned_route IN (0, 1)),  -- 1 = sin track grabado: se usó la ruta planificada
    min_latitude        REAL CHECK(min_latitude  BETWEEN  -90 AND  90),
    max_latitude        REAL CHECK(max_latitude  BETWEEN  -90 AND  90),
    min_longitude       REAL CHECK(min_longitude BETWEEN -180 AND 180),
    max_longitude       REAL CHECK(max_longitude BETWEEN -180 AND 180),
    end_latitude        REAL CHECK(end_latitude  BETWEEN  -90 AND  90),   -- punto de llegada
    end_longitude       REAL CHECK(end_longitude BETWEEN -180 AND 180),
    activity_type       TEXT,             -- tipo de actividad del GPX ('hiking', 'cycling'...), tal cual
    creator_app         TEXT,             -- programa o dispositivo que creó el archivo

    FOREIGN KEY (media_id) REFERENCES media_items(id) ON DELETE CASCADE
);

-- =============================================================================
-- 3. Palabras clave (árbol jerárquico, como el de Lightroom)
-- =============================================================================
-- 'keywords' es el árbol: cada palabra con su padre (NULL = primer nivel). El nombre
-- normalizado (sin mayúsculas ni acentos, 'fold_text') evita duplicar «Árbol» y «arbol»
-- bajo el mismo padre; la misma palabra puede existir bajo padres distintos («Ana» en
-- Familia y en Amigos). Las palabras se conservan aunque ya no las use ningún archivo
-- (como en Lightroom). 'media_keywords' dice qué palabras tiene asignadas cada archivo:
-- solo la asignada, no sus padres (los padres se deducen del árbol).
-- Son datos del USUARIO (como la valoración): ver core/catalog/keywords.py.
CREATE TABLE keywords (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_id          INTEGER,                -- NULL = primer nivel
    name               TEXT NOT NULL,          -- tal como se escribió («Toyota Corolla»)
    name_folded        TEXT NOT NULL,          -- sin mayúsculas ni acentos (para comparar)
    include_on_export  INTEGER NOT NULL DEFAULT 1 CHECK(include_on_export IN (0, 1)),
                                               -- 0 = categoría de Lightroom («[Familia]»)
    synonyms           TEXT,                   -- lista JSON de sinónimos (NULL = ninguno)
    needs_review       INTEGER NOT NULL DEFAULT 0 CHECK(needs_review IN (0, 1)),
                                               -- 1 = palabra suelta con el nombre de otras
                                               --     del árbol: revisar dónde va
    -- Última vez que se asignó DESDE LA INTERFAZ ('keywords.assign_keyword'; no al leerla
    -- de los archivos), para «Últimas palabras clave» del inspector. NULL = nunca
    last_used_at       TEXT,
    created_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (parent_id) REFERENCES keywords(id) ON DELETE CASCADE
);
-- Un mismo nombre solo una vez bajo cada padre (IFNULL: el primer nivel cuenta como
-- padre 0, porque en SQLite dos NULL no se consideran iguales en un índice único)
CREATE UNIQUE INDEX idx_keywords_parent_name ON keywords(IFNULL(parent_id, 0), name_folded);
-- Buscar por nombre en todo el árbol (palabras sueltas, autocompletado)
CREATE INDEX idx_keywords_name ON keywords(name_folded);
-- Palabras recientes (parcial: solo las asignadas alguna vez desde la interfaz)
CREATE INDEX idx_keywords_last_used ON keywords(last_used_at) WHERE last_used_at IS NOT NULL;

CREATE TABLE media_keywords (
    media_id    INTEGER NOT NULL,
    keyword_id  INTEGER NOT NULL,

    PRIMARY KEY (media_id, keyword_id),
    FOREIGN KEY (media_id)   REFERENCES media_items(id) ON DELETE CASCADE,
    FOREIGN KEY (keyword_id) REFERENCES keywords(id)    ON DELETE CASCADE
) WITHOUT ROWID;
-- Archivos de una palabra (árbol con recuentos, colecciones inteligentes)
CREATE INDEX idx_media_keywords_keyword ON media_keywords(keyword_id, media_id);

-- =============================================================================
-- 4. Colecciones del usuario
-- =============================================================================
-- Una sola tabla para los tres tipos (como en Lightroom), en forma de árbol ('parent_id'):
--   - 'set':    conjunto de colecciones (solo agrupa; no contiene archivos).
--   - 'static': colección estática: los archivos que el usuario añade a mano.
--   - 'smart':  colección inteligente: sus reglas, en 'rules_json'.
-- Un conjunto puede contener colecciones y otros conjuntos; una colección solo puede
-- estar dentro de un conjunto (lo comprueba core/catalog/user_collections.py). Al
-- borrar un conjunto se borra todo lo que contiene (ON DELETE CASCADE sobre 'parent_id').
-- Las colecciones viven SOLO en la base de datos (decisión tomada): exportarlas o
-- guardarlas fuera del catálogo queda para más adelante.
CREATE TABLE collections (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_id   INTEGER,                  -- conjunto que la contiene (NULL = primer nivel)
    kind        TEXT NOT NULL CHECK(kind IN ('set', 'static', 'smart')),
    name        TEXT NOT NULL,
    rules_json  TEXT,                     -- reglas de una colección inteligente
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (parent_id) REFERENCES collections(id) ON DELETE CASCADE
);
CREATE INDEX idx_collections_parent ON collections(parent_id);

-- Qué archivos tiene cada colección estática. Un archivo puede estar en varias; si se
-- quita del catálogo, sale de todas solo (ON DELETE CASCADE). 'position' guarda el orden
-- en que se añadieron (servirá para un orden personalizado).
CREATE TABLE collection_items (
    collection_id  INTEGER NOT NULL,
    media_id       INTEGER NOT NULL,
    position       INTEGER NOT NULL DEFAULT 0,   -- orden en que se añadió
    added_at       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (collection_id, media_id),       -- un archivo, una vez por colección
    FOREIGN KEY (collection_id) REFERENCES collections(id) ON DELETE CASCADE,
    FOREIGN KEY (media_id) REFERENCES media_items(id) ON DELETE CASCADE
) WITHOUT ROWID;
-- Para saber en qué colecciones está un archivo (y para el borrado en cascada)
CREATE INDEX idx_collection_items_media ON collection_items(media_id);
"""

# Migración 2 (10/11/2026): metadatos descriptivos editados en la aplicación (título, pie
# de ilustración, creador, copyright, ubicación) aún no escritos en su destino.
_MIGRATION_002_METADATA_EDIT_PENDING = """
-- BLOQUE D. UN BIT POR CAMPO, los de 'EDITABLE_FIELDS' (core/userdata/editable_fields.py):
-- 0 = nada pendiente. Lo pone 'update_metadata_fields' (solo los bits de lo que cambia) y
-- lo quita el trabajo de escritura (core/userdata/sync.py) cuando el destino ya tiene ese
-- valor. Mientras un bit está puesto, lo que se lea del archivo no pisa ESA columna. Como
-- 'user_data_pending', pero sin tope en el CHECK: un campo editable nuevo es un bit más y
-- no necesita otra migración (el tope de aquella obligó a separar 'keywords_pending').
ALTER TABLE media_items ADD COLUMN metadata_edit_pending INTEGER NOT NULL DEFAULT 0
    CHECK(metadata_edit_pending >= 0);
CREATE INDEX idx_media_metadata_edit_pending ON media_items(id) WHERE metadata_edit_pending <> 0;
"""

# Migración 3 (11/11/2026): la dirección de la cámara pasa a 'media_items', junto a la
# latitud, la longitud y la altitud. Es un dato de ubicación (la vista de mapa lo usará con
# el resto, también en vídeos) y así se edita con el mismo mecanismo que los demás
# metadatos editables (core/userdata/editable_fields.py), que trabaja con 'media_items'.
_MIGRATION_003_GPS_DIRECTION = """
-- BLOQUE B. Grados 0-360 (hacia dónde apunta la cámara). Sin CHECK, como en 'photo_details':
-- un valor raro de un archivo (360, negativo) haría fallar esta migración o la lectura.
ALTER TABLE media_items ADD COLUMN gps_direction REAL;

-- Se copia lo ya leído, así no hace falta releer las fotos. El trigger pone 'updated_at'
-- de esas filas a la fecha de la migración (la fila cambia de verdad).
UPDATE media_items
   SET gps_direction = (SELECT d.gps_direction FROM photo_details d
                         WHERE d.media_id = media_items.id)
 WHERE id IN (SELECT media_id FROM photo_details WHERE gps_direction IS NOT NULL);

ALTER TABLE photo_details DROP COLUMN gps_direction;
"""

# Migración 4 (13/11/2026): el contorno de cada track, para pintar muchos a la vez en el mapa
# sin abrir sus GPX (docs/MOD_TRACKS.md, §5.3). Los puntos completos NO se guardan en el catálogo:
# el GPX es la fuente y se lee cuando hace falta el detalle.
_MIGRATION_004_TRACK_OVERVIEW = """
-- Lo escribe el extractor de tracks. El recorrido SIMPLIFICADO (como mucho unos 1 000
-- puntos) en el formato de polilínea codificada de Google (precisión 5, unos 1,1 m), un
-- segmento por línea (core/tracks/simplify.py). NULL = sin puntos, o aún sin leer: lo
-- rellena la relectura de los tracks (TRACK_EXTRACTOR_VERSION 3).
ALTER TABLE track_details ADD COLUMN overview TEXT;
"""

# Migración 5 (19/11/2026): el registro de las operaciones con archivos (renombrar y mover
# desde la aplicación; docs/DECISIONES.md, 19/11/2026). Cada fila es un movimiento en el disco
# que está a punto de hacerse; se apunta ANTES de tocar el disco y se borra en la misma
# transacción que pone el catálogo al día. Si la aplicación se cierra a mitad, al abrir el
# catálogo se mira el disco y se termina o se descarta ('core/file_ops/moves.py').
_MIGRATION_005_FILE_OPERATIONS = """
CREATE TABLE file_operations (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    -- La acción del usuario a la que pertenece (renombrar un archivo, mover 200)
    batch_id            INTEGER NOT NULL,
    -- 'file': un archivo del catálogo; 'sidecar' / 'sidecar_copy': su '.xmp', que se mueve
    -- o se copia (si lo comparte con otro RAW del mismo nombre); 'folder': una carpeta
    kind                TEXT NOT NULL
                        CHECK(kind IN ('file', 'sidecar', 'sidecar_copy', 'folder')),
    -- El elemento del catálogo (en 'file' y en los '.xmp': el del RAW)
    media_id            INTEGER REFERENCES media_items(id) ON DELETE CASCADE,
    -- Rutas relativas a su ubicación, con '/'
    source_location_id  INTEGER NOT NULL REFERENCES storage_locations(id) ON DELETE CASCADE,
    source_path         TEXT NOT NULL,
    target_location_id  INTEGER NOT NULL REFERENCES storage_locations(id) ON DELETE CASCADE,
    target_path         TEXT NOT NULL,
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_file_operations_media ON file_operations(media_id);
"""

# =============================================================================
# Migración 6: las carpetas del catálogo (CAT 5, 19/11/2026)
# =============================================================================
# El árbol de «Carpetas» replica las carpetas del disco, como Lightroom Classic: también las
# que no tienen archivos que se catalogan (vacías, o solo con documentos). El escáner apunta
# aquí todas las que recorre; crear, renombrar y quitar carpetas desde la aplicación la ponen
# al día (ver 'core/catalog/catalog_folders.py'). La raíz de cada ubicación no se guarda: es
# la propia ubicación.
#
# Se rellena con las carpetas de los archivos que ya hay en el catálogo y todas las de
# encima: así una carpeta que se quede sin archivos (al mover los suyos a otra) sigue en el
# árbol aunque el catálogo no se haya sincronizado desde esta migración. 'rtrim' corta la
# ruta en su última '/' (como en 'folder_tree.py'): 'a/b/foto.jpg' -> 'a/b/' -> 'a/' -> ''.
_FOLDERS_FROM_ITEMS_SQL = """
INSERT OR IGNORE INTO folders(storage_location_id, relative_path)
WITH RECURSIVE item_folders(location_id, path) AS (
    SELECT DISTINCT storage_location_id, rtrim(relative_path, replace(relative_path, '/', ''))
      FROM media_items
    UNION
    SELECT location_id, rtrim(substr(path, 1, length(path) - 1),
                              replace(substr(path, 1, length(path) - 1), '/', ''))
      FROM item_folders
     WHERE path <> ''
)
SELECT location_id, substr(path, 1, length(path) - 1) FROM item_folders WHERE path <> '';
"""

_MIGRATION_006_FOLDERS = (
    """
CREATE TABLE folders (
    storage_location_id  INTEGER NOT NULL,
    -- Relativa a la ubicación, con '/' y como se escribe en el disco (nunca '': la raíz)
    relative_path        TEXT NOT NULL CHECK(relative_path <> ''),

    PRIMARY KEY (storage_location_id, relative_path),
    FOREIGN KEY (storage_location_id) REFERENCES storage_locations(id) ON DELETE CASCADE
) WITHOUT ROWID;
"""
    + _FOLDERS_FROM_ITEMS_SQL
)

# Migración 7 (25/11/2026): los datos propios de las canciones (docs/MOD_MUSICA.md §3.2,
# paso MUS 1.2). Se crea vacía: la rellena el extractor de audio (MUS 1.3).
_MIGRATION_007_AUDIO_DETAILS = """
-- Canciones (MP3, M4A, FLAC, Ogg...). La rellena el extractor de audio
-- (core/metadata/audio/, con core/audio/tag_reader.py). Lo común va en 'media_items': el
-- título en 'title', el artista en 'creator', el año en 'content_created_at' (con su
-- precisión), el comentario en 'description' y la duración en 'duration'.
CREATE TABLE audio_details (
    media_id            INTEGER PRIMARY KEY,

    -- Campos de la canción: los escribe el extractor y, desde MUS 7, también el usuario
    -- (lo pendiente de escribir en el archivo no se pisa al releer). Varios valores (varios
    -- géneros), unidos en un texto con «; » (core/audio/tag_map.py)
    album               TEXT,
    album_artist        TEXT,
    track_number        INTEGER CHECK(track_number > 0),
    track_total         INTEGER CHECK(track_total > 0),
    disc_number         INTEGER CHECK(disc_number > 0),
    disc_total          INTEGER CHECK(disc_total > 0),
    genre               TEXT,
    composer            TEXT,

    -- Datos técnicos: solo del extractor
    codec               TEXT,             -- 'mp3', 'aac', 'alac', 'flac', 'vorbis', 'opus', 'pcm'...
    codec_detail        TEXT,             -- la descripción del formato, si la hay ('AAC LC')
    bitrate             INTEGER CHECK(bitrate > 0),        -- bits por segundo (la media)
    bitrate_mode        TEXT CHECK(bitrate_mode IN ('cbr', 'vbr', 'abr')),  -- solo MP3
    sample_rate         INTEGER CHECK(sample_rate > 0),    -- Hz
    channels            INTEGER CHECK(channels > 0),
    bit_depth           INTEGER CHECK(bit_depth > 0),      -- solo en los formatos sin pérdida
    lossless            INTEGER NOT NULL DEFAULT 0 CHECK(lossless IN (0, 1)),
    tag_type            TEXT,             -- como la columna «Tag» de Mp3tag ('ID3v2.3 + ID3v1')

    -- La carátula (la primera portada o, si no hay, la primera imagen): solo del extractor.
    -- Las demás imágenes no se guardan: se leen del archivo cuando hacen falta
    picture_count       INTEGER NOT NULL DEFAULT 0 CHECK(picture_count >= 0),  -- 0 = sin carátula
    cover_type          TEXT,             -- clave de core/audio/picture_types.py ('cover_front')
    cover_mime          TEXT,             -- 'image/jpeg', 'image/png'
    cover_width         INTEGER CHECK(cover_width > 0),
    cover_height        INTEGER CHECK(cover_height > 0),
    cover_bytes         INTEGER CHECK(cover_bytes >= 0),   -- peso de la imagen
    cover_hash          TEXT,             -- huella de sus bytes: la misma = la misma carátula

    FOREIGN KEY (media_id) REFERENCES media_items(id) ON DELETE CASCADE
);
"""

# Migración 8 (08/12/2026): los datos técnicos de los vídeos (docs/MOD_VIDEO.md §4 y §5, paso
# VID 1.1). Los lee ffprobe, y solo él (una fuente por dato): el extractor de vídeo
# ('core/metadata/video/technical.py'). Desde esta versión, 'video_codec' y 'frame_rate' (de la
# migración 1) también salen de ffprobe: el códec, con su nombre ('hevc', 'h264', 'av1'...).
# Valores normalizados para poder filtrar: el texto en español se pone al mostrarlos.
_MIGRATION_008_VIDEO_TECHNICAL = """
-- Lo de la pista de vídeo principal y del contenedor (1:1 con el archivo)
ALTER TABLE video_details ADD COLUMN container TEXT;        -- 'matroska', 'mp4', 'mov', 'avi'...
ALTER TABLE video_details ADD COLUMN bit_depth INTEGER CHECK(bit_depth > 0);  -- 8, 10, 12
-- Las marcas HDR, de la más concreta a la más general, unidas con «; » ('Dolby Vision; HDR10+;
-- HDR10', 'HDR10', 'HLG'); NULL si no es HDR
ALTER TABLE video_details ADD COLUMN hdr TEXT;
-- Bits por segundo: el del vídeo, si el archivo lo dice; el total, el del archivo entero
ALTER TABLE video_details ADD COLUMN video_bitrate INTEGER CHECK(video_bitrate > 0);
ALTER TABLE video_details ADD COLUMN overall_bitrate INTEGER CHECK(overall_bitrate > 0);

-- Las pistas de audio y de subtítulos (1:N): una fila por pista, en el orden del archivo. Las
-- escribe solo el extractor, que sustituye todas las de un archivo cada vez que lo lee
CREATE TABLE video_tracks (
    media_id     INTEGER NOT NULL,
    kind         TEXT    NOT NULL CHECK(kind IN ('audio', 'subtitle')),
    position     INTEGER NOT NULL CHECK(position > 0),  -- 1, 2... dentro de su clase
    language     TEXT,              -- ISO 639-1 ('es', 'en'); NULL si no lo dice
    codec        TEXT,              -- el nombre de ffprobe ('ac3', 'eac3', 'aac', 'subrip'...)
    profile      TEXT,              -- la variante ('Dolby Digital Plus + Dolby Atmos', 'DTS-HD MA')
    channels     INTEGER CHECK(channels > 0),
    sample_rate  INTEGER CHECK(sample_rate > 0),       -- Hz
    bitrate      INTEGER CHECK(bitrate > 0),           -- bits por segundo
    is_forced    INTEGER NOT NULL DEFAULT 0 CHECK(is_forced IN (0, 1)),
    is_default   INTEGER NOT NULL DEFAULT 0 CHECK(is_default IN (0, 1)),
    title        TEXT,              -- el nombre de la pista ('Forzados', 'Inglés PGS')

    PRIMARY KEY (media_id, kind, position),
    FOREIGN KEY (media_id) REFERENCES media_items(id) ON DELETE CASCADE
) WITHOUT ROWID;
"""

# Migración 9 (08/12/2026): las obras del módulo Vídeo (docs/MOD_VIDEO.md §4, paso VID 2.1).
# Una obra (una película, una serie, un documental...) tiene su ficha y uno o varios archivos
# (sus episodios, sus partes, sus versiones), cada uno con su 'video_details.work_id'. Cada uno
# guarda lo suyo (V15): la obra, su ficha, con su título y su año; el archivo, lo de
# 'media_items', del que no se copia nada a la obra ni al revés. Las obras las crea y enlaza
# 'core/catalog/video_works.py' (VID 2.2); la ficha se edita a mano (VID 6) o se descarga
# (VID 7). Una obra que se queda sin archivos se borra (V21): lo hace VID 2.2, no una cascada.
# El tipo de obra y el papel de un crédito, sin CHECK (como 'media_type': se validan en Python).
_MIGRATION_009_VIDEO_WORKS = """
CREATE TABLE video_works (
    id                 INTEGER PRIMARY KEY,
    kind               TEXT NOT NULL,          -- clave de core/video/kinds.py ('movie'...)
    title              TEXT NOT NULL,          -- el de la obra (no el del archivo)
    original_title     TEXT,
    sort_title         TEXT,                   -- para ordenar ('Padrino, El'); NULL = el título
    year               INTEGER CHECK(year > 0),
    release_date       TEXT,                   -- fecha de estreno, 'YYYY-MM-DD'
    overview           TEXT,                   -- sinopsis
    tagline            TEXT,                   -- frase
    runtime_min        INTEGER CHECK(runtime_min > 0),       -- duración oficial, en minutos
    -- Las listas, unidas en un texto con «; », como en Música (core/audio/tag_map.py)
    countries          TEXT,                   -- códigos ISO 3166-1 alfa-2 ('ES; FR')
    studios            TEXT,                   -- productoras ('Warner Bros.; Legendary')
    original_language  TEXT,                   -- ISO 639-1 ('en'), como 'video_tracks.language'
    certification      TEXT,                   -- clasificación por edades ('16', 'PG-13')
    web_score          REAL CHECK(web_score BETWEEN 0 AND 10),  -- puntuación de la web
    web_votes          INTEGER CHECK(web_votes >= 0),
    collection_name    TEXT,                   -- saga ('El Señor de los Anillos')
    provider           TEXT,                   -- de dónde salió la ficha ('tmdb'); NULL = de
                                               -- ninguna
    provider_id        TEXT,                   -- su identificador allí
    imdb_id            TEXT,                   -- 'tt0111161'
    poster_file        TEXT,                   -- el cartel y el fondo, en 'media_assets/' (VID 8)
    backdrop_file      TEXT,
    fetched_at         TEXT,                   -- cuándo se descargó la ficha (UTC); NULL = nunca
    -- Los campos que ha cambiado el usuario, un bit por campo (como 'metadata_edit_pending',
    -- sin tope: un campo nuevo es un bit más): una descarga no los pisa
    edited_mask        INTEGER NOT NULL DEFAULT 0 CHECK(edited_mask >= 0),
    created_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
-- Buscar una obra por su identificador en la web, al descargar (no es único: qué hacer si dos
-- obras acaban con el mismo se decide en VID 7)
CREATE INDEX idx_video_works_provider ON video_works(provider, provider_id);

-- Géneros (como las palabras clave): una lista común a todas las obras. Se conservan aunque
-- ya no los use ninguna (V21)
CREATE TABLE video_genres (
    id           INTEGER PRIMARY KEY,
    name         TEXT NOT NULL,                -- tal como se escribió o se descargó
    name_folded  TEXT NOT NULL UNIQUE          -- sin mayúsculas ni acentos: cada nombre, una vez
);

CREATE TABLE video_work_genres (
    work_id   INTEGER NOT NULL,
    genre_id  INTEGER NOT NULL,

    PRIMARY KEY (work_id, genre_id),
    FOREIGN KEY (work_id)  REFERENCES video_works(id)  ON DELETE CASCADE,
    FOREIGN KEY (genre_id) REFERENCES video_genres(id) ON DELETE CASCADE
) WITHOUT ROWID;
-- Las obras de un género (la sección «Géneros», los filtros)
CREATE INDEX idx_video_work_genres_genre ON video_work_genres(genre_id, work_id);

-- Personas: directores, reparto y guion. El nombre no es único (dos personas distintas pueden
-- llamarse igual): al descargar, cuenta su identificador. Una persona que se queda sin obras
-- se borra (V21), como las obras
CREATE TABLE video_people (
    id           INTEGER PRIMARY KEY,
    name         TEXT NOT NULL,
    name_folded  TEXT NOT NULL,                -- sin mayúsculas ni acentos (para buscar)
    provider     TEXT,                         -- de dónde salió ('tmdb'); NULL = escrita a mano
    provider_id  TEXT,
    photo_file   TEXT                          -- su foto, en 'media_assets/people' (VID 7.5)
);
CREATE INDEX idx_video_people_name ON video_people(name_folded);
CREATE INDEX idx_video_people_provider ON video_people(provider, provider_id);

-- Créditos: quién hizo qué en cada obra. Una fila por persona y papel: un actor con dos
-- personajes, una sola fila con los dos ('A / B'), como en TMDb
CREATE TABLE video_credits (
    work_id    INTEGER NOT NULL,
    person_id  INTEGER NOT NULL,
    role       TEXT    NOT NULL,               -- 'director', 'cast', 'writer'
    character  TEXT,                           -- el personaje, en el reparto
    position   INTEGER NOT NULL CHECK(position > 0),  -- el orden dentro de su papel (1, 2...)

    PRIMARY KEY (work_id, role, person_id),
    FOREIGN KEY (work_id)   REFERENCES video_works(id)  ON DELETE CASCADE,
    FOREIGN KEY (person_id) REFERENCES video_people(id) ON DELETE CASCADE
) WITHOUT ROWID;
-- Las obras de una persona (las secciones «Directores» y «Reparto», los filtros)
CREATE INDEX idx_video_credits_person ON video_credits(person_id, role);

-- Lo de cada archivo en su obra (por archivo; V15): de qué obra es y, si es un episodio, una
-- parte o una versión, cuál. Lo escriben el paso que enlaza las obras (VID 2.2, con el nombre)
-- y el usuario; nunca el extractor de vídeo (el procesador solo actualiza las columnas que él
-- devuelve, así que releer no las pisa). Si se borra la obra, el archivo se queda sin ella
ALTER TABLE video_details ADD COLUMN work_id INTEGER
    REFERENCES video_works(id) ON DELETE SET NULL;        -- NULL = sin obra
-- La temporada 0 es la de los especiales
ALTER TABLE video_details ADD COLUMN season_number INTEGER CHECK(season_number >= 0);
ALTER TABLE video_details ADD COLUMN episode_number INTEGER CHECK(episode_number > 0);
-- Un archivo con varios episodios ('S01E01E02'): el último; NULL = uno solo
ALTER TABLE video_details ADD COLUMN episode_end INTEGER CHECK(episode_end > 0);
ALTER TABLE video_details ADD COLUMN episode_title TEXT;  -- de la ficha (no el del archivo)
ALTER TABLE video_details ADD COLUMN part_number INTEGER CHECK(part_number > 0);  -- CD1, CD2...
ALTER TABLE video_details ADD COLUMN edition TEXT;        -- la versión ('Montaje del director')
-- Los archivos de una obra (y las obras que se quedan sin archivos)
CREATE INDEX idx_video_details_work ON video_details(work_id);
"""

# Lista ORDENADA de migraciones: la posición (empezando en 1) es la versión a la
# que lleva cada una. Para evolucionar el esquema, añadir elementos AL FINAL.
MIGRATIONS: tuple[str, ...] = (
    _MIGRATION_001_INITIAL_SCHEMA,
    _MIGRATION_002_METADATA_EDIT_PENDING,
    _MIGRATION_003_GPS_DIRECTION,
    _MIGRATION_004_TRACK_OVERVIEW,
    _MIGRATION_005_FILE_OPERATIONS,
    _MIGRATION_006_FOLDERS,
    _MIGRATION_007_AUDIO_DETAILS,
    _MIGRATION_008_VIDEO_TECHNICAL,
    _MIGRATION_009_VIDEO_WORKS,
)

# Versión actual del esquema: se deduce sola del número de migraciones, así no
# hay que acordarse de subirla a mano.
SCHEMA_VERSION: int = len(MIGRATIONS)

# Marca de los catálogos de esta aplicación en la cabecera del archivo SQLite ('PRAGMA
# application_id', un entero de 32 bits que SQLite guarda y nunca cambia): son los
# códigos ASCII de "ARCA". La pone 'apply_migrations' al crear el esquema; un catálogo
# con versión pero sin esta marca es de antes de consolidar las migraciones (05/11/2026)
# o de otra aplicación, y 'open_catalog' lo rechaza.
APPLICATION_ID: int = 0x41524341


# Nombre de la función SQL que pasa un texto a minúsculas y sin acentos (ver 'fold_text')
FOLD_SQL_FUNCTION = "arca_fold"

# Nombre de la función SQL con el título PROPIO de un archivo: 'arca_file_title(title,
# file_name)' da NULL si el título es su nombre sin extensión (el que pone el escáner a un
# archivo sin título). Así varias fotos sin título se ven «vacías» y no «Varios» (cada una
# tiene su nombre); ver 'core/userdata/editable_fields.file_title'.
FILE_TITLE_SQL_FUNCTION = "arca_file_title"


def _file_title_sql(title: object, file_name: object) -> str | None:
    """'file_title' para SQLite (un valor raro no debe hacer fallar la consulta)."""
    if not isinstance(title, str) or not isinstance(file_name, str):
        return title if isinstance(title, str) else None
    return file_title(title, file_name)


def fold_text(text: object) -> str | None:
    """Texto sin mayúsculas ni acentos, para comparar ('Cañón' -> 'canon').

    Es la función que SQLite ejecuta como 'arca_fold(columna)'. 'LIKE' y 'NOCASE' solo
    ignoran las mayúsculas de las letras inglesas: con esto, 'ordesa' encuentra 'ORDESA'
    y 'anisclo' encuentra 'Añisclo'.

    Args:
        text: Valor de la columna (None se queda en None; un número se pasa a texto).
    """
    if text is None:
        return None
    decomposed = unicodedata.normalize("NFD", str(text))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).casefold()


def configure_connection(conn: sqlite3.Connection) -> None:
    """Aplica a una conexión los PRAGMAs que SQLite NO recuerda entre conexiones.

    Debe llamarse justo después de cada 'sqlite3.connect()'.

    Nota: 'journal_mode = WAL' no se pone aquí porque sí se guarda dentro del
    archivo .db: basta con activarlo una vez al crear el catálogo.

    Args:
        conn: Conexión recién abierta.
    """
    # Hace que SQLite respete las claves foráneas (por defecto las ignora)
    conn.execute("PRAGMA foreign_keys = ON;")
    # NORMAL es el equilibrio recomendado con WAL: rápido y seguro ante cierres
    # de la aplicación (solo se podría perder la última transacción si se va la luz)
    conn.execute("PRAGMA synchronous = NORMAL;")
    # Funciones propias (tampoco se guardan en el archivo): texto sin mayúsculas ni acentos
    # y título propio de un archivo
    conn.create_function(FOLD_SQL_FUNCTION, 1, fold_text, deterministic=True)
    conn.create_function(FILE_TITLE_SQL_FUNCTION, 2, _file_title_sql, deterministic=True)


def apply_migrations(conn: sqlite3.Connection) -> int:
    """Lleva el catálogo a la versión actual aplicando las migraciones pendientes.

    - Catálogo vacío (user_version = 0): aplica todas, creando el esquema completo, y
      pone la marca 'APPLICATION_ID' en la misma transacción que la primera.
    - Catálogo al día: no hace nada.
    - Catálogo más antiguo: aplica solo las que le faltan.

    Cada migración es ATÓMICA: el script y el cambio de 'user_version' van dentro
    de la misma transacción, así que si algo falla no queda nada a medias.

    Las claves foráneas, DESACTIVADAS mientras se migra (AUD 2.3): la forma de SQLite de
    cambiar una columna o una restricción es rehacer la tabla (crear otra, copiar, borrar
    la vieja y renombrar), y con ellas activas borrar la vieja borraría en cascada todo lo
    que cuelga de ella. Antes de confirmar cada migración se comprueban ('PRAGMA
    foreign_key_check'): si deja referencias rotas que no había, se deshace. Por lo mismo,
    un DELETE de una migración no borra en cascada: hay que borrar los hijos a mano.

    Debe llamarse una sola vez al abrir el catálogo, ANTES de que el gestor
    asíncrono empiece a lanzar consultas (hay que evitar migrar con varios hilos).

    Args:
        conn: Conexión ya configurada con 'configure_connection()'.

    Returns:
        La versión del esquema con la que queda el catálogo.

    Raises:
        SchemaVersionError: Si el catálogo es de una versión más nueva que la de
            esta aplicación.
        sqlite3.Error: Si falla alguna migración (se deshace y se vuelve a lanzar);
            'sqlite3.IntegrityError' si deja referencias rotas.
    """
    current_version: int = conn.execute("PRAGMA user_version;").fetchone()[0]

    if current_version > SCHEMA_VERSION:
        raise SchemaVersionError(
            f"El catálogo usa el esquema v{current_version}, pero esta versión de "
            f"la aplicación solo conoce hasta la v{SCHEMA_VERSION}. "
            "Actualiza la aplicación para poder abrirlo."
        )

    if current_version == SCHEMA_VERSION:
        return SCHEMA_VERSION

    # 'PRAGMA foreign_keys' no hace nada dentro de una transacción: se cierra la que hubiera
    # (como haría 'executescript') y se desactivan aquí fuera (ver el docstring)
    if conn.in_transaction:
        conn.commit()
    foreign_keys_on = conn.execute("PRAGMA foreign_keys;").fetchone()[0] == 1
    conn.execute("PRAGMA foreign_keys = OFF;")
    try:
        # Las referencias rotas que ya hubiera no impiden migrar: solo las nuevas (se
        # cuentan, no se juntan: en una tabla sin 'rowid', dos iguales se verían como una)
        broken_before = Counter(conn.execute("PRAGMA foreign_key_check;").fetchall())
        for version in range(current_version + 1, SCHEMA_VERSION + 1):
            _apply_migration(conn, version, broken_before)
    finally:
        if foreign_keys_on:
            conn.execute("PRAGMA foreign_keys = ON;")

    return SCHEMA_VERSION


def _apply_migration(
    conn: sqlite3.Connection, version: int, broken_before: Counter[tuple[object, ...]]
) -> None:
    """Aplica la migración 'version' en una transacción y la confirma si no rompe nada.

    Raises:
        sqlite3.IntegrityError: Si deja referencias rotas que no había (se deshace).
        sqlite3.Error: Si falla (se deshace).
    """
    script = MIGRATIONS[version - 1]
    # Al crear el esquema se marca el archivo como catálogo de esta aplicación
    mark = f"PRAGMA application_id = {APPLICATION_ID};\n" if version == 1 else ""
    try:
        # 'executescript' no admite parámetros, y PRAGMA tampoco: por eso 'version' se
        # inserta con f-string (es un entero generado por nosotros: seguro). Sin COMMIT: la
        # transacción sigue abierta para comprobar las claves foráneas antes de confirmar
        conn.executescript(f"BEGIN;\n{script}\n{mark}PRAGMA user_version = {version};")
        broken = Counter(conn.execute("PRAGMA foreign_key_check;").fetchall()) - broken_before
        if broken:
            tables = ", ".join(sorted({str(row[0]) for row in broken}))
            raise sqlite3.IntegrityError(
                f"La migración {version} del catálogo deja {broken.total()} referencias rotas "
                f"(en {tables}): no se aplica."
            )
        conn.commit()
    except sqlite3.Error:
        conn.rollback()  # Deshace la migración a medias (y la versión)
        raise


if __name__ == "__main__":
    # Autoprueba con una base de datos en memoria (no toca el disco).
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.catalog_schema

    def tables_of(conn: sqlite3.Connection) -> set[str]:
        """Nombres de las tablas propias (sin las internas de SQLite)."""
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
        return {row[0] for row in rows}

    def columns_of(conn: sqlite3.Connection, table: str) -> set[str]:
        """Nombres de las columnas de una tabla."""
        return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}

    def rejected(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> bool:
        """True si la sentencia choca con una restricción (CHECK, UNIQUE, NOT NULL...)."""
        try:
            conn.execute(sql, params)
        except sqlite3.IntegrityError:
            return True
        return False

    db = sqlite3.connect(":memory:")
    configure_connection(db)

    # 1. Un catálogo vacío pasa de la versión 0 a la actual, con la marca de la aplicación
    assert db.execute("PRAGMA user_version").fetchone()[0] == 0
    assert apply_migrations(db) == SCHEMA_VERSION == 9
    assert db.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert db.execute("PRAGMA application_id").fetchone()[0] == APPLICATION_ID
    print(f"Esquema creado: v{SCHEMA_VERSION}, application_id = {APPLICATION_ID:#x}")

    # 2. Aplicar las migraciones otra vez no hace nada ni da error
    apply_migrations(db)

    # 3. Un catálogo de una versión más nueva se rechaza sin tocarlo
    newer = sqlite3.connect(":memory:")
    newer.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    try:
        apply_migrations(newer)
    except SchemaVersionError as error:
        print("Versión más nueva rechazada:", str(error).split(".")[0])
    else:
        raise AssertionError("debería rechazar un catálogo más nuevo")
    assert tables_of(newer) == set()
    newer.close()

    # 4. Están todas las tablas
    expected_tables = {
        "storage_locations", "media_items", "scan_errors", "folder_libraries",
        "photo_details", "video_details", "track_details", "audio_details", "keywords",
        "media_keywords", "collections", "collection_items", "file_operations", "folders",
        "video_tracks", "video_works", "video_genres", "video_work_genres", "video_people",
        "video_credits",
    }  # fmt: skip
    assert tables_of(db) == expected_tables, tables_of(db) ^ expected_tables
    print("Tablas:", ", ".join(sorted(expected_tables)))

    # 5. 'media_items': los valores por defecto de una fila con lo mínimo obligatorio
    db.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('Prueba', '/p')")
    db.execute(
        """INSERT INTO media_items(storage_location_id, relative_path, file_name,
               media_type, mime_type, file_size, file_mtime_ns, title)
           VALUES (1, 'a/foto.jpg', 'foto.jpg', 'photo', 'image/jpeg', 1234, 0, 'foto')"""
    )
    defaults = db.execute(
        """SELECT rating, flag, orientation, is_missing, has_xmp_sidecar, library,
                  library_manual, thumbnail_status, thumbnail_version, thumbnail_source,
                  scan_version, user_data_pending, keywords_pending, in_quick_selection,
                  metadata_edit_pending
             FROM media_items"""
    ).fetchone()
    assert defaults == (0, 0, 1, 0, 0, None, 0, 0, 0, None, 0, 0, 0, 0, 0), defaults
    print("Valores por defecto de media_items: correctos")

    # 6. Los CHECK rechazan valores imposibles
    for column, value in (
        ("rating", 9), ("flag", 2), ("orientation", 0), ("latitude", 123.0),
        ("longitude", -181.0), ("user_data_pending", 8), ("keywords_pending", 2),
        ("in_quick_selection", 2), ("library_manual", 2), ("has_xmp_sidecar", 2),
        ("content_date_precision", "hour"), ("thumbnail_status", 3),
        ("metadata_edit_pending", -1), ("metadata_edit_pending", None),
    ):  # fmt: skip
        assert rejected(db, f"UPDATE media_items SET {column} = ?", (value,)), column
    # 'metadata_edit_pending' no tiene tope: un campo editable nuevo es un bit más
    assert not rejected(db, "UPDATE media_items SET metadata_edit_pending = ?", (1 << 20,))
    db.execute("UPDATE media_items SET metadata_edit_pending = 0")
    assert rejected(db, "INSERT INTO collections(kind, name) VALUES ('carpeta', 'x')")
    print("CHECK: valores imposibles rechazados")

    # 7. 'updated_at' se actualiza solo (trigger)
    db.execute("UPDATE media_items SET updated_at = '2000-01-01 00:00:00'")
    db.execute("UPDATE media_items SET rating = 3")
    assert db.execute("SELECT updated_at FROM media_items").fetchone()[0] != "2000-01-01 00:00:00"
    print("Trigger de updated_at: correcto")

    # 8. Los índices parciales se usan (contar lo marcado no recorre todo el catálogo)
    for index, where in (
        ("idx_media_items_quick_selection", "in_quick_selection = 1"),
        ("idx_media_user_data_pending", "user_data_pending <> 0"),
        ("idx_media_keywords_pending", "keywords_pending <> 0"),
        ("idx_media_metadata_edit_pending", "metadata_edit_pending <> 0"),
    ):
        plan = " ".join(
            str(row[-1])
            for row in db.execute(f"EXPLAIN QUERY PLAN SELECT id FROM media_items WHERE {where}")
        )
        assert index in plan, (index, plan)
    print("Índices parciales: usados")

    # 9. Tablas de detalles: se borran con su elemento (ON DELETE CASCADE) y tienen las
    #    columnas que llegaron con migraciones posteriores en la fase de pruebas
    assert {"crop_width", "crop_height", "digitized_at"} <= columns_of(db, "photo_details")
    # La dirección de la cámara está con el resto del GPS (migración 3), no en los detalles
    assert "gps_direction" in columns_of(db, "media_items")
    assert "gps_direction" not in columns_of(db, "photo_details")
    assert {"lens_model", "focal_length_35mm", "f_number"} <= columns_of(db, "video_details")
    db.execute("INSERT INTO photo_details(media_id, camera_make) VALUES (1, 'Nikon')")
    db.execute("INSERT INTO video_details(media_id, camera_make) VALUES (1, 'Apple')")
    db.execute("INSERT INTO track_details(media_id, distance_m) VALUES (1, 12345.6)")
    assert "overview" in columns_of(db, "track_details")  # migración 4
    assert rejected(db, "UPDATE track_details SET min_latitude = 95")
    db.execute("INSERT INTO audio_details(media_id, album) VALUES (1, 'Destrangis')")
    assert db.execute("SELECT lossless, picture_count FROM audio_details").fetchone() == (0, 0)
    for column, value in (
        ("track_number", 0), ("track_total", -1), ("disc_number", 0), ("bitrate", 0),
        ("bitrate_mode", "VBR"), ("sample_rate", 0), ("channels", 0), ("bit_depth", 0),
        ("lossless", 2), ("lossless", None), ("picture_count", -1), ("picture_count", None),
        ("cover_width", 0), ("cover_bytes", -1),
    ):  # fmt: skip
        assert rejected(db, f"UPDATE audio_details SET {column} = ?", (value,)), (column, value)
    db.execute(
        "UPDATE audio_details SET track_number = 2, track_total = 13, bitrate_mode = 'vbr', "
        "lossless = 1, picture_count = 3, cover_width = 600, cover_bytes = 0"
    )
    # Los datos técnicos de los vídeos (migración 8): las columnas y las pistas
    assert {"container", "bit_depth", "hdr", "video_bitrate", "overall_bitrate"} <= columns_of(
        db, "video_details"
    )
    for column, value in (("bit_depth", 0), ("video_bitrate", 0), ("overall_bitrate", -1)):
        assert rejected(db, f"UPDATE video_details SET {column} = ?", (value,)), column
    db.execute("INSERT INTO video_tracks(media_id, kind, position, language, codec, channels) "
               "VALUES (1, 'audio', 1, 'es', 'ac3', 6)")  # fmt: skip
    assert db.execute("SELECT is_forced, is_default FROM video_tracks").fetchone() == (0, 0)
    for column, value in (
        ("kind", "video"), ("position", 0), ("channels", 0), ("sample_rate", 0), ("bitrate", 0),
        ("is_forced", 2), ("is_forced", None), ("is_default", 2),
    ):  # fmt: skip
        assert rejected(db, f"UPDATE video_tracks SET {column} = ?", (value,)), (column, value)
    # Una pista por clase y posición
    assert rejected(db, "INSERT INTO video_tracks(media_id, kind, position) VALUES (1, 'audio', 1)")
    db.execute("INSERT INTO video_tracks(media_id, kind, position) VALUES (1, 'subtitle', 1)")
    db.execute("INSERT INTO folder_libraries(storage_location_id, folder, content) "
               "VALUES (1, 'Musica', 'audio')")  # fmt: skip
    assert rejected(db, "INSERT INTO folder_libraries(storage_location_id, folder, content) "
                        "VALUES (1, 'Musica', 'video')")  # fmt: skip

    # 9b. Las obras de Vídeo (migración 9): la ficha, sus géneros y sus créditos, y lo de cada
    #     archivo en su obra. Borrar una obra se lleva sus géneros y sus créditos (no los
    #     géneros ni las personas, que se quedan) y deja sus archivos sin obra
    work = db.execute(
        "INSERT INTO video_works(kind, title, year) VALUES ('movie', 'Joker', 2019)"
    ).lastrowid
    row = db.execute("SELECT edited_mask, created_at IS NOT NULL FROM video_works").fetchone()
    assert row == (0, 1), row
    for column, value in (
        ("kind", None), ("title", None), ("year", 0), ("runtime_min", 0), ("web_score", 10.5),
        ("web_score", -1), ("web_votes", -1), ("edited_mask", -1), ("edited_mask", None),
    ):  # fmt: skip
        assert rejected(db, f"UPDATE video_works SET {column} = ?", (value,)), (column, value)
    # 'edited_mask' no tiene tope y el tipo no lleva CHECK (se valida en Python)
    db.execute("UPDATE video_works SET edited_mask = ?, kind = 'sports_event'", (1 << 40,))
    genre = db.execute(
        "INSERT INTO video_genres(name, name_folded) VALUES ('Crimen', 'crimen')"
    ).lastrowid
    assert rejected(db, "INSERT INTO video_genres(name, name_folded) VALUES ('CRIMEN', 'crimen')")
    db.execute("INSERT INTO video_work_genres(work_id, genre_id) VALUES (?, ?)", (work, genre))
    # El nombre de una persona no es único: dos personas distintas pueden llamarse igual
    people = [
        db.execute(
            "INSERT INTO video_people(name, name_folded) VALUES (?, ?)",
            ("Joaquín Phoenix", fold_text("Joaquín Phoenix")),
        ).lastrowid
        for _ in range(2)
    ]
    credit = (
        "INSERT INTO video_credits(work_id, person_id, role, character, position) "
        "VALUES (?, ?, ?, ?, ?)"
    )
    db.execute(credit, (work, people[0], "cast", "Arthur Fleck", 1))
    db.execute(credit, (work, people[0], "writer", None, 1))  # otro papel, otra fila
    assert rejected(db, credit, (work, people[0], "cast", "Otro", 2))  # una por persona y papel
    assert rejected(db, credit, (work, people[1], "cast", None, 0))  # el orden empieza en 1
    assert rejected(db, credit, (999, people[1], "cast", None, 2))  # una obra que no existe
    new_columns = {"work_id", "season_number", "episode_number", "episode_end", "episode_title",
                   "part_number", "edition"}  # fmt: skip
    assert new_columns <= columns_of(db, "video_details")
    for column, value in (
        ("season_number", -1), ("episode_number", 0), ("episode_end", 0), ("part_number", 0),
        ("work_id", 999),
    ):  # fmt: skip
        assert rejected(db, f"UPDATE video_details SET {column} = ?", (value,)), (column, value)
    db.execute(
        "UPDATE video_details SET work_id = ?, season_number = 0, episode_number = 1, "
        "episode_end = 2",
        (work,),
    )
    db.execute("DELETE FROM video_works WHERE id = ?", (work,))
    row = db.execute("SELECT work_id, season_number, episode_number FROM video_details").fetchone()
    assert row == (None, 0, 1), row
    for table, left in (("video_work_genres", 0), ("video_credits", 0), ("video_genres", 1),
                        ("video_people", 2)):  # fmt: skip
        assert db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == left, table
    # El índice de los archivos de una obra se usa
    query = "EXPLAIN QUERY PLAN SELECT media_id FROM video_details WHERE work_id = 1"
    plan = " ".join(str(row[-1]) for row in db.execute(query))
    assert "idx_video_details_work" in plan, plan
    print("Obras de Vídeo: ficha, géneros, créditos y la obra de cada archivo")

    # 10. Palabras clave: un nombre una vez por padre (sin mayúsculas ni acentos) y el
    #     mismo nombre bajo otro padre sí; borrar una palabra borra sus hijas
    root = db.execute("INSERT INTO keywords(name, name_folded) VALUES ('Coche', 'coche')").lastrowid
    assert rejected(db, "INSERT INTO keywords(name, name_folded) VALUES ('COCHE', 'coche')")
    child = db.execute(
        "INSERT INTO keywords(parent_id, name, name_folded) VALUES (?, 'Coche', 'coche')", (root,)
    ).lastrowid
    db.execute("INSERT INTO media_keywords(media_id, keyword_id) VALUES (1, ?)", (child,))
    assert "last_used_at" in columns_of(db, "keywords")
    db.execute("DELETE FROM keywords WHERE id = ?", (root,))
    assert db.execute("SELECT COUNT(*) FROM keywords").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM media_keywords").fetchone()[0] == 0
    print("Palabras clave: unicidad por padre y borrado de las hijas")

    # 11. Colecciones: borrar un conjunto borra lo que contiene, y borrar un elemento del
    #     catálogo lo saca de sus colecciones
    db.execute("INSERT INTO collections(id, kind, name) VALUES (1, 'set', 'Álbumes')")
    db.execute("INSERT INTO collections(id, parent_id, kind, name) VALUES (2, 1, 'static', 'R')")
    db.execute("INSERT INTO collection_items(collection_id, media_id) VALUES (2, 1)")
    db.execute("INSERT INTO keywords(name, name_folded) VALUES ('Playa', 'playa')")
    db.execute("INSERT INTO media_keywords(media_id, keyword_id) VALUES (1, last_insert_rowid())")
    work = db.execute("INSERT INTO video_works(kind, title) VALUES ('movie', 'Joker')").lastrowid
    db.execute("UPDATE video_details SET work_id = ?", (work,))
    db.execute("DELETE FROM media_items WHERE id = 1")
    for table in ("photo_details", "video_details", "track_details", "audio_details",
                  "video_tracks", "collection_items", "media_keywords"):  # fmt: skip
        assert db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0, table
    # La obra no se va con su archivo: la que se queda sin archivos la borra VID 2.2 (V21)
    assert db.execute("SELECT COUNT(*) FROM video_works").fetchone()[0] == 1
    db.execute("DELETE FROM collections WHERE id = 1")
    assert db.execute("SELECT COUNT(*) FROM collections").fetchone()[0] == 0
    print("Borrado en cascada: detalles, colecciones y palabras clave (la obra se queda)")

    # 11b. Un catálogo de la versión anterior (v3) pasa a la v4 y conserva sus tracks; el
    #      contorno queda vacío hasta que se releen
    old = sqlite3.connect(":memory:")
    configure_connection(old)
    for number, script in enumerate(MIGRATIONS[:3], start=1):
        mark = f"PRAGMA application_id = {APPLICATION_ID};\n" if number == 1 else ""
        old.executescript(f"BEGIN;\n{script}\n{mark}PRAGMA user_version = {number};\nCOMMIT;")
    old.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('P', '/p')")
    old.execute(
        """INSERT INTO media_items(storage_location_id, relative_path, file_name, media_type,
               mime_type, file_size, file_mtime_ns, title)
           VALUES (1, 'r.gpx', 'r.gpx', 'track', 'application/gpx+xml', 1, 0, 'r')"""
    )
    old.execute("INSERT INTO track_details(media_id, distance_m) VALUES (1, 9876.5)")
    assert "overview" not in columns_of(old, "track_details")
    assert apply_migrations(old) == SCHEMA_VERSION
    assert old.execute("SELECT distance_m, overview FROM track_details").fetchone() == (9876.5, None)
    old.close()
    print("Migración de la v3 a la v4: los tracks se conservan, sin contorno hasta releerlos")

    # 12. Borrar una ubicación se lleva sus carpetas declaradas
    db.execute("DELETE FROM storage_locations")
    assert db.execute("SELECT COUNT(*) FROM folder_libraries").fetchone()[0] == 0

    # 13. Las funciones SQL propias están registradas: texto sin mayúsculas ni acentos y
    #     título propio (el nombre del archivo sin extensión no cuenta como título)
    assert db.execute(f"SELECT {FOLD_SQL_FUNCTION}('Añisclo')").fetchone()[0] == "anisclo"
    for title, name, own in (("IMG_0001", "IMG_0001.HEIC", None), ("Atardecer", "a.jpg", "Atardecer"),
                             (None, "a.jpg", None), ("x", None, "x")):  # fmt: skip
        got = db.execute(f"SELECT {FILE_TITLE_SQL_FUNCTION}(?, ?)", (title, name)).fetchone()[0]
        assert got == own, (title, name, got)
    db.close()

    # 14. Un catálogo v1 con datos pasa a la v2: la columna nueva vale 0 en lo que ya había
    old = sqlite3.connect(":memory:")
    configure_connection(old)
    old.executescript(
        f"BEGIN;\n{MIGRATIONS[0]}\nPRAGMA application_id = {APPLICATION_ID};\n"
        "PRAGMA user_version = 1;\nCOMMIT;"
    )
    old.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('Prueba', '/p')")
    old.execute(
        """INSERT INTO media_items(storage_location_id, relative_path, file_name,
               media_type, mime_type, file_size, file_mtime_ns, title, rating)
           VALUES (1, 'a/foto.jpg', 'foto.jpg', 'photo', 'image/jpeg', 1, 0, 'foto', 4)"""
    )
    old.commit()
    assert "metadata_edit_pending" not in columns_of(old, "media_items")
    assert apply_migrations(old) == SCHEMA_VERSION
    assert old.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    row = old.execute("SELECT rating, metadata_edit_pending FROM media_items").fetchone()
    assert row == (4, 0), row
    old.close()
    print("Migración 2: catálogo v1 al día, con 'metadata_edit_pending' = 0")

    # 15. Un catálogo v2 pasa a la v3: la dirección leída se copia a 'media_items' (sin
    #     tocar el resto de 'photo_details') y desaparece de la tabla de detalles
    old = sqlite3.connect(":memory:")
    configure_connection(old)
    old.executescript(
        f"BEGIN;\n{MIGRATIONS[0]}\n{MIGRATIONS[1]}\nPRAGMA application_id = {APPLICATION_ID};\n"
        "PRAGMA user_version = 2;\nCOMMIT;"
    )
    old.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('Prueba', '/p')")
    for name, media_type in (("con.jpg", "photo"), ("sin.jpg", "photo"), ("v.mov", "video")):
        old.execute(
            """INSERT INTO media_items(storage_location_id, relative_path, file_name,
                   media_type, mime_type, file_size, file_mtime_ns, title, latitude)
               VALUES (1, ?, ?, ?, 'x', 1, 0, 't', 42.5)""",
            (name, name, media_type),
        )
    old.execute(
        "INSERT INTO photo_details(media_id, camera_model, gps_direction) "
        "VALUES (1, 'Df', 292.47)"
    )
    old.execute("INSERT INTO photo_details(media_id, camera_model) VALUES (2, 'Z6')")
    old.commit()
    assert apply_migrations(old) == SCHEMA_VERSION
    assert old.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    rows = old.execute("SELECT file_name, gps_direction, latitude FROM media_items ORDER BY id")
    assert rows.fetchall() == [
        ("con.jpg", 292.47, 42.5), ("sin.jpg", None, 42.5), ("v.mov", None, 42.5)
    ]  # fmt: skip
    assert "gps_direction" not in columns_of(old, "photo_details")
    details = old.execute("SELECT media_id, camera_model FROM photo_details ORDER BY media_id")
    assert details.fetchall() == [(1, "Df"), (2, "Z6")]
    old.close()
    print("Migración 3: catálogo v2 al día, con la dirección en 'media_items'")

    # 16. Un catálogo v4 pasa a la v5: el registro de operaciones, vacío; sus filas se van
    #     con su elemento o con su ubicación
    old = sqlite3.connect(":memory:")
    configure_connection(old)
    for number, script in enumerate(MIGRATIONS[:4], start=1):
        mark = f"PRAGMA application_id = {APPLICATION_ID};\n" if number == 1 else ""
        old.executescript(f"BEGIN;\n{script}\n{mark}PRAGMA user_version = {number};\nCOMMIT;")
    old.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('P', '/p')")
    old.execute(
        """INSERT INTO media_items(storage_location_id, relative_path, file_name, media_type,
               mime_type, file_size, file_mtime_ns, title)
           VALUES (1, 'a.jpg', 'a.jpg', 'photo', 'image/jpeg', 1, 0, 'a')"""
    )
    old.commit()
    assert apply_migrations(old) == SCHEMA_VERSION
    assert old.execute("SELECT COUNT(*) FROM file_operations").fetchone()[0] == 0
    insert = (
        "INSERT INTO file_operations(batch_id, kind, media_id, source_location_id, source_path,"
        " target_location_id, target_path) VALUES (1, ?, 1, 1, 'a.jpg', 1, 'b.jpg')"
    )
    old.execute(insert, ("file",))
    assert rejected(old, insert, ("otra",))  # tipo desconocido
    old.execute("DELETE FROM media_items WHERE id = 1")
    assert old.execute("SELECT COUNT(*) FROM file_operations").fetchone()[0] == 0
    old.close()
    print("Migración 5: catálogo v4 al día, con el registro de operaciones (en cascada)")

    # 17. Un catálogo v5 pasa a la v6: las carpetas de sus archivos y las de encima (nunca la
    #     raíz), una vez cada una; se van con su ubicación
    old = sqlite3.connect(":memory:")
    configure_connection(old)
    for number, script in enumerate(MIGRATIONS[:5], start=1):
        mark = f"PRAGMA application_id = {APPLICATION_ID};\n" if number == 1 else ""
        old.executescript(f"BEGIN;\n{script}\n{mark}PRAGMA user_version = {number};\nCOMMIT;")
    old.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('P', '/p')")
    old.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('Q', '/q')")
    for location, path in ((1, "raiz.jpg"), (1, "2024/Viaje/Día 1/a.jpg"), (1, "2024/Viaje/b.jpg"),
                           (1, "2024b/c.jpg"), (2, "Pirineo/ruta.gpx")):  # fmt: skip
        old.execute(
            """INSERT INTO media_items(storage_location_id, relative_path, file_name, media_type,
                   mime_type, file_size, file_mtime_ns, title)
               VALUES (?, ?, 'x', 'photo', 'image/jpeg', 1, 0, 'x')""",
            (location, path),
        )
    old.commit()
    assert apply_migrations(old) == SCHEMA_VERSION
    folders = set(old.execute("SELECT storage_location_id, relative_path FROM folders"))
    assert folders == {(1, "2024"), (1, "2024/Viaje"), (1, "2024/Viaje/Día 1"), (1, "2024b"),
                       (2, "Pirineo")}, folders  # fmt: skip
    assert rejected(old, "INSERT INTO folders(storage_location_id, relative_path) VALUES (1, '')")
    assert rejected(old, "INSERT INTO folders(storage_location_id, relative_path) VALUES (1, '2024')")
    old.execute("DELETE FROM storage_locations WHERE id = 2")
    assert old.execute("SELECT COUNT(*) FROM folders WHERE storage_location_id = 2").fetchone()[0] == 0
    old.close()
    print("Migración 6: catálogo v5 al día, con las carpetas de sus archivos")

    # 18. Un catálogo v6 pasa a la v7: la tabla de las canciones, vacía (la llena el
    #     extractor de audio al releerlas); lo que ya había, igual
    old = sqlite3.connect(":memory:")
    configure_connection(old)
    for number, script in enumerate(MIGRATIONS[:6], start=1):
        mark = f"PRAGMA application_id = {APPLICATION_ID};\n" if number == 1 else ""
        old.executescript(f"BEGIN;\n{script}\n{mark}PRAGMA user_version = {number};\nCOMMIT;")
    old.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('P', '/p')")
    old.execute(
        """INSERT INTO media_items(storage_location_id, relative_path, file_name, media_type,
               mime_type, file_size, file_mtime_ns, title, rating)
           VALUES (1, 'Estopa/vino.m4a', 'vino.m4a', 'audio', 'audio/mp4', 1, 0, 'vino', 5)"""
    )
    old.commit()
    assert "audio_details" not in tables_of(old)
    assert apply_migrations(old) == SCHEMA_VERSION
    assert old.execute("SELECT COUNT(*) FROM audio_details").fetchone()[0] == 0
    assert old.execute("SELECT title, rating FROM media_items").fetchone() == ("vino", 5)
    old.execute("INSERT INTO audio_details(media_id, album) VALUES (1, 'Destrangis')")
    old.execute("DELETE FROM media_items WHERE id = 1")
    assert old.execute("SELECT COUNT(*) FROM audio_details").fetchone()[0] == 0
    old.close()
    print("Migración 7: catálogo v6 al día, con la tabla de las canciones (vacía)")

    # 18b. Un catálogo v7 pasa a la v8: los datos técnicos de los vídeos, vacíos (los llena
    #      el extractor de vídeo al releerlos); lo que ya había, igual
    old = sqlite3.connect(":memory:")
    configure_connection(old)
    for number, script in enumerate(MIGRATIONS[:7], start=1):
        mark = f"PRAGMA application_id = {APPLICATION_ID};\n" if number == 1 else ""
        old.executescript(f"BEGIN;\n{script}\n{mark}PRAGMA user_version = {number};\nCOMMIT;")
    old.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('P', '/p')")
    old.execute(
        """INSERT INTO media_items(storage_location_id, relative_path, file_name, media_type,
               mime_type, file_size, file_mtime_ns, title, rating)
           VALUES (1, 'Joker.mkv', 'Joker.mkv', 'video', 'video/x-matroska', 1, 0, 'Joker', 4)"""
    )
    old.execute("INSERT INTO video_details(media_id, video_codec) VALUES (1, 'hvc1')")
    old.commit()
    assert "video_tracks" not in tables_of(old)
    assert apply_migrations(old) == SCHEMA_VERSION
    assert old.execute("SELECT video_codec, container, hdr FROM video_details").fetchone() == (
        "hvc1", None, None
    )
    assert old.execute("SELECT title, rating FROM media_items").fetchone() == ("Joker", 4)
    old.execute("INSERT INTO video_tracks(media_id, kind, position) VALUES (1, 'audio', 1)")
    old.execute("DELETE FROM media_items WHERE id = 1")
    assert old.execute("SELECT COUNT(*) FROM video_tracks").fetchone()[0] == 0
    old.close()
    print("Migración 8: catálogo v7 al día, con los datos técnicos de los vídeos (vacíos)")

    # 18c. Un catálogo v8 pasa a la v9: las obras, vacías (las crea VID 2.2), y los vídeos que
    #      ya había, con sus datos y sus pistas y sin obra
    old = sqlite3.connect(":memory:")
    configure_connection(old)
    for number, script in enumerate(MIGRATIONS[:8], start=1):
        mark = f"PRAGMA application_id = {APPLICATION_ID};\n" if number == 1 else ""
        old.executescript(f"BEGIN;\n{script}\n{mark}PRAGMA user_version = {number};\nCOMMIT;")
    old.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('P', '/p')")
    old.execute(
        """INSERT INTO media_items(storage_location_id, relative_path, file_name, media_type,
               mime_type, file_size, file_mtime_ns, title, rating)
           VALUES (1, 'Joker.mkv', 'Joker.mkv', 'video', 'video/x-matroska', 1, 0, 'Joker', 4)"""
    )
    old.execute("INSERT INTO video_details(media_id, video_codec, hdr) VALUES (1, 'hevc', 'HDR10')")
    old.execute("INSERT INTO video_tracks(media_id, kind, position) VALUES (1, 'audio', 1)")
    old.commit()
    assert "video_works" not in tables_of(old)
    assert apply_migrations(old) == SCHEMA_VERSION
    for table in ("video_works", "video_genres", "video_work_genres", "video_people",
                  "video_credits"):  # fmt: skip
        assert old.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0, table
    row = old.execute("SELECT video_codec, hdr, work_id, edition FROM video_details").fetchone()
    assert row == ("hevc", "HDR10", None, None), row
    assert old.execute("SELECT COUNT(*) FROM video_tracks").fetchone()[0] == 1
    assert old.execute("SELECT title, rating FROM media_items").fetchone() == ("Joker", 4)
    old.close()
    print("Migración 9: catálogo v8 al día, con las tablas de las obras (vacías)")

    # 19. Una migración que rehace una tabla (AUD 2.3): mientras se migra, las claves
    #     foráneas están desactivadas y lo que cuelga de la tabla se conserva; después se
    #     vuelven a activar. Una migración que deja referencias rotas se deshace entera, y
    #     las que ya había no impiden migrar
    def migrate_with(conn: sqlite3.Connection, extra: str) -> int:
        """'apply_migrations' con una migración más, de prueba (detrás de las de verdad)."""
        global MIGRATIONS, SCHEMA_VERSION
        real = MIGRATIONS
        MIGRATIONS, SCHEMA_VERSION = (*real, extra), len(real) + 1
        try:
            return apply_migrations(conn)
        finally:
            MIGRATIONS, SCHEMA_VERSION = real, len(real)

    def rebuild(conn: sqlite3.Connection, table: str) -> str:
        """Rehacer una tabla como dice SQLite: crear otra, copiar, borrar y renombrar."""
        create = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)
        ).fetchone()[0]
        return (
            f"{create.replace(table, f'{table}_new', 1)};\n"
            f"INSERT INTO {table}_new SELECT * FROM {table};\n"
            f"DROP TABLE {table};\n"
            f"ALTER TABLE {table}_new RENAME TO {table};"
        )

    def catalog_with_photo() -> sqlite3.Connection:
        """Un catálogo al día con una foto, sus detalles y una colección que la tiene."""
        conn = sqlite3.connect(":memory:")
        configure_connection(conn)
        apply_migrations(conn)
        conn.execute("INSERT INTO storage_locations(id, name, absolute_path) VALUES (1, 'L', '/l')")
        conn.execute(
            """INSERT INTO media_items(id, storage_location_id, relative_path, file_name,
                   media_type, mime_type, file_size, file_mtime_ns, title)
               VALUES (1, 1, 'a.jpg', 'a.jpg', 'photo', 'image/jpeg', 1, 0, 'a')"""
        )
        conn.execute("INSERT INTO photo_details(media_id) VALUES (1)")
        conn.execute("INSERT INTO collections(id, name, kind) VALUES (1, 'C', 'static')")
        conn.execute("INSERT INTO collection_items(collection_id, media_id) VALUES (1, 1)")
        conn.commit()
        return conn

    def counts(conn: sqlite3.Connection) -> tuple[int, ...]:
        """Filas de la ubicación, la foto, sus detalles y la colección."""
        tables = ("storage_locations", "media_items", "photo_details", "collection_items")
        return tuple(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables)

    def foreign_keys_on(conn: sqlite3.Connection) -> bool:
        """True si la conexión tiene las claves foráneas activas."""
        return conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    # Rehacer la ubicación conserva la foto, sus detalles y la colección; la cascada sigue
    old = catalog_with_photo()
    assert migrate_with(old, rebuild(old, "storage_locations")) == SCHEMA_VERSION + 1
    assert counts(old) == (1, 1, 1, 1), counts(old)
    assert foreign_keys_on(old) and not old.in_transaction
    old.execute("DELETE FROM storage_locations WHERE id = 1")
    assert counts(old) == (0, 0, 0, 0), counts(old)
    old.close()

    # Una migración que deja referencias rotas (con las claves desactivadas, un DELETE no
    # borra en cascada) se deshace: el catálogo queda como estaba
    old = catalog_with_photo()
    try:
        migrate_with(old, "DELETE FROM storage_locations;")
    except sqlite3.IntegrityError as error:
        assert "media_items" in str(error), error
    else:
        raise AssertionError("debía deshacer una migración que deja referencias rotas")
    assert old.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert counts(old) == (1, 1, 1, 1), counts(old)
    assert foreign_keys_on(old) and not old.in_transaction
    old.close()

    # Una referencia rota que ya estaba (de un fallo antiguo) no impide migrar
    old = catalog_with_photo()
    old.execute("PRAGMA foreign_keys = OFF")
    old.execute("INSERT INTO photo_details(media_id) VALUES (99)")
    old.commit()
    old.execute("PRAGMA foreign_keys = ON")
    assert migrate_with(old, rebuild(old, "storage_locations")) == SCHEMA_VERSION + 1
    assert counts(old) == (1, 1, 2, 1), counts(old)
    old.close()
    print("Migración que rehace una tabla: sin borrar en cascada; si rompe algo, se deshace")

    print("Autoprueba finalizada correctamente.")
