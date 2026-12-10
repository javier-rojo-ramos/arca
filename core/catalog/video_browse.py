"""Barra de Vídeo: las filas de «Tipos» y «Sin ficha», con lo que cuentan y su origen.

Este módulo NO depende de Qt. Las funciones que leen reciben la conexión SQLite como primer
parámetro (para 'CatalogDatabaseManager.execute_async') y solo leen.

    ▼ BIBLIOTECA - VÍDEOS                  ▼ TIPOS
       Todos los vídeos       80              Películas             10
       Selección rápida                       Series                 5
       Sin ficha              80              Documentales           4
                                              Eventos deportivos     3

Reglas (acordadas con el autor el 10/12/2026; docs/MOD_VIDEO.md, VID 5.1):
    - «Tipos»: los tipos de obra en el orden del menú «Tipo de vídeo» ('core/video/kinds.py'),
      solo los que tienen algún vídeo. Un tipo que no está en la lista (no debería haberlo:
      la aplicación solo guarda los suyos, 'video_works.set_work_kind') no tiene fila: su
      regla no sería válida (el campo solo admite los de la lista).
    - Lo que cuenta cada fila: las secciones propias de Vídeo («Tipos»; después «Años»,
      «Géneros»...) cuentan TÍTULOS, las tarjetas de la vista «Títulos» (la de partida): las
      obras y, aparte, cada archivo sin obra. Las comunes («Biblioteca», «Carpetas»), archivos,
      como en todos los módulos: «Sin ficha», que está en «Biblioteca», cuenta archivos. Cada
      fila lleva las dos cifras ('TitleCount'), para su texto emergente.
    - «Sin ficha»: los vídeos cuya obra no se ha identificado en internet ni se ha editado a
      mano, sin contar el tipo (el campo «Tiene ficha», 'video_has_record'; un vídeo sin obra
      tampoco tiene ficha).
    - Cada fila es una colección inteligente fija (la biblioteca y su regla), como las de
      Música ('music_browse.py'): cuenta EXACTAMENTE lo que muestra la cuadrícula al elegirla,
      y se lee con las mismas expresiones SQL que las reglas.

Uso:
    kinds = fetch_kind_rows(conn, "video")          # en segundo plano
    kinds[0].kind, kinds[0].count.titles, kinds[0].count.files
    kind_source("video", "movie"); is_kind_source(source, "video")
    fetch_no_record_count(conn, "video").files      # «Sin ficha»; su origen, no_record_source

Los textos que ve el usuario («Películas», «10 títulos · 12 archivos») no están aquí: los pone
la interfaz.

1.0.0 Primera versión (10/12/2026; docs/MOD_VIDEO.md, paso VID 5.1a).

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.video_browse
"""

__version__ = "1.0.0"
__all__ = [
    "HAS_RECORD_FIELD",
    "KIND_FIELD",
    "KindRow",
    "TitleCount",
    "count_titles",
    "fetch_kind_rows",
    "fetch_no_record_count",
    "is_kind_source",
    "kind_source",
    "no_record_source",
]

# Librerías estándar
import sqlite3
from dataclasses import dataclass

# Módulos del proyecto
from core.catalog.grid_source import GridSource, SourceKind, library_source, smart_source
from core.catalog.media_queries import source_condition
from core.catalog.media_types import MediaType
from core.catalog.smart_fields import FIELDS
from core.catalog.smart_rules import MATCH_ALL, Rule
from core.video.kinds import KINDS

# Los campos de las reglas (los de 'smart_fields': sus expresiones SQL leen las cifras)
KIND_FIELD = "video_kind"
HAS_RECORD_FIELD = "video_has_record"


@dataclass(frozen=True, slots=True)
class TitleCount:
    """Lo que cuenta una fila: sus archivos y sus títulos (las tarjetas de «Títulos»).

    Attributes:
        files: Archivos (los de la cuadrícula).
        titles: Obras, más los archivos que no tienen obra (cada uno, su tarjeta).
    """

    files: int
    titles: int


@dataclass(frozen=True, slots=True)
class KindRow:
    """Un tipo de «Tipos».

    Attributes:
        kind: Su clave ('movie'...; la de 'core/video/kinds.py').
        count: Sus archivos y sus títulos.
    """

    kind: str
    count: TitleCount


