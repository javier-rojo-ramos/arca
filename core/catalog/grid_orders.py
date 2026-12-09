"""Órdenes de la cuadrícula: por qué campo y en qué dirección se ordenan las tarjetas.

Este módulo NO depende de Qt: es Python puro.

Dos piezas:
    - 'SORT_FIELDS': el registro de campos por los que se puede ordenar (clave estable,
      texto del desplegable y columnas de 'media_items'). Es la ÚNICA lista: el
      desplegable de la barra inferior y el SQL salen de aquí.
    - 'GridOrder(field, descending)': un orden concreto. Es inmutable y valida la clave al
      crearse, así que lo que llega a 'order_by_sql' es siempre un campo conocido (nunca
      se interpola en el SQL un texto que venga de fuera).

Cómo se usa:
    order = GridOrder("captured_at", descending=True)
    sql = order_by_sql(order)          # para el ORDER BY de 'media_queries.fetch_grid_rows'
    state = order.to_state()           # para guardarlo en el estado del módulo (JSON)
    order = GridOrder.from_state(state, NAME_ORDER)   # al recuperarlo

Reglas del ORDER BY (ver 'order_by_sql'):
    - Los NULL van SIEMPRE al final, también en descendente (un archivo sin fecha de
      captura no tiene por qué aparecer el primero al invertir el orden).
    - Desempate por nombre e id, en la MISMA dirección: así el orden es estable (varias
      fotos con la misma fecha no bailan entre consultas) y la flecha invierte la lista
      exactamente.
    - Salvo en los campos de la música ('SortField.reverse_first_only'): la flecha invierte
      solo el primer criterio; el resto (año, álbum, disco, pista y el desempate) va
      siempre hacia arriba. «Año ↓»: los discos más recientes primero, cada uno con sus
      pistas en orden (decidido por el autor el 26/11/2026).
    - Los textos de la música se comparan sin mayúsculas ni acentos ('SortColumn.folded',
      con la función SQL 'arca_fold'), como las secciones «Artistas» y «Años»: «Álvaro»
      va entre «Alberto» y «Ana», no detrás de la Z.
    - Los campos de Vídeo (VID 3.2), como los de la música: el título (el de ordenar, si lo
      tiene) y el año de la obra ('video_works', por 'video_details.work_id'; sin obra, el
      título del archivo) y la resolución (ancho × alto). Detrás, siempre hacia arriba, el
      sitio de cada archivo en su obra: así los de una obra van juntos y en orden (los
      episodios por temporada y número, los especiales al final; las partes; de las
      versiones, primero la que no tiene marca: como dentro de una obra en «Títulos»).
      Los artículos cuentan («El Padrino», en la E) y los números se comparan como texto.

Añadir un campo: una línea en '_FIELD_LIST'. Si ordena por una columna de una tabla de
detalles ('track_details', 'photo_details'...), se dice en 'SortColumn.table': sale como
una subconsulta por la clave primaria, sin JOIN (como en las colecciones inteligentes).
Las claves son las de las colecciones inteligentes ('smart_fields.py') cuando existen.

No todos los campos valen para todos los módulos: 'COMMON_SORT_FIELDS' son los de cualquier
archivo (los que ofrecen el Catálogo e Imagen), 'TRACK_SORT_FIELDS', los del módulo Tracks,
'VIDEO_SORT_FIELDS', los de Vídeo, y 'AUDIO_SORT_FIELDS', los de Música.

1.5.0 Los campos de Vídeo (VID 3.2; acordados con el autor el 09/12/2026): «Título» y «Año»
      de la obra y «Resolución»; 'VIDEO_SORT_FIELDS' (sin «Hora de captura», como en
      Música) sustituye a 'VIDEO_AUDIO_SORT_FIELDS', y 'VIDEO_TITLE_ORDER', el de partida.
1.4.0 «Tasa de bits» en Música (MUS 2.3; pedido por el autor el 26/11/2026: la tasa no es
      columna de «Metadatos», y así se ven las canciones de mejor y de peor calidad).
1.3.0 Los campos de la música (MUS 2.2): «Artista» (artista del álbum o, sin él, el
      artista; año, álbum, disco y pista), «Álbum», «Año» y «Título»; 'AUDIO_SORT_FIELDS' y
      'ARTIST_ORDER' (el de partida de Música). 'SortColumn.expression' (una expresión
      propia) y 'folded' (sin mayúsculas ni acentos); 'SortField.reverse_first_only'.
1.2.0 'VIDEO_AUDIO_SORT_FIELDS': los de los módulos Vídeo y Audio (los comunes y «Duración»).
1.1.0 Campos de los tracks: «Distancia», «Desnivel positivo» (de 'track_details') y
      «Duración»; 'SortColumn.table'; 'COMMON_SORT_FIELDS' y 'TRACK_SORT_FIELDS' (docs/MOD_TRACKS.md,
      paso 4.2).

1.0.1 Textos como en las colecciones inteligentes: «Extensión» y «Fecha de importación».
1.0.0 Primera versión (07/11/2026): seis campos, con dirección; sustituye a
      'media_queries.GRID_ORDERS'.

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.grid_orders
"""