# -----------------------------------------------------------------------------
# Orígenes de las filas
# -----------------------------------------------------------------------------


def kind_source(library: str, kind: str) -> GridSource:
    """Los vídeos de un tipo de obra ('movie'...)."""
    return smart_source(Rule("library", "eq", library), Rule(KIND_FIELD, "eq", kind))


def no_record_source(library: str) -> GridSource:
    """«Sin ficha»: los vídeos cuya obra no tiene ficha (ver el docstring del módulo)."""
    return smart_source(Rule("library", "eq", library), Rule(HAS_RECORD_FIELD, "is_false"))


def is_kind_source(source: GridSource, library: str) -> bool:
    """Si un origen es el de una fila de «Tipos» de esa biblioteca (también el de un tipo
    que ahora no tiene fila: p. ej. el guardado, antes de que lleguen las cifras)."""
    rules = source.rules
    if source.kind != SourceKind.SMART or source.collection_id is not None or rules is None:
        return False
    if rules.match != MATCH_ALL or len(rules.rules) != 2:
        return False
    library_rule, kind_rule = rules.rules
    return (
        library_rule == Rule("library", "eq", library)
        and isinstance(kind_rule, Rule)
        and kind_rule.field == KIND_FIELD
        and kind_rule.operator == "eq"
        and isinstance(kind_rule.value, str)
    )


# -----------------------------------------------------------------------------
# Cifras
# -----------------------------------------------------------------------------


def count_titles(conn: sqlite3.Connection, source: GridSource) -> TitleCount:
    """Los archivos de un origen y sus títulos: las obras distintas, más cada archivo sin
    obra (como agrupa la vista «Títulos», 'work_rows.fetch_work_rows')."""
    where, params = source_condition(source)
    files, titles = conn.execute(
        f"""SELECT COUNT(*),
                   COUNT(DISTINCT vd.work_id) + COALESCE(SUM(vd.work_id IS NULL), 0)
              FROM media_items AS m
              LEFT JOIN video_details AS vd ON vd.media_id = m.id
             WHERE {where}""",  # condición de una lista cerrada ('source_condition')
        params,
    ).fetchone()
    return TitleCount(int(files), int(titles))


def fetch_no_record_count(conn: sqlite3.Connection, library: str) -> TitleCount:
    """Lo que cuenta «Sin ficha»."""
    return count_titles(conn, no_record_source(library))


def fetch_kind_rows(conn: sqlite3.Connection, library: str) -> tuple[KindRow, ...]:
    """«Tipos»: cada tipo con vídeos de la biblioteca, con sus archivos y sus obras, en el
    orden del menú (ver el docstring del módulo). Los vídeos sin obra no tienen tipo."""
    where, params = source_condition(library_source(library))
    rows = conn.execute(
        f"""SELECT {FIELDS[KIND_FIELD].column} AS kind, COUNT(*), COUNT(DISTINCT vd.work_id)
              FROM media_items AS m
              LEFT JOIN video_details AS vd ON vd.media_id = m.id
             WHERE ({where}) AND m.media_type = ?
             GROUP BY 1""",  # columnas y condición de una lista cerrada
        (*params, MediaType.VIDEO.value),
    ).fetchall()
    counts = {kind: TitleCount(int(files), int(titles)) for kind, files, titles in rows}
    return tuple(KindRow(kind.key, counts[kind.key]) for kind in KINDS if kind.key in counts)