__version__ = "1.5.0"
__all__ = [
    "ARTIST_ORDER",
    "AUDIO_SORT_FIELDS",
    "CAPTURE_TIME_ORDER",
    "COMMON_SORT_FIELDS",
    "NAME_ORDER",
    "SORT_FIELDS",
    "TRACK_SORT_FIELDS",
    "VIDEO_SORT_FIELDS",
    "VIDEO_TITLE_ORDER",
    "GridOrder",
    "SortColumn",
    "SortField",
    "order_by_sql",
]

# Librerías estándar
from dataclasses import dataclass
from typing import Any

# Módulos del proyecto
from core.catalog.catalog_schema import FOLD_SQL_FUNCTION


@dataclass(frozen=True, slots=True)
class SortColumn:
    """Una columna de 'media_items' (o de una tabla de detalles) dentro del orden de un campo.

    Attributes:
        name: Nombre de la columna (sin alias: 'order_by_sql' le pone 'm.'). Con
            'expression', solo la nombra (no se repite en el desempate).
        table: Tabla de detalles en la que está (1:1 con 'media_items' por 'media_id':
            'track_details'...); None = en 'media_items'.
        nocase: Comparar sin distinguir mayúsculas (texto).
        nullable: La columna puede ser NULL: se añade 'IS NULL' delante para mandarlos
            al final.
        expression: Una expresión SQL propia en lugar de la columna, con '{alias}' donde va
            el alias de 'media_items'. Sale siempre de '_FIELD_LIST', nunca de fuera.
        folded: Comparar sin mayúsculas ni acentos ('arca_fold'; mejor que 'nocase', que
            solo entiende las letras inglesas).
    """

    name: str
    nocase: bool = False
    nullable: bool = False
    table: str | None = None
    expression: str | None = None
    folded: bool = False


@dataclass(frozen=True, slots=True)
class SortField:
    """Un campo por el que se puede ordenar la cuadrícula.

    Attributes:
        key: Clave estable (se guarda en settings.json): 'captured_at', 'file_name'...
        label: Texto del desplegable.
        columns: Columnas por las que ordena, de más a menos importante (un campo puede
            tener varias: artista, álbum y pista).
        reverse_first_only: La flecha invierte solo la primera columna; las demás y el
            desempate van siempre hacia arriba (los de la música: las pistas, en orden).
    """

    key: str
    label: str
    columns: tuple[SortColumn, ...]
    reverse_first_only: bool = False


# Desempate común a todos los campos (orden estable)
_TIEBREAK = (SortColumn("file_name", nocase=True), SortColumn("id"))

# Las columnas de la música (MUS 2.2). El artista es el del álbum o, si la canción no lo
# tiene, el suyo: la MISMA expresión que el campo 'audio_album_artist' de 'smart_fields'
# (lo comprueba la autoprueba), con la que se agrupan las secciones «Artistas» y «Años»
_ALBUM_ARTIST_SQL = (
    "COALESCE(NULLIF((SELECT d.album_artist FROM audio_details AS d "
    "WHERE d.media_id = {alias}.id), ''), {alias}.creator)"
)
_ALBUM_ARTIST = SortColumn("album_artist", nullable=True, expression=_ALBUM_ARTIST_SQL, folded=True)
_YEAR = SortColumn("content_created_at", nullable=True)
_ALBUM = SortColumn("album", nullable=True, table="audio_details", folded=True)
_DISC = SortColumn("disc_number", nullable=True, table="audio_details")
_TRACK = SortColumn("track_number", nullable=True, table="audio_details")

# Las columnas de Vídeo (VID 3.2). La obra de un archivo, por 'video_details.work_id'
_WORK_JOIN = (
    "FROM video_details AS d JOIN video_works AS w ON w.id = d.work_id "
    "WHERE d.media_id = {alias}.id"
)
# El título: el de ordenar («Padrino, El»), si lo tiene; si no, el de la obra; sin obra, el
# del archivo ('media_items.title', nunca NULL)
_VIDEO_TITLE = SortColumn(
    "video_title",
    expression=(
        f"COALESCE((SELECT COALESCE(NULLIF(w.sort_title, ''), w.title) {_WORK_JOIN}), "
        "{alias}.title)"
    ),
    folded=True,
)
_VIDEO_YEAR = SortColumn("video_year", nullable=True, expression=f"(SELECT w.year {_WORK_JOIN})")
# Los píxeles (ancho × alto, ya girados): 4K, Full HD, HD... aunque el recorte varíe
_RESOLUTION = SortColumn(
    "video_resolution", nullable=True, expression="{alias}.width * {alias}.height"
)
# El sitio del archivo en su obra (como '_file_order' de 'work_rows.py'): la obra (dos con
# el mismo título y año no se mezclan); los episodios por temporada y número, con los
# especiales (temporada 0) detrás; las partes; de las versiones, primero la que no tiene
# marca. Lo que no tiene el dato, detrás ('nullable'): una película entre episodios, al final
_FILE_IN_WORK: tuple[SortColumn, ...] = (
    SortColumn("work_id", nullable=True, table="video_details"),
    SortColumn(
        "is_special",
        nullable=True,
        expression=(
            "(SELECT d.season_number = 0 FROM video_details AS d WHERE d.media_id = {alias}.id)"
        ),
    ),
    SortColumn("season_number", nullable=True, table="video_details"),
    SortColumn("episode_number", nullable=True, table="video_details"),
    SortColumn("part_number", nullable=True, table="video_details"),
    SortColumn(
        "has_edition",
        nullable=True,
        expression=(
            "(SELECT COALESCE(d.edition, '') <> '' FROM video_details AS d "
            "WHERE d.media_id = {alias}.id)"
        ),
    ),
)

# Registro de campos, en el orden del desplegable
_FIELD_LIST: tuple[SortField, ...] = (
    # Hora de captura (EXIF; hora local), como la de Lightroom. Sin ella (aún sin leer
    # sus metadatos, o sin EXIF), al final
    SortField("captured_at", "Hora de captura",
              (SortColumn("content_created_at", nullable=True),)),
    SortField("file_name", "Nombre", (SortColumn("file_name", nocase=True),)),
    # Por la extensión (ya normalizada en minúsculas): JPG, DNG, MP4... juntos
    SortField("file_extension", "Extensión",
              (SortColumn("file_extension", nullable=True),)),
    SortField("file_size", "Tamaño", (SortColumn("file_size"),)),
    # 'file_mtime_ns' es la fecha de modificación del archivo según el sistema
    SortField("file_modified_at", "Fecha de modificación", (SortColumn("file_mtime_ns"),)),
    # Cuándo entró en el catálogo (la «Hora de adición» de Lightroom)
    SortField("added_at", "Fecha de importación", (SortColumn("added_at"),)),
    # --- Tracks GPS (claves y textos de 'smart_fields.py'). Sin el dato, al final
    SortField("track_distance", "Distancia",
              (SortColumn("distance_m", nullable=True, table="track_details"),)),
    SortField("track_gain", "Desnivel positivo",
              (SortColumn("elevation_gain_m", nullable=True, table="track_details"),)),
    # Segundos entre el primer y el último punto (también la de un vídeo o una canción)
    SortField("duration", "Duración", (SortColumn("duration", nullable=True),)),
    # --- Música (claves de 'smart_fields.py' cuando existen). La flecha invierte solo el
    # primer criterio: cada disco, con sus pistas en orden
    # Artista: la discografía de cada uno, por año (como la sección «Artistas»)
    SortField("audio_album_artist", "Artista", (_ALBUM_ARTIST, _YEAR, _ALBUM, _DISC, _TRACK),
              reverse_first_only=True),
    SortField("audio_album", "Álbum", (_ALBUM, _ALBUM_ARTIST, _DISC, _TRACK),
              reverse_first_only=True),
    SortField("audio_year", "Año", (_YEAR, _ALBUM_ARTIST, _ALBUM, _DISC, _TRACK),
              reverse_first_only=True),
    SortField("title", "Título", (SortColumn("title", folded=True),)),
    # La media de los VBR; hacia arriba, la peor calidad primero
    SortField("audio_bitrate", "Tasa de bits",
              (SortColumn("bitrate", nullable=True, table="audio_details"),)),
    # --- Vídeo (VID 3.2). Como en la música, la flecha invierte solo el primer criterio:
    # cada obra, con sus archivos en orden
    SortField("video_title", "Título", (_VIDEO_TITLE, _VIDEO_YEAR, *_FILE_IN_WORK),
              reverse_first_only=True),
    SortField("video_year", "Año", (_VIDEO_YEAR, _VIDEO_TITLE, *_FILE_IN_WORK),
              reverse_first_only=True),
    SortField("video_resolution", "Resolución",
              (_RESOLUTION, _VIDEO_TITLE, _VIDEO_YEAR, *_FILE_IN_WORK), reverse_first_only=True),
)  # fmt: skip