if __name__ == "__main__":
    # Autoprueba con un catálogo en memoria. Ejecutar desde la raíz del proyecto:
    #   python -m core.catalog.video_browse
    from core.catalog.catalog_schema import apply_migrations, configure_connection
    from core.catalog.grid_source import folder_source, smart_collection_source
    from core.catalog.media_queries import count_grid_items
    from core.catalog.video_works import EDITED_KIND
    from core.video.kinds import DOCUMENTARY, MOVIE, SERIES, SPORTS

    db = sqlite3.connect(":memory:")
    configure_connection(db)
    apply_migrations(db)
    db.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('V', '/tmp/v')")

    def work(title: str, kind: str, *, provider: str | None = None, edited: int = 0) -> int:
        return db.execute(
            "INSERT INTO video_works(kind, title, provider, edited_mask) VALUES (?, ?, ?, ?)",
            (kind, title, provider, edited),
        ).lastrowid

    def video(name: str, work_id: int | None, *, library: str = "video") -> int:
        media_id = db.execute(
            "INSERT INTO media_items(storage_location_id, relative_path, file_name, title, "
            "file_extension, media_type, mime_type, file_size, file_mtime_ns, library) "
            "VALUES (1, ?, ?, ?, 'mkv', 'video', 'video/x-matroska', 1, 1, ?)",
            (name, name, name, library),
        ).lastrowid
        db.execute(
            "INSERT INTO video_details(media_id, work_id) VALUES (?, ?)", (media_id, work_id)
        )
        return media_id

    # Una serie de tres episodios (con su tipo elegido a mano: no es ficha), dos películas
    # (una con dos versiones, identificada en internet), un documental editado a mano, un
    # tipo que no está en la lista, un vídeo de Vídeos sin obra y uno del móvil (Imágenes)
    lucky = work("Lucky", SERIES, edited=EDITED_KIND)
    for episode in (1, 2, 3):
        video(f"Lucky 1x0{episode}.mkv", lucky)
    padrino = work("El Padrino", MOVIE, provider="tmdb")
    video("El Padrino.mkv", padrino)
    video("El Padrino 4K.mkv", padrino)
    faro = work("El Faro", MOVIE)
    video("El Faro.mkv", faro)
    free_solo = work("Free Solo", DOCUMENTARY, edited=EDITED_KIND | 1 << 3)
    video("Free Solo.mkv", free_solo)
    concert = work("Concierto", "concert")
    video("Concierto.mkv", concert)
    video("Suelto.mkv", None)
    video("VID_2024.mp4", None, library="image")

    # 1. «Tipos»: en el orden del menú, sin los vacíos (Eventos deportivos) ni el que no
    #    está en la lista; títulos y archivos
    kinds = fetch_kind_rows(db, "video")
    assert [(row.kind, row.count.titles, row.count.files) for row in kinds] == [
        (MOVIE, 2, 3), (SERIES, 1, 3), (DOCUMENTARY, 1, 1),
    ], kinds  # fmt: skip
    assert SPORTS not in {row.kind for row in kinds}
    assert fetch_kind_rows(db, "image") == ()  # el del móvil no tiene obra

    # 2. Cada fila cuenta exactamente lo que muestra la cuadrícula, y sus títulos son los de
    #    «Títulos» (las obras distintas)
    for row in kinds:
        source = kind_source("video", row.kind)
        assert count_grid_items(db, [source])[source] == row.count.files, row
        assert count_titles(db, source) == row.count, row

    # 3. «Sin ficha»: la serie (el tipo a mano no cuenta), El Faro, el concierto y el vídeo
    #    sin obra; no El Padrino (de internet) ni Free Solo (editado); solo de Vídeos
    no_record = fetch_no_record_count(db, "video")
    assert no_record == TitleCount(files=6, titles=4), no_record
    source = no_record_source("video")
    assert count_grid_items(db, [source])[source] == no_record.files
    # Todo Vídeos: 9 archivos en 6 títulos (5 obras y el suelto)
    assert count_titles(db, library_source("video")) == TitleCount(9, 6)

    # 4. Qué orígenes son de «Tipos»
    assert is_kind_source(kind_source("video", MOVIE), "video")
    assert is_kind_source(kind_source("video", SPORTS), "video")  # aunque no tenga fila
    assert not is_kind_source(kind_source("image", MOVIE), "video")  # otra biblioteca
    assert not is_kind_source(no_record_source("video"), "video")
    assert not is_kind_source(library_source("video"), "video")
    assert not is_kind_source(folder_source(1, ""), "video")
    assert not is_kind_source(
        smart_source(Rule("library", "eq", "video"), Rule(KIND_FIELD, "ne", MOVIE)), "video"
    )
    user_collection = smart_collection_source(7, kind_source("video", MOVIE).rules)
    assert not is_kind_source(user_collection, "video")  # una colección del usuario
    db.close()
    print("Autoprueba finalizada correctamente.")