SORT_FIELDS: dict[str, SortField] = {field.key: field for field in _FIELD_LIST}

# Los campos que valen para cualquier archivo, en el orden del desplegable (los del
# Catálogo y de Imagen)
COMMON_SORT_FIELDS: tuple[str, ...] = (
    "captured_at", "file_name", "file_extension", "file_size", "file_modified_at", "added_at",
)  # fmt: skip

# Los del módulo Tracks: primero lo propio de un recorrido (su fecha es la hora de salida)
TRACK_SORT_FIELDS: tuple[str, ...] = (
    "captured_at", "track_distance", "track_gain", "duration",
    "file_name", "file_size", "file_modified_at", "added_at",
)  # fmt: skip

# Los de Vídeo (VID 3.2; acordados con el autor el 09/12/2026): primero los de la obra y
# del vídeo; sin «Hora de captura» (en una película es la fecha del archivo, no la de la
# obra), como en Música
VIDEO_SORT_FIELDS: tuple[str, ...] = (
    "video_title", "video_year", "duration", "video_resolution",
    "file_name", "file_extension", "file_size", "file_modified_at", "added_at",
)  # fmt: skip

# Los de Música (decidido por el autor el 26/11/2026): primero los de las canciones; sin
# «Hora de captura» (en una canción es el año: «Año») ni «Pista» suelta (con varios álbumes
# juntaría todas las pistas 1; dentro de un álbum ya la ordena «Álbum»)
AUDIO_SORT_FIELDS: tuple[str, ...] = (
    "audio_album_artist", "audio_album", "audio_year", "title", "duration", "audio_bitrate",
    "file_name", "file_extension", "file_size", "file_modified_at", "added_at",
)  # fmt: skip


@dataclass(frozen=True, slots=True)
class GridOrder:
    """Un orden de la cuadrícula: campo y dirección.

    Se puede comparar ('==') para no recargar si no ha cambiado.

    Attributes:
        field: Clave de 'SORT_FIELDS'.
        descending: True = de mayor a menor (Z-A, lo más reciente primero...).

    Raises:
        ValueError: Si 'field' no está en 'SORT_FIELDS'.
    """

    field: str
    descending: bool = False

    def __post_init__(self) -> None:
        if self.field not in SORT_FIELDS:
            raise ValueError(f"Campo de orden desconocido: {self.field!r}")

    @property
    def label(self) -> str:
        """Texto del campo para la interfaz."""
        return SORT_FIELDS[self.field].label

    def reversed(self) -> "GridOrder":
        """El mismo campo en la dirección contraria (lo que hace el botón de la flecha)."""
        return GridOrder(self.field, not self.descending)

    def to_state(self) -> dict[str, Any]:
        """Lo que se guarda en JSON (estado del módulo)."""
        return {"field": self.field, "descending": self.descending}

    @classmethod
    def from_state(cls, state: object, default: "GridOrder") -> "GridOrder":
        """Recupera un orden guardado con 'to_state'.

        Tolera datos incompletos o de otra versión: si el campo ya no existe o el estado
        no se entiende, devuelve 'default'.
        """
        if not isinstance(state, dict):
            return default
        field = state.get("field")
        if not isinstance(field, str) or field not in SORT_FIELDS:
            return default
        return cls(field, state.get("descending") is True)


# Órdenes de partida de los módulos (paso 2)
NAME_ORDER = GridOrder("file_name")
CAPTURE_TIME_ORDER = GridOrder("captured_at")
# El de Música: por artista (así un álbum elegido en la barra sale por disco y pista)
ARTIST_ORDER = GridOrder("audio_album_artist")
# El de Vídeo: por título (así los archivos de una obra salen juntos y en orden)
VIDEO_TITLE_ORDER = GridOrder("video_title")


def order_by_sql(order: GridOrder, alias: str = "m") -> str:
    """Devuelve la cláusula ORDER BY (sin 'ORDER BY') de un orden.

    Args:
        order: Orden (ya validado al crearse).
        alias: Alias de 'media_items' en la consulta.

    Ejemplo: «Hora de captura» descendente ->
        m.content_created_at IS NULL, m.content_created_at DESC,
        m.file_name COLLATE NOCASE DESC, m.id DESC
    """
    field = SORT_FIELDS[order.field]
    direction = " DESC" if order.descending else ""
    columns = field.columns
    # El desempate no repite columnas del campo (el nombre ya ordena por nombre)
    names = {column.name for column in columns}
    parts = []
    for index, column in enumerate((*columns, *(c for c in _TIEBREAK if c.name not in names))):
        if column.expression is not None:
            qualified = column.expression.format(alias=alias)
        elif column.table is None:
            qualified = f"{alias}.{column.name}"
        else:
            # De una tabla de detalles: subconsulta por su clave primaria (sin JOIN). Los
            # nombres salen de '_FIELD_LIST', nunca de fuera
            qualified = (
                f"(SELECT d.{column.name} FROM {column.table} AS d WHERE d.media_id = {alias}.id)"
            )
        if column.nullable:
            # 'X IS NULL' vale 0 o 1 y va siempre ascendente: los NULL, al final
            parts.append(f"{qualified} IS NULL")
        if column.folded:
            qualified = f"{FOLD_SQL_FUNCTION}({qualified})"
        collate = " COLLATE NOCASE" if column.nocase else ""
        # En la música, solo el primer criterio sigue a la flecha
        column_direction = "" if field.reverse_first_only and index > 0 else direction
        parts.append(f"{qualified}{collate}{column_direction}")
    return ", ".join(parts)


if __name__ == "__main__":
    # Autoprueba con una base de datos en memoria.
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.grid_orders
    import sqlite3

    from core.catalog.catalog_schema import apply_migrations, configure_connection

    # Validación: un campo desconocido no se puede ni crear
    try:
        GridOrder("id; DROP TABLE media_items")
        raise AssertionError("debía rechazar un campo desconocido")
    except ValueError:
        pass

    # SQL generado
    assert order_by_sql(NAME_ORDER) == "m.file_name COLLATE NOCASE, m.id"
    assert order_by_sql(GridOrder("captured_at", descending=True)) == (
        "m.content_created_at IS NULL, m.content_created_at DESC, "
        "m.file_name COLLATE NOCASE DESC, m.id DESC"
    )
    assert order_by_sql(GridOrder("file_size"), alias="x").startswith("x.file_size, x.file_name")

    # Estado guardado: ida y vuelta, y tolerancia a lo que no se entiende
    order = GridOrder("added_at", descending=True)
    assert GridOrder.from_state(order.to_state(), NAME_ORDER) == order
    for bad in (None, [], {}, {"field": "ya_no_existe"}, {"field": 3}):
        assert GridOrder.from_state(bad, NAME_ORDER) == NAME_ORDER, bad
    assert GridOrder.from_state({"field": "file_size", "descending": "sí"}, NAME_ORDER) == (
        GridOrder("file_size")
    )  # solo True cuenta como descendente
    assert order.reversed() == GridOrder("added_at") and order.reversed().reversed() == order
    assert CAPTURE_TIME_ORDER.label == "Hora de captura"

    # Todos los campos existen en el esquema y la consulta funciona en las dos direcciones
    db = sqlite3.connect(":memory:")
    configure_connection(db)
    apply_migrations(db)
    db.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('P', '/tmp/p')")
    items = (  # nombre, extensión, tamaño, mtime, captura
        ("b.jpg", "jpg", 30, 2, "2021-01-01 08:00:00"),
        ("A.dng", "dng", 10, 3, None),
        ("c.mp4", "mp4", 20, 1, "2019-01-01 08:00:00"),
    )
    for name, ext, size, mtime, captured in items:
        db.execute(
            "INSERT INTO media_items(storage_location_id, relative_path, file_name, title, "
            "file_extension, media_type, mime_type, file_size, file_mtime_ns, "
            "content_created_at) VALUES (1, ?, ?, ?, ?, 'photo', 'image/jpeg', ?, ?, ?)",
            (name, name, name, ext, size, mtime, captured),
        )

    def names(order: GridOrder) -> list[str]:
        sql = f"SELECT m.file_name FROM media_items AS m ORDER BY {order_by_sql(order)}"
        return [r[0] for r in db.execute(sql)]

    for key, sort_field in SORT_FIELDS.items():
        up, down = names(GridOrder(key)), names(GridOrder(key, descending=True))
        assert len(up) == 3, key
        # Sin NULL: invertir es exactamente la lista al revés (salvo en los de la música, que
        # solo invierten su primer criterio; aquí, todo NULL: se prueban abajo)
        if key != "captured_at" and not sort_field.reverse_first_only:
            assert down == up[::-1], (key, up, down)
    assert names(NAME_ORDER) == ["A.dng", "b.jpg", "c.mp4"]  # sin distinguir mayúsculas
    assert names(GridOrder("file_extension")) == ["A.dng", "b.jpg", "c.mp4"]
    assert names(GridOrder("file_size")) == ["A.dng", "c.mp4", "b.jpg"]
    assert names(GridOrder("file_modified_at", descending=True)) == ["A.dng", "b.jpg", "c.mp4"]
    # Sin hora de captura, al final en las dos direcciones
    assert names(CAPTURE_TIME_ORDER) == ["c.mp4", "b.jpg", "A.dng"]
    assert names(CAPTURE_TIME_ORDER.reversed()) == ["b.jpg", "c.mp4", "A.dng"]
    # Fecha de importación: todas iguales en la prueba (CURRENT_TIMESTAMP) -> desempata por nombre
    assert names(GridOrder("added_at")) == ["A.dng", "b.jpg", "c.mp4"]

    # Las listas por módulo solo nombran campos que existen, sin repetir
    for keys in (COMMON_SORT_FIELDS, TRACK_SORT_FIELDS, VIDEO_SORT_FIELDS, AUDIO_SORT_FIELDS):
        assert set(keys) <= set(SORT_FIELDS) and len(set(keys)) == len(keys), keys
    assert not {"track_distance", "track_gain", "duration"} & set(COMMON_SORT_FIELDS)
    assert ARTIST_ORDER.field in AUDIO_SORT_FIELDS and "captured_at" not in AUDIO_SORT_FIELDS
    assert VIDEO_TITLE_ORDER.field in VIDEO_SORT_FIELDS and "captured_at" not in VIDEO_SORT_FIELDS

    # Campos de los tracks: de 'track_details' (subconsulta) y la duración; sin dato, al final
    assert order_by_sql(GridOrder("track_distance", descending=True)) == (
        "(SELECT d.distance_m FROM track_details AS d WHERE d.media_id = m.id) IS NULL, "
        "(SELECT d.distance_m FROM track_details AS d WHERE d.media_id = m.id) DESC, "
        "m.file_name COLLATE NOCASE DESC, m.id DESC"
    )
    ids = {name: media_id for media_id, name in db.execute("SELECT id, file_name FROM media_items")}
    db.execute("UPDATE media_items SET duration = 3600 WHERE file_name = 'c.mp4'")
    db.execute("UPDATE media_items SET duration = 60 WHERE file_name = 'A.dng'")
    for name, distance, gain in (("b.jpg", 12000.0, 300.0), ("c.mp4", 5000.0, 900.0)):
        db.execute(
            "INSERT INTO track_details(media_id, distance_m, elevation_gain_m) VALUES (?, ?, ?)",
            (ids[name], distance, gain),
        )
    assert names(GridOrder("track_distance")) == ["c.mp4", "b.jpg", "A.dng"]
    assert names(GridOrder("track_distance", descending=True)) == ["b.jpg", "c.mp4", "A.dng"]
    assert names(GridOrder("track_gain", descending=True)) == ["c.mp4", "b.jpg", "A.dng"]
    assert names(GridOrder("duration")) == ["A.dng", "c.mp4", "b.jpg"]
    assert names(GridOrder("duration", descending=True)) == ["c.mp4", "A.dng", "b.jpg"]

    # --- Música. El artista agrupa como la sección «Artistas»: la misma expresión SQL que
    # el campo de las colecciones inteligentes
    from core.catalog.smart_fields import FIELDS

    assert _ALBUM_ARTIST_SQL.format(alias="m") == FIELDS["audio_album_artist"].column
    db.execute("DELETE FROM media_items")

    def song(name: str, artist: str | None, album: str | None, year: int | None,
             disc: int | None, track: int | None, album_artist: str | None = None) -> None:  # fmt: skip
        media_id = db.execute(
            "INSERT INTO media_items(storage_location_id, relative_path, file_name, title, "
            "file_extension, media_type, mime_type, file_size, file_mtime_ns, creator, "
            "content_created_at) VALUES (1, ?, ?, ?, 'mp3', 'audio', 'audio/mpeg', 1, 1, ?, ?)",
            (name, name, name, artist, f"{year}-01-01 00:00:00" if year else None),
        ).lastrowid
        db.execute(
            "INSERT INTO audio_details(media_id, album, album_artist, disc_number, track_number) "
            "VALUES (?, ?, ?, ?, ?)",
            (media_id, album, album_artist, disc, track),
        )

    # Los nombres de archivo NO siguen las pistas: así se ve que ordena por disco y pista
    song("z1.mp3", "Estopa", "Destrangis", 2001, None, 1)
    song("a2.mp3", "Estopa", "Destrangis", 2001, None, 2)
    song("m1.mp3", "Estopa", "Estopa Grandes Éxitos", 2003, 1, 1)
    song("b2.mp3", "Estopa", "Estopa Grandes Éxitos", 2003, 2, 1)  # el disco 2, detrás
    song("k1.mp3", "Dick Dale", "BSO Pulp Fiction", 1994, None, 1, album_artist="0 Varios")
    song("c2.mp3", "Kool", "BSO Pulp Fiction", 1994, None, 2, album_artist="0 Varios")
    song("y1.mp3", "Álvaro", "Raro", None, None, 1)  # con acento: entre «Alberto» y «Ana»
    song("x1.mp3", "Alberto", "Alba", 2010, None, 1)
    song("w1.mp3", "Ana", "Mezclas", 2010, None, 1)
    song("n1.mp3", None, None, None, None, None)  # sin nada: al final

    artist = ["k1.mp3", "c2.mp3", "x1.mp3", "y1.mp3", "w1.mp3",
              "z1.mp3", "a2.mp3", "m1.mp3", "b2.mp3", "n1.mp3"]  # fmt: skip
    assert names(ARTIST_ORDER) == artist, names(ARTIST_ORDER)
    # La flecha invierte solo el artista: cada disco sigue con sus pistas en orden, y lo que
    # no tiene artista, al final
    assert names(ARTIST_ORDER.reversed()) == [
        "z1.mp3", "a2.mp3", "m1.mp3", "b2.mp3", "w1.mp3", "y1.mp3", "x1.mp3",
        "k1.mp3", "c2.mp3", "n1.mp3",
    ], names(ARTIST_ORDER.reversed())  # fmt: skip
    assert names(GridOrder("audio_album")) == [
        "x1.mp3", "k1.mp3", "c2.mp3", "z1.mp3", "a2.mp3", "m1.mp3", "b2.mp3", "w1.mp3",
        "y1.mp3", "n1.mp3",
    ], names(GridOrder("audio_album"))  # fmt: skip
    # Año: los más recientes primero, cada álbum en su orden; sin año, al final
    assert names(GridOrder("audio_year", descending=True)) == [
        "x1.mp3", "w1.mp3", "m1.mp3", "b2.mp3", "z1.mp3", "a2.mp3", "k1.mp3", "c2.mp3",
        "y1.mp3", "n1.mp3",
    ], names(GridOrder("audio_year", descending=True))  # fmt: skip
    assert names(GridOrder("title"))[:3] == ["a2.mp3", "b2.mp3", "c2.mp3"]  # el título, aquí el nombre
    # Tasa de bits: sin el dato (aquí, todas salvo dos), al final en las dos direcciones
    db.execute("UPDATE audio_details SET bitrate = 320000 WHERE media_id = "
               "(SELECT id FROM media_items WHERE file_name = 'w1.mp3')")
    db.execute("UPDATE audio_details SET bitrate = 128000 WHERE media_id = "
               "(SELECT id FROM media_items WHERE file_name = 'x1.mp3')")
    by_bitrate = names(GridOrder("audio_bitrate"))
    by_bitrate_desc = names(GridOrder("audio_bitrate", descending=True))
    assert by_bitrate[:2] == ["x1.mp3", "w1.mp3"] and by_bitrate[-1] == "z1.mp3", by_bitrate
    assert by_bitrate_desc[:2] == ["w1.mp3", "x1.mp3"] and by_bitrate_desc[-1] == "a2.mp3"
    assert "arca_fold(" in order_by_sql(ARTIST_ORDER) and "DESC" not in order_by_sql(ARTIST_ORDER)

    # --- Vídeo (VID 3.2): el título y el año de la obra, la resolución; cada obra, junta y
    # en su orden. Los nombres de archivo NO siguen ese orden: así se ve que no ordena por ellos
    db.execute("DELETE FROM media_items")

    def work(title: str, year: int | None, sort_title: str | None = None) -> int:
        return db.execute(
            "INSERT INTO video_works(kind, title, year, sort_title) VALUES ('movie', ?, ?, ?)",
            (title, year, sort_title),
        ).lastrowid

    def movie(name: str, work_id: int | None, size: tuple[int, int] | None = None,
              title: str | None = None, **place: Any) -> None:  # fmt: skip
        """Un vídeo con su obra y su sitio en ella (temporada, episodio, parte, versión)."""
        width, height = size or (None, None)
        media_id = db.execute(
            "INSERT INTO media_items(storage_location_id, relative_path, file_name, title, "
            "file_extension, media_type, mime_type, file_size, file_mtime_ns, width, height) "
            "VALUES (1, ?, ?, ?, 'mkv', 'video', 'video/x-matroska', 1, 1, ?, ?)",
            (name, name, title or name, width, height),
        ).lastrowid
        columns = {"work_id": work_id, **place}
        db.execute(
            f"INSERT INTO video_details(media_id, {', '.join(columns)}) "
            f"VALUES (?{', ?' * len(columns)})",
            (media_id, *columns.values()),
        )

    bb, padrino, ben_hur = work("Breaking Bad", 2008), work("El Padrino 1", 1972), work("Ben-Hur", 1959)
    dune_old, dune_new = work("Dune", 1984), work("Dune", 2021)
    faro = work("El Faro", 2019, sort_title="Faro, El")  # el título de ordenar manda
    movie("BB especial.mkv", bb, season_number=0, episode_number=1)  # los especiales, detrás
    movie("Breaking_Bad_1x02.mkv", bb, season_number=1, episode_number=2)
    movie("bb pilot.mkv", bb, season_number=1, episode_number=1)
    movie("El Padrino 1 - 4K HDR.mkv", padrino, (3840, 2160), edition="4K HDR")
    movie("El Padrino 1.mkv", padrino, (1920, 1080))  # sin marca: delante de su versión
    movie("Ben-Hur CD2.avi", ben_hur, part_number=2)
    movie("Ben-Hur CD1.avi", ben_hur, part_number=1)
    movie("Dune 2021.mkv", dune_new, (1920, 800))
    movie("Dune 1984.mkv", dune_old)  # el mismo título: por año, sin mezclarse
    movie("El Faro.avi", faro, (1280, 720))
    movie("Álvaro.mkv", None, title="Ábaco")  # sin obra: el título del archivo, sin acento

    by_title = [
        "Álvaro.mkv", "Ben-Hur CD1.avi", "Ben-Hur CD2.avi", "bb pilot.mkv",
        "Breaking_Bad_1x02.mkv", "BB especial.mkv", "Dune 1984.mkv", "Dune 2021.mkv",
        "El Padrino 1.mkv", "El Padrino 1 - 4K HDR.mkv", "El Faro.avi",
    ]  # fmt: skip
    assert names(VIDEO_TITLE_ORDER) == by_title, names(VIDEO_TITLE_ORDER)
    # La flecha invierte solo el título: cada obra, con sus archivos en orden
    assert names(VIDEO_TITLE_ORDER.reversed()) == [
        "El Faro.avi", "El Padrino 1.mkv", "El Padrino 1 - 4K HDR.mkv", "Dune 1984.mkv",
        "Dune 2021.mkv", "bb pilot.mkv", "Breaking_Bad_1x02.mkv", "BB especial.mkv",
        "Ben-Hur CD1.avi", "Ben-Hur CD2.avi", "Álvaro.mkv",
    ], names(VIDEO_TITLE_ORDER.reversed())  # fmt: skip
    # Año: sin él (aquí, el que no tiene obra), al final en las dos direcciones
    assert names(GridOrder("video_year")) == [
        "Ben-Hur CD1.avi", "Ben-Hur CD2.avi", "El Padrino 1.mkv", "El Padrino 1 - 4K HDR.mkv",
        "Dune 1984.mkv", "bb pilot.mkv", "Breaking_Bad_1x02.mkv", "BB especial.mkv",
        "El Faro.avi", "Dune 2021.mkv", "Álvaro.mkv",
    ], names(GridOrder("video_year"))  # fmt: skip
    assert names(GridOrder("video_year", descending=True)) == [
        "Dune 2021.mkv", "El Faro.avi", "bb pilot.mkv", "Breaking_Bad_1x02.mkv",
        "BB especial.mkv", "Dune 1984.mkv", "El Padrino 1.mkv", "El Padrino 1 - 4K HDR.mkv",
        "Ben-Hur CD1.avi", "Ben-Hur CD2.avi", "Álvaro.mkv",
    ], names(GridOrder("video_year", descending=True))  # fmt: skip
    # Resolución: por los píxeles; sin tamaño, al final y por título
    without_size = [
        "Álvaro.mkv", "Ben-Hur CD1.avi", "Ben-Hur CD2.avi", "bb pilot.mkv",
        "Breaking_Bad_1x02.mkv", "BB especial.mkv", "Dune 1984.mkv",
    ]  # fmt: skip
    sized = ["El Faro.avi", "Dune 2021.mkv", "El Padrino 1.mkv", "El Padrino 1 - 4K HDR.mkv"]
    assert names(GridOrder("video_resolution")) == sized + without_size
    assert names(GridOrder("video_resolution", descending=True)) == sized[::-1] + without_size
    assert "arca_fold(COALESCE((SELECT COALESCE(NULLIF(w.sort_title, ''), w.title)" in (
        order_by_sql(VIDEO_TITLE_ORDER)
    )

    print("Autoprueba finalizada correctamente.")
