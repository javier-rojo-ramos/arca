"""Las obras del módulo Vídeo: crearlas a partir de los nombres y enlazar con ellas los archivos.

Este módulo NO depende de Qt. Las funciones que tocan la base de datos reciben la conexión como
primer parámetro (para 'CatalogDatabaseManager.execute_async') y NO hacen 'commit': lo hace quien
las llama.

Una obra (una película, una serie, un documental...: docs/MOD_VIDEO.md §2 y §10) tiene su ficha
en 'video_works' y uno o varios archivos, cada uno con su 'video_details.work_id'. Las obras no
las crea el usuario: salen de los nombres de los archivos ('core/video/name_parser.py'), con las
reglas de §10.1, acordadas con el autor el 07/12/2026 y el 08/12/2026 (V17 y V20):

    - Un episodio va a la obra de su serie: el mismo nombre de serie (sin mayúsculas ni acentos)
      y el mismo año, si lo dice.
    - Una película con año, a la obra con el mismo título y el mismo año, esté donde esté (sus
      versiones y sus copias).
    - Las partes sin año ('CD1', 'Parte 2'), a la obra con el mismo título en la misma carpeta.
    - Una versión sin año ('El Padrino 1 - 4K HDR'), a la única obra con ese título (V20); y al
      revés, un archivo sin año ni marca de versión, a la única obra con su título que solo
      tenga versiones. Si hay varias con ese título, no se junta (se hará a mano).
    - Lo demás, su propia obra: las películas del autor no llevan año, así que dos con el mismo
      nombre en dos carpetas son dos obras.
    Una obra se reconoce por los nombres de sus archivos, no por su título (cambiará al editarlo o
    al descargar la ficha): un episodio nuevo encuentra su serie aunque su título haya cambiado.
    Se mira la ruta completa (con la carpeta de la ubicación): la serie puede ser la carpeta que se
    añadió al catálogo ('D:/Series/Lucky' con 'S01E02.mkv' dentro).

Cuándo (decidido con el autor el 08/12/2026, VID 2.2; 'refresh_video_works'):
    - Solo se enlazan los archivos de la biblioteca Vídeos que aún no tienen obra: el nombre se
      lee una vez, al entrar en Vídeos. Renombrado o movido, un archivo sigue en su obra, y lo
      corregido a mano no se pisa nunca.
    - Un archivo que sale de Vídeos (a Imagen, o sin biblioteca) se suelta de su obra, con lo que
      se leyó de su nombre; si vuelve, se enlaza otra vez.
    - Una obra que se queda sin archivos se borra, y una persona sin créditos, también (V21,
      'delete_orphan_works'); los géneros se conservan.
Lo lanza 'classify_and_link_videos' al abrir el catálogo y al terminar de leer los metadatos,
justo después de clasificar los vídeos sin biblioteca: un episodio nuevo que se copia en la
carpeta de su serie entra en ella al sincronizar la carpeta (la sincronización lee sus metadatos
y, al terminar, se enlaza). Y 'set_library_and_link', al cambiar la biblioteca a mano (menú
«Biblioteca»), en la misma transacción. Las operaciones que quitan archivos del catálogo
('media_removal.py', que usa también 'folder_removal.py', y 'missing_items.py') llaman a
'delete_orphan_works' al borrar las filas (VID 2.2b).

El tipo de la obra ('core/video/kinds.py'; V16) se deduce al crearla y se cambia a mano con
'set_work_kind' (menú «Tipo de vídeo» de la cuadrícula, VID 2.3): es de la obra, así que
cambiarlo en un episodio lo cambia en toda su serie. Lo cambiado a mano queda marcado en
'edited_mask' ('EDITED_KIND'), para que la descarga de la ficha (VID 7) no lo pise.

Lo que cada archivo guarda de su nombre al enlazarlo (en 'video_details'): la temporada, el
primer y el último episodio (el último, solo si son varios: 'S01E01E02'), el título del episodio,
la parte y la versión. La obra nueva, el título y el año del nombre y el tipo: serie si tiene
episodios; si no, película ('kinds.default_kind'; V16). El extractor nunca escribe estas
columnas: el procesador solo actualiza las que devuelve él.

Uso:
    result = classify_and_link_videos(conn)      # al abrir y tras leer los metadatos
    result.classified, result.works.summary()
    change = set_library_and_link(conn, ids, "image")    # menú «Biblioteca»: LibraryChange
    changes = set_work_kind(conn, ids, "documentary")    # menú «Tipo de vídeo»
    works = fetch_file_works(conn, ids)          # la obra de cada archivo (la cuadrícula)
    delete_orphan_works(conn)                    # tras quitar archivos del catálogo
    plan_links(pending, linked)                  # solo las reglas, sin base de datos

Diagnóstico (solo lee: los nombres de una carpeta o un catálogo, en solo lectura):
    python -m core.catalog.video_works "D:\\VIDEOS"            # cómo se agruparían sus vídeos
    python -m core.catalog.video_works "...\\catalogo.db"      # las obras de un catálogo

1.4.0 'FileWork' y 'fetch_file_works': la obra de cada archivo, con lo suyo en ella (las
      filas de la cuadrícula la traen: VID 3.4a); 'LibraryChange.works' (la obra entera)
      en lugar de 'work_kinds' (solo su tipo).
1.3.0 'set_library_and_link' devuelve un 'LibraryChange': lo de 'set_library' y el tipo de
      la obra de esos vídeos (None = sin obra), para poner al día las tarjetas cargadas (el
      menú «Tipo de vídeo» no se enteraba del cambio de biblioteca; 08/12/2026).
1.2.0 'set_work_kind': el tipo, a mano, con su bit en 'edited_mask' ('EDITED_KIND'); los
      tipos, de 'core/video/kinds.py' (fuera 'KIND_MOVIE' y 'KIND_SERIES'); el diagnóstico,
      con el tipo en español (08/12/2026; paso VID 2.3).
1.1.0 'set_library_and_link': cambiar la biblioteca a mano suelta o enlaza los archivos en
      el momento (08/12/2026; paso VID 2.2b).
1.0.0 Primera versión (08/12/2026; docs/MOD_VIDEO.md, paso VID 2.2a).

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.video_works
"""

__version__ = "1.4.0"
__all__ = [
    "EDITED_KIND",
    "FileWork",
    "LibraryChange",
    "LinkedFile",
    "PlannedWork",
    "VideoFile",
    "VideosRefreshed",
    "WorksUpdate",
    "classify_and_link_videos",
    "delete_orphan_works",
    "fetch_file_works",
    "plan_links",
    "refresh_video_works",
    "set_library_and_link",
    "set_work_kind",
]

# Librerías estándar
import sqlite3
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field

# Librerías de terceros
from loguru import logger

# Módulos del proyecto
from core.catalog.catalog_schema import fold_text
from core.catalog.libraries import Library, classify_pending_videos, set_library
from core.video.kinds import default_kind, is_known_kind, kind_label
from core.video.name_parser import VideoName, parse_video_path

# Los bits de 'video_works.edited_mask': los campos de la ficha cambiados a mano, que una
# descarga (VID 7) no pisa. Uno por campo; un campo nuevo, un bit más, sin migración (los de
# la ficha llegarán con su edición, en VID 6.2). Nunca se cambia el de uno que ya existe
EDITED_KIND = 1 << 0

# Cuántos 'id' van en cada consulta (por debajo del límite de parámetros de SQLite)
_CHUNK = 500


@dataclass(frozen=True, slots=True)
class VideoFile:
    """Un vídeo de la biblioteca Vídeos sin obra: su 'id' y su ruta completa."""

    media_id: int
    path: str


@dataclass(frozen=True, slots=True)
class LinkedFile:
    """Un vídeo de la biblioteca Vídeos que ya tiene obra: su 'id', su ruta y su obra."""

    media_id: int
    path: str
    work_id: int


@dataclass(slots=True, eq=False)
class PlannedWork:
    """Una obra que recibe archivos sin obra: una que ya existe o una nueva.

    'eq=False': cada obra es ella misma (dos obras nuevas con el mismo título son dos).

    Attributes:
        work_id: La obra del catálogo; None = una obra nueva.
        title: El título de la obra nueva (el del nombre de su primer archivo).
        year: Su año, si el nombre lo dice.
        kind: Su tipo, el deducido ('kinds.default_kind'): el de una obra del catálogo puede
            ser otro (cambiado a mano), pero de una que ya existe no se usa.
        files: Los archivos que se le enlazan ahora, con lo leído de su nombre.
        has_unmarked: Si alguno de sus archivos (también de los ya enlazados) no lleva marca de
            versión: un archivo sin marca solo se junta con una obra que no tenga ninguno.
    """

    work_id: int | None
    title: str
    year: int | None
    kind: str
    files: list[tuple[int, VideoName]] = field(default_factory=list)
    has_unmarked: bool = False


@dataclass(frozen=True, slots=True)
class WorksUpdate:
    """Lo que ha hecho 'refresh_video_works' (False si nada)."""

    linked: int = 0  # archivos enlazados con su obra
    created: int = 0  # obras nuevas (entre los enlazados)
    unlinked: int = 0  # archivos soltados de su obra (han salido de Vídeos)
    deleted: int = 0  # obras borradas (sin archivos)

    def __bool__(self) -> bool:
        return bool(self.linked or self.unlinked or self.deleted)

    def summary(self) -> str:
        """Una línea para el registro."""
        return (
            f"{self.linked} archivos enlazados ({self.created} obras nuevas), "
            f"{self.unlinked} soltados, {self.deleted} obras borradas"
        )


@dataclass(frozen=True, slots=True)
class FileWork:
    """La obra de un archivo, con lo suyo en ella: lo que la cuadrícula necesita de la obra
    (el menú «Tipo de vídeo», el texto de la tarjeta, VID 3.4b; y, para agrupar por obra,
    VID 3.5, su 'id'). Lo de la obra es común a todos sus archivos; lo demás, de cada uno.

    Attributes:
        work_id: 'video_works.id'.
        kind: Su tipo ('core/video/kinds.py').
        title: Su título (el de la obra, no el del archivo: V15).
        year: Su año, si se sabe.
        season: La temporada del archivo, si es un episodio (0 = especiales).
        episode: Su (primer) episodio.
        episode_end: Su último episodio, si son varios ('S01E01E02').
        episode_title: El título del episodio.
        part: Su parte («CD1», «Parte 2»).
        edition: Su versión («4K HDR»).
    """

    work_id: int
    kind: str
    title: str
    year: int | None = None
    season: int | None = None
    episode: int | None = None
    episode_end: int | None = None
    episode_title: str | None = None
    part: int | None = None
    edition: str | None = None


@dataclass(frozen=True, slots=True)
class LibraryChange:
    """Lo que ha hecho 'set_library_and_link': para poner al día las tarjetas cargadas."""

    # Lo de 'set_library': 'id' -> (biblioteca nueva o None, 1 si es manual)
    libraries: dict[int, tuple[str | None, int]]
    # La obra de esos mismos vídeos, ya puestas al día las obras (None = sin obra)
    works: dict[int, FileWork | None]


@dataclass(frozen=True, slots=True)
class VideosRefreshed:
    """Lo que ha hecho 'classify_and_link_videos'."""

    classified: int  # vídeos sin biblioteca que se han clasificado
    works: WorksUpdate


# -------------------------------------------------------------------------------------------------
# Las reglas (sin base de datos)
# -------------------------------------------------------------------------------------------------


def _folder_key(path: str) -> str:
    """La carpeta de un archivo, para comparar (sin mayúsculas ni acentos)."""
    folder = path.replace("\\", "/").rpartition("/")[0]
    return fold_text(folder) or ""


def _keys(name: VideoName, path: str) -> list[tuple[object, ...]]:
    """Las claves por las que un archivo encuentra su obra (ver la cabecera del módulo).

    Un archivo sin año que no es un episodio ni una parte no tiene clave: se busca por su
    título ('_find'), con la regla de las versiones (V20).
    """
    title = fold_text(name.title) or ""
    if name.is_episode:
        return [("series", title, name.year)]
    if name.year is not None:
        return [("film", title, name.year)]
    if name.part is not None:
        return [("part", _folder_key(path), title)]
    return []


@dataclass(slots=True)
class _WorkIndex:
    """Las obras conocidas (las del catálogo y las nuevas), por sus claves y por su título."""

    by_key: dict[tuple[object, ...], list[PlannedWork]] = field(
        default_factory=lambda: defaultdict(list)
    )
    # Las obras sin episodios, por el título de sus archivos (para las versiones sin año)
    by_title: dict[str, list[PlannedWork]] = field(default_factory=lambda: defaultdict(list))

    def add(self, work: PlannedWork, name: VideoName, path: str) -> None:
        """Apunta que un archivo es de una obra: sus claves y su título llevan a ella."""
        for key in _keys(name, path):
            if work not in self.by_key[key]:
                self.by_key[key].append(work)
        if not name.is_episode:
            titled = self.by_title[fold_text(name.title) or ""]
            if work not in titled:
                titled.append(work)
        if name.edition is None:
            work.has_unmarked = True

    def find(self, name: VideoName, path: str) -> PlannedWork | None:
        """La obra de un archivo, si hay una sola posible; None = ninguna o varias."""
        keys = _keys(name, path)
        if keys:
            candidates = self.by_key.get(keys[0], [])
            return candidates[0] if len(candidates) == 1 else None
        # Sin año (V20): una versión, con la única obra con ese título; un archivo sin marca,
        # con la única obra con ese título si solo tiene versiones
        candidates = self.by_title.get(fold_text(name.title) or "", [])
        if len(candidates) != 1:
            return None
        if name.edition is None and candidates[0].has_unmarked:
            return None
        return candidates[0]


def plan_links(
    pending: Sequence[VideoFile], linked: Sequence[LinkedFile] = ()
) -> list[PlannedWork]:
    """Qué obra le toca a cada archivo sin obra, con las reglas de la cabecera.

    Args:
        pending: Los archivos sin obra.
        linked: Los que ya tienen obra: por sus nombres se reconocen las obras del catálogo.

    Returns:
        Las obras que reciben archivos (las del catálogo, con su 'work_id', y las nuevas, sin
        él), en el orden en que reciben el primero; cada una con sus archivos nuevos.
    """
    index = _WorkIndex()
    existing: dict[int, PlannedWork] = {}
    for file in linked:
        name = parse_video_path(file.path)
        work = existing.get(file.work_id)
        if work is None:
            kind = default_kind(name.is_episode)
            work = existing[file.work_id] = PlannedWork(file.work_id, name.title, name.year, kind)
        index.add(work, name, file.path)

    # Primero los archivos sin marca de versión: así una versión encuentra su obra aunque lleguen
    # a la vez («El Padrino 1» antes que «El Padrino 1 - 4K HDR»); después, por la ruta (los
    # episodios, en orden: el título de la serie sale del primero)
    named = sorted(
        ((file, parse_video_path(file.path)) for file in pending),
        key=lambda item: (item[1].edition is not None, item[0].path),
    )
    planned: list[PlannedWork] = []
    for file, name in named:
        work = index.find(name, file.path)
        if work is None:
            title = name.title or file.path.replace("\\", "/").rpartition("/")[2]
            kind = default_kind(name.is_episode)
            work = PlannedWork(None, title, name.year, kind)
        if not work.files:
            planned.append(work)
        work.files.append((file.media_id, name))
        index.add(work, name, file.path)
    return planned


def _file_columns(name: VideoName) -> tuple[object, ...]:
    """Lo que guarda un archivo de su nombre al enlazarlo, en el orden de '_LINK_SQL'.

    Lo que no cabe en el esquema (un episodio 0, una parte 0) se queda vacío: un valor raro de
    un nombre no debe hacer fallar el paso entero.
    """
    season = name.season if name.season is not None and name.season >= 0 else None
    episodes = [number for number in name.episodes if number > 0]
    first = episodes[0] if episodes else None
    last = episodes[-1] if len(episodes) > 1 else None
    part = name.part if name.part is not None and name.part > 0 else None
    return season, first, last, name.episode_title, part, name.edition


# -------------------------------------------------------------------------------------------------
# En el catálogo
# -------------------------------------------------------------------------------------------------

# Los vídeos de una biblioteca, con su obra o sin ella, y su ruta completa
_FILES_SQL = """
SELECT m.id, l.absolute_path, m.relative_path, d.work_id
  FROM media_items AS m
  JOIN storage_locations AS l ON l.id = m.storage_location_id
  LEFT JOIN video_details AS d ON d.media_id = m.id
 WHERE m.library = ? AND d.work_id IS {}
"""

# Enlazar un archivo: crea su fila de detalles si aún no la tiene (no se han leído sus
# metadatos) y no toca el resto de sus columnas (las del extractor)
_LINK_SQL = """
INSERT INTO video_details(media_id, work_id, season_number, episode_number, episode_end,
                          episode_title, part_number, edition)
VALUES (?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(media_id) DO UPDATE SET
    work_id = excluded.work_id, season_number = excluded.season_number,
    episode_number = excluded.episode_number, episode_end = excluded.episode_end,
    episode_title = excluded.episode_title, part_number = excluded.part_number,
    edition = excluded.edition
"""


def _full_path(root: str, relative_path: str) -> str:
    """La ruta completa de un archivo ('/' como separador, como 'relative_path')."""
    root = root.replace("\\", "/").rstrip("/")
    return f"{root}/{relative_path}"


def _unlink_outside_videos(conn: sqlite3.Connection) -> int:
    """Suelta de su obra los archivos que ya no son de Vídeos, con lo leído de su nombre."""
    cursor = conn.execute(
        """UPDATE video_details
              SET work_id = NULL, season_number = NULL, episode_number = NULL,
                  episode_end = NULL, episode_title = NULL, part_number = NULL, edition = NULL
            WHERE work_id IS NOT NULL
              AND media_id IN (SELECT id FROM media_items WHERE library IS NOT ?)""",
        (Library.VIDEO.value,),
    )
    return cursor.rowcount


def delete_orphan_works(conn: sqlite3.Connection) -> int:
    """Borra las obras que se han quedado sin archivos y las personas sin créditos (V21).

    Con la obra se van sus géneros y sus créditos (en cascada); los géneros se conservan. Una
    sola función para todo lo que quita archivos (docs/MOD_VIDEO.md §10.5): las obras sin
    archivo creadas a propósito (VID 10) serán una condición más aquí. No hace 'commit'.

    Returns:
        Cuántas obras se han borrado.
    """
    works = conn.execute(
        """DELETE FROM video_works
            WHERE NOT EXISTS (SELECT 1 FROM video_details AS d WHERE d.work_id = video_works.id)"""
    ).rowcount
    conn.execute(
        """DELETE FROM video_people
            WHERE NOT EXISTS (SELECT 1 FROM video_credits AS c
                               WHERE c.person_id = video_people.id)"""
    )
    return works


def refresh_video_works(conn: sqlite3.Connection) -> WorksUpdate:
    """Pone al día las obras: suelta lo que salió de Vídeos, enlaza lo nuevo y borra las vacías.

    Solo se enlazan los archivos de Vídeos sin obra (ver la cabecera del módulo). Si no hay
    ninguno, no se lee ningún nombre. No hace 'commit'.
    """
    unlinked = _unlink_outside_videos(conn)
    library = Library.VIDEO.value
    pending = [
        VideoFile(media_id, _full_path(root, relative))
        for media_id, root, relative, _work in conn.execute(_FILES_SQL.format("NULL"), (library,))
    ]
    linked = created = 0
    if pending:
        existing = [
            LinkedFile(media_id, _full_path(root, relative), work_id)
            for media_id, root, relative, work_id in conn.execute(
                _FILES_SQL.format("NOT NULL"), (library,)
            )
        ]
        for work in plan_links(pending, existing):
            work_id = work.work_id
            if work_id is None:
                work_id = conn.execute(
                    "INSERT INTO video_works(kind, title, year) VALUES (?, ?, ?)",
                    (work.kind, work.title, work.year),
                ).lastrowid
                created += 1
            conn.executemany(
                _LINK_SQL,
                ((media_id, work_id, *_file_columns(name)) for media_id, name in work.files),
            )
            linked += len(work.files)
    deleted = delete_orphan_works(conn)
    return WorksUpdate(linked=linked, created=created, unlinked=unlinked, deleted=deleted)


def classify_and_link_videos(conn: sqlite3.Connection) -> VideosRefreshed:
    """Clasifica los vídeos sin biblioteca y, después, pone al día las obras de Vídeos.

    Se llama al abrir el catálogo y al terminar de leer los metadatos (en ese orden: un vídeo
    que se acaba de clasificar en Vídeos se enlaza en la misma pasada). No hace 'commit'.
    """
    classified = classify_pending_videos(conn)
    return VideosRefreshed(classified, refresh_video_works(conn))


def set_library_and_link(
    conn: sqlite3.Connection, media_ids: Sequence[int], library: str | None
) -> LibraryChange:
    """Cambia la biblioteca a mano ('set_library') y pone al día las obras en el momento.

    Un vídeo que sale de Vídeos se suelta de su obra (y la obra que se queda sin archivos se
    borra); uno que entra se enlaza. Sin esperar a la siguiente lectura de metadatos, que
    quizá no llegue. No hace 'commit'.

    Returns:
        Lo que ha cambiado: la biblioteca (lo de 'set_library') y la obra de esos vídeos,
        que también cambia (entran en una obra o salen de ella): las tarjetas cargadas la
        necesitan (el menú «Tipo de vídeo»).
    """
    changed = set_library(conn, media_ids, library)
    if not changed:
        return LibraryChange({}, {})
    update = refresh_video_works(conn)
    if update:
        logger.info(f"Obras de Vídeo (biblioteca cambiada a mano): {update.summary()}")
    ids = list(changed)
    works = fetch_file_works(conn, ids)
    return LibraryChange(changed, {media_id: works.get(media_id) for media_id in ids})


def fetch_file_works(conn: sqlite3.Connection, media_ids: Sequence[int]) -> dict[int, FileWork]:
    """La obra de cada uno de esos archivos ('FileWork'); los que no tienen, no salen.

    Por lotes de 'id' y solo de esos archivos: 'media_queries.fetch_grid_rows' se la pide para
    los vídeos de la cuadrícula que tienen obra (más rápido que unir las tablas en cada fila).
    """
    ids = [int(media_id) for media_id in media_ids]
    works: dict[int, FileWork] = {}
    for start in range(0, len(ids), _CHUNK):
        chunk = ids[start : start + _CHUNK]
        marks = ",".join("?" * len(chunk))
        for media_id, *columns in conn.execute(
            f"""SELECT d.media_id, w.id, w.kind, w.title, w.year, d.season_number,
                       d.episode_number, d.episode_end, d.episode_title, d.part_number,
                       d.edition
                  FROM video_details AS d JOIN video_works AS w ON w.id = d.work_id
                 WHERE d.media_id IN ({marks})""",
            chunk,
        ):
            works[media_id] = FileWork(*columns)
    return works


def set_work_kind(
    conn: sqlite3.Connection, media_ids: Sequence[int], kind: str
) -> dict[int, str]:
    """Cambia a mano el tipo de las obras de esos archivos (menú «Tipo de vídeo», VID 2.3).

    El tipo es de la obra (V16): cambiarlo en un episodio lo cambia en toda su serie. Cambian
    las obras con otro tipo y las que lo tenían deducido, que quedan con él fijado (como la
    biblioteca elegida a mano, aunque sea la misma: 'libraries.set_library'): con su bit en
    'edited_mask', una descarga (VID 7) no lo pisa. Los archivos sin obra no cuentan. No hace
    'commit'.

    Returns:
        Los archivos de las obras cambiadas (también los no elegidos: los otros episodios),
        cada uno con su tipo nuevo: para poner al día las tarjetas cargadas sin recargar.

    Raises:
        ValueError: Si 'kind' no es un tipo de la lista ('core/video/kinds.py').
    """
    if not is_known_kind(kind):
        raise ValueError(f"Tipo de obra desconocido: {kind!r}")
    ids = [int(media_id) for media_id in media_ids]
    works: set[int] = set()
    for start in range(0, len(ids), _CHUNK):
        chunk = ids[start : start + _CHUNK]
        marks = ",".join("?" * len(chunk))
        works.update(
            row[0]
            for row in conn.execute(
                f"""SELECT DISTINCT work_id FROM video_details
                     WHERE work_id IS NOT NULL AND media_id IN ({marks})""",
                chunk,
            )
        )
    changed: dict[int, str] = {}
    work_ids = sorted(works)
    for start in range(0, len(work_ids), _CHUNK):
        chunk = work_ids[start : start + _CHUNK]
        marks = ",".join("?" * len(chunk))
        # RETURNING (SQLite 3.35+) dice qué obras han cambiado, sin otra consulta
        updated = [
            row[0]
            for row in conn.execute(
                f"""UPDATE video_works SET kind = ?, edited_mask = edited_mask | ?
                     WHERE id IN ({marks})
                       AND (kind IS NOT ? OR edited_mask & ? = 0)
                 RETURNING id""",
                (kind, EDITED_KIND, *chunk, kind, EDITED_KIND),
            ).fetchall()
        ]
        if updated:
            marks = ",".join("?" * len(updated))
            changed.update(
                (row[0], kind)
                for row in conn.execute(
                    f"SELECT media_id FROM video_details WHERE work_id IN ({marks})", updated
                )
            )
    return changed


# -------------------------------------------------------------------------------------------------
# Diagnóstico
# -------------------------------------------------------------------------------------------------


def _describe_file(name: VideoName) -> str:
    """Un archivo de una obra, en pocas palabras: el episodio, la parte o la versión."""
    bits: list[str] = []
    if name.is_episode:
        episodes = "-".join(f"E{number:02d}" for number in name.episodes)
        bits.append(f"S{name.season or 0:02d}{episodes}")
    if name.part is not None:
        bits.append(f"parte {name.part}")
    if name.edition is not None:
        bits.append(f"versión «{name.edition}»")
    return ", ".join(bits) or "—"


def _diagnose_folder(folder: str) -> None:
    """Cómo se agruparían en obras los vídeos de una carpeta (solo los nombres; no los abre)."""
    # Librerías estándar
    import mimetypes
    from pathlib import Path

    # Módulos del proyecto
    from core.catalog.media_detector import DEFAULT_EXTENSION_TO_TYPE
    from core.catalog.media_types import MediaType

    def is_video(path: Path) -> bool:
        known = DEFAULT_EXTENSION_TO_TYPE.get(path.suffix.lower())
        if known is not None:
            return known == MediaType.VIDEO
        return (mimetypes.guess_type(path.name)[0] or "").startswith("video/")

    paths = sorted(path.as_posix() for path in Path(folder).rglob("*") if path.is_file()
                   and is_video(path))  # fmt: skip
    works = plan_links([VideoFile(number, path) for number, path in enumerate(paths)])
    # Con episodios o sin ellos (el tipo no lo dice: V16)
    series = [work for work in works if any(name.is_episode for _id, name in work.files)]
    several = [work for work in works if work not in series and len(work.files) > 1]
    print(f"{len(paths)} vídeos -> {len(works)} obras: {len(series)} con episodios y "
          f"{len(works) - len(series)} sin ellos ({len(several)} con varios archivos)")  # fmt: skip
    for work in series:
        print(f"  Serie «{work.title}» ({work.year or 'sin año'}): {len(work.files)} episodios")
    for work in several:
        print(f"  «{work.title}» ({work.year or 'sin año'}): {len(work.files)} archivos")
        for number, name in work.files:
            print(f"      {Path(paths[number]).name}  [{_describe_file(name)}]")


def _diagnose_catalog(path: str) -> None:
    """Las obras de un catálogo, con sus archivos (en solo lectura).

    Con 'mode=ro' a secas, para poder mirarlo con la aplicación abierta; con ella cerrada,
    SQLite puede dejar junto al catálogo un '-wal' y un '-shm' vacíos, que la aplicación quita
    al cerrarlo.
    """
    # Librerías estándar
    from pathlib import Path

    conn = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)
    try:
        rows = conn.execute(
            """SELECT w.id, w.kind, w.edited_mask, w.title, w.year, m.file_name, d.season_number,
                      d.episode_number, d.episode_end, d.part_number, d.edition
                 FROM video_works AS w
                 JOIN video_details AS d ON d.work_id = w.id
                 JOIN media_items AS m ON m.id = d.media_id
                ORDER BY w.title COLLATE NOCASE, w.id, d.season_number, d.episode_number,
                         d.part_number, m.file_name"""
        ).fetchall()
        without = conn.execute(
            """SELECT COUNT(*) FROM media_items AS m
                 LEFT JOIN video_details AS d ON d.media_id = m.id
                WHERE m.library = ? AND d.work_id IS NULL""",
            (Library.VIDEO.value,),
        ).fetchone()[0]
    finally:
        conn.close()
    works: dict[int, list[tuple[object, ...]]] = defaultdict(list)
    for row in rows:
        works[row[0]].append(row)
    print(f"{len(works)} obras con {len(rows)} archivos; {without} vídeos de Vídeos sin obra")
    for files in works.values():
        _work_id, kind, edited, title, year = files[0][:5]
        kind_text = kind_label(kind) + (", a mano" if edited & EDITED_KIND else "")
        print(f"«{title}» ({kind_text}, {year or 'sin año'}): {len(files)} archivo(s)")
        if len(files) > 1:
            for *_, file_name, season, episode, last, part, edition in files:
                bits = []
                if episode is not None:
                    end = f"-E{last:02d}" if last is not None else ""
                    bits.append(f"S{season or 0:02d}E{episode:02d}{end}")
                if part is not None:
                    bits.append(f"parte {part}")
                if edition is not None:
                    bits.append(f"versión «{edition}»")
                print(f"      {file_name}  [{', '.join(bits) or '—'}]")


if __name__ == "__main__":
    # Autoprueba con una base de datos en memoria. Ejecutar desde la raíz del proyecto:
    #   python -m core.catalog.video_works
    # Con una carpeta o un catálogo ('.db'), el diagnóstico (solo lee):
    #   python -m core.catalog.video_works carpeta_o_catalogo
    import sys

    sys.stdout.reconfigure(encoding="utf-8")  # los nombres llevan acentos
    if len(sys.argv) > 1:
        target = sys.argv[1]
        if target.lower().endswith(".db"):
            _diagnose_catalog(target)
        else:
            _diagnose_folder(target)
        sys.exit(0)

    # Módulos del proyecto
    from core.catalog.catalog_schema import apply_migrations, configure_connection
    from core.video.kinds import DOCUMENTARY, MOVIE, SERIES, SPORTS

    def plan(*paths: str, linked: Sequence[LinkedFile] = ()) -> list[list[str]]:
        """Las obras que salen de unas rutas: en cada una, los nombres de sus archivos."""
        files = [VideoFile(number, path) for number, path in enumerate(paths)]
        return [
            [paths[media_id].rpartition("/")[2] for media_id, _name in work.files]
            for work in plan_links(files, linked)
        ]

    # 1. Las reglas, sin base de datos (nombres de la colección del autor y de las convenciones)
    # Las películas del autor (sin año): cada una, su obra; también dos copias con el mismo
    # nombre en dos carpetas, y las carreras de F1
    assert plan("D:/Películas/El Reino.mkv", "D:/Películas/1917.mkv", "D:/Otra/El Reino.mkv",
                "D:/F1/F1 2003 03 Brasil.mp4", "D:/F1/F1 2003 04 San Marino.mp4") == [
        ["F1 2003 03 Brasil.mp4"], ["F1 2003 04 San Marino.mp4"], ["El Reino.mkv"], ["1917.mkv"],
        ["El Reino.mkv"],
    ]  # fmt: skip
    # Las versiones sin año se juntan con la única obra con su título (V20), lleguen como lleguen
    works = plan_links([
        VideoFile(1, "D:/Películas 4K/El Padrino 1 - 4K HDR.mkv"),
        VideoFile(2, "D:/Películas/El Padrino 1.mkv"),
    ])  # fmt: skip
    assert [(w.title, w.year, w.kind, [i for i, _n in w.files]) for w in works] == [
        ("El Padrino 1", None, MOVIE, [2, 1])
    ], works
    # ...pero no si hay varias obras con ese título: se hará a mano
    assert len(plan("D:/A/El Reino.mkv", "D:/B/El Reino.mkv", "D:/C/El Reino - 4K HDR.mkv")) == 3
    # Con año: el mismo título y el mismo año, esté donde esté; otro año, otra obra
    assert plan("D:/A/Dune (2021).mkv", "D:/B/Dune (2021) - 4K HDR.mkv",
                "D:/A/Dune (1984).mkv") == [
        ["Dune (1984).mkv"], ["Dune (2021).mkv", "Dune (2021) - 4K HDR.mkv"],
    ]  # fmt: skip
    # Partes: el mismo título en la misma carpeta
    assert plan("D:/A/Ben-Hur CD1.avi", "D:/A/Ben-Hur CD2.avi", "D:/B/Ben-Hur CD1.avi") == [
        ["Ben-Hur CD1.avi", "Ben-Hur CD2.avi"], ["Ben-Hur CD1.avi"],
    ]  # fmt: skip
    # Series: los episodios, en la obra de su serie (también de otras temporadas y con el
    # nombre de la descarga); el mismo nombre con otro año, otra serie
    works = plan_links([VideoFile(n, p) for n, p in enumerate((
        "D:/Series/Lucky T2/Lucky 2x01.mkv",
        "D:/Series/Lucky T1/Lucky 1x01.mkv",
        "D:/Series/Lucky T1/Lucky 1x02-03.mkv",
        ("D:/Series/Breaking Bad - Temporada 1 Completa [BluRay Rip 1080p]/"
         "Breaking_Bad_1x01_Pilot.mkv"),
        ("D:/Series/Breaking Bad - Temporada 2 [BluRay Rip 1080p]/"
         "Breaking_Bad_2x01_Seven_Thirty-Seven.mkv"),
        "D:/Series/Doctor Who (1963)/Doctor Who S01E01.mkv",
        "D:/Series/Doctor Who (2005)/Doctor Who S01E01.mkv",
    ))])  # fmt: skip
    assert [(w.title, w.year, w.kind, len(w.files)) for w in works] == [
        ("Breaking Bad", None, SERIES, 2), ("Doctor Who", 1963, SERIES, 1),
        ("Doctor Who", 2005, SERIES, 1), ("Lucky", None, SERIES, 3),
    ], [(w.title, w.year, w.kind, len(w.files)) for w in works]  # fmt: skip
    # La serie puede ser la carpeta añadida al catálogo (se mira la ruta completa)
    assert plan_links([VideoFile(1, "D:/Series/Lucky/S01E02.mkv")])[0].title == "Lucky"
    # Lo que guarda cada archivo: varios episodios, el primero y el último; un 0, vacío
    lucky = works[-1].files
    assert [_file_columns(name) for _id, name in lucky] == [
        (1, 1, None, None, None, None), (1, 2, 3, None, None, None), (2, 1, None, None, None, None)
    ], [_file_columns(name) for _id, name in lucky]  # fmt: skip
    assert _file_columns(VideoName("X", season=1, episodes=(0,), part=0)) == (
        1, None, None, None, None, None
    )  # fmt: skip
    # Con las obras del catálogo: un episodio nuevo, a su serie (por los nombres de sus archivos:
    # el título de la obra no cuenta); una versión que llega después, a su película, y la
    # película sin marca, a la obra que solo tenía su versión
    linked = [
        LinkedFile(1, "D:/Series/Lucky T1/Lucky 1x01.mkv", 7),
        LinkedFile(2, "D:/Películas/El Padrino 1.mkv", 8),
        LinkedFile(3, "D:/Películas 4K/Joker - 4K HDR.mkv", 9),
    ]
    works = plan_links([VideoFile(n, p) for n, p in (
        (10, "D:/Series/Lucky T1/Lucky 1x08.mkv"), (11, "D:/Series/Lucky T2/Lucky 2x01.mkv"),
        (12, "D:/Películas 4K/El Padrino 1 - 4K HDR.mkv"), (14, "D:/Películas/Joker.mkv"),
    )], linked)  # fmt: skip
    assert [(w.work_id, [i for i, _n in w.files]) for w in works] == [
        (9, [14]), (7, [10, 11]), (8, [12])
    ], [(w.work_id, [i for i, _n in w.files]) for w in works]  # fmt: skip
    # ...y una copia sin marca de una película que ya tiene la suya, aparte
    works = plan_links([VideoFile(13, "D:/Otra/El Padrino 1.mkv")], linked)
    assert [(w.work_id, w.title) for w in works] == [(None, "El Padrino 1")], works
    print("Reglas: películas, versiones, partes, series y las obras que ya había")

    # 2. En el catálogo (en memoria)
    db = sqlite3.connect(":memory:")
    configure_connection(db)
    apply_migrations(db)
    # La ubicación, con '\' (como en Windows): las rutas se leen igual
    db.execute(
        "INSERT INTO storage_locations(id, name, absolute_path) VALUES (1, 'V', 'D:\\VIDEOS')"
    )

    def add(relative_path: str, library: str | None = "video", media_type: str = "video") -> int:
        """Un archivo del catálogo; devuelve su 'id'."""
        return db.execute(
            """INSERT INTO media_items(storage_location_id, relative_path, file_name, media_type,
                   mime_type, file_size, file_mtime_ns, title, library)
               VALUES (1, ?, ?, ?, 'video/x-matroska', 1, 0, 't', ?)""",
            (relative_path, relative_path.rpartition("/")[2], media_type, library),
        ).lastrowid

    def work_of(media_id: int) -> tuple[object, ...] | None:
        """La obra de un archivo y lo que guarda de su nombre."""
        return db.execute(
            """SELECT w.kind, w.title, w.year, d.season_number, d.episode_number, d.edition
                 FROM video_details AS d JOIN video_works AS w ON w.id = d.work_id
                WHERE d.media_id = ?""",
            (media_id,),
        ).fetchone()

    def count(table: str) -> int:
        return db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    # Un episodio sin biblioteca (se clasifica en Vídeos por su nombre y se enlaza en la misma
    # pasada), una película y su versión 4K (con sus datos técnicos ya leídos) y un clip de
    # Imagen, que nunca tiene obra
    episode = add("Series/Lucky T1/Lucky 1x01.mkv", library=None)
    movie = add("Películas/El Padrino 1.mkv")
    version = add("Películas 4K/El Padrino 1 - 4K HDR.mkv")
    db.execute("INSERT INTO video_details(media_id, video_codec) VALUES (?, 'av1')", (version,))
    clip = add("DCIM/IMG_0001.MOV", library="image")
    result = classify_and_link_videos(db)
    assert result == VideosRefreshed(1, WorksUpdate(linked=3, created=2)), result
    assert work_of(episode) == ("series", "Lucky", None, 1, 1, None), work_of(episode)
    assert work_of(movie) == ("movie", "El Padrino 1", None, None, None, None), work_of(movie)
    assert work_of(version) == ("movie", "El Padrino 1", None, None, None, "4K HDR")
    assert db.execute("SELECT video_codec FROM video_details WHERE media_id = ?",
                      (version,)).fetchone() == ("av1",)  # fmt: skip
    assert work_of(clip) is None
    # Otra vez: nada que hacer
    assert not refresh_video_works(db)
    print("Enlazar: un episodio recién clasificado, una película y su versión; Imagen, no")

    # Un episodio nuevo copiado en su carpeta (la pregunta del autor, 08/12/2026): entra en su
    # serie, aunque se haya cambiado el título de la obra
    db.execute("UPDATE video_works SET title = 'Lucky (la serie)' WHERE kind = 'series'")
    new_episode = add("Series/Lucky T2/Lucky 2x01.mkv")
    assert refresh_video_works(db) == WorksUpdate(linked=1), "debía ir a su serie"
    assert work_of(new_episode) == ("series", "Lucky (la serie)", None, 2, 1, None)
    # Releer el archivo (el extractor, con sus columnas) no toca su obra
    db.execute(
        "INSERT INTO video_details(media_id, video_codec) VALUES (?, 'hevc') "
        "ON CONFLICT(media_id) DO UPDATE SET video_codec = excluded.video_codec",
        (new_episode,),
    )
    assert work_of(new_episode) == ("series", "Lucky (la serie)", None, 2, 1, None)
    print("Un episodio nuevo, a su serie; releerlo no toca su obra")

    # Un archivo que sale de Vídeos se suelta (su obra sigue, con el otro); si salen los dos, la
    # obra se borra; al volver, se enlaza otra vez
    db.execute("UPDATE media_items SET library = 'image' WHERE id = ?", (version,))
    assert refresh_video_works(db) == WorksUpdate(unlinked=1)
    assert work_of(version) is None
    assert db.execute("SELECT edition FROM video_details WHERE media_id = ?",
                      (version,)).fetchone() == (None,)  # fmt: skip
    db.execute("UPDATE media_items SET library = NULL WHERE id = ?", (movie,))
    assert refresh_video_works(db) == WorksUpdate(unlinked=1, deleted=1)
    assert count("video_works") == 1  # queda Lucky
    db.execute("UPDATE media_items SET library = 'video' WHERE id IN (?, ?)", (movie, version))
    assert refresh_video_works(db) == WorksUpdate(linked=2, created=1)
    assert work_of(version) == ("movie", "El Padrino 1", None, None, None, "4K HDR")
    print("Salir de Vídeos: se suelta; la obra sin archivos se borra; al volver, se enlaza")

    # Quitar los archivos de una obra: se queda hasta 'delete_orphan_works', que se la lleva
    # con sus créditos y sus géneros (los géneros se conservan) y a las personas sin créditos
    lucky_id = db.execute(
        "SELECT work_id FROM video_details WHERE media_id = ?", (episode,)
    ).fetchone()[0]
    db.execute("INSERT INTO video_genres(id, name, name_folded) VALUES (1, 'Drama', 'drama')")
    db.execute("INSERT INTO video_work_genres(work_id, genre_id) VALUES (?, 1)", (lucky_id,))
    db.execute(
        "INSERT INTO video_people(id, name, name_folded) VALUES (1, 'A', 'a'), (2, 'B', 'b')"
    )
    db.execute("INSERT INTO video_credits(work_id, person_id, role, position) "
               "VALUES (?, 1, 'cast', 1)", (lucky_id,))  # fmt: skip
    padrino_id = db.execute("SELECT work_id FROM video_details WHERE media_id = ?",
                            (movie,)).fetchone()[0]  # fmt: skip
    db.execute("INSERT INTO video_credits(work_id, person_id, role, position) "
               "VALUES (?, 2, 'director', 1)", (padrino_id,))  # fmt: skip
    db.execute("DELETE FROM media_items WHERE id IN (?, ?)", (episode, new_episode))
    assert count("video_works") == 2  # la obra sin archivos sigue...
    assert delete_orphan_works(db) == 1  # ...hasta aquí
    assert count("video_works") == 1 and count("video_work_genres") == 0
    assert count("video_genres") == 1
    assert [row[0] for row in db.execute("SELECT name FROM video_people")] == ["B"]
    assert delete_orphan_works(db) == 0
    print("Obras sin archivos: se borran, con sus créditos; las personas sin obras, también")

    # El menú «Biblioteca» (VID 2.2b): suelta o enlaza en el momento, sin esperar a leer los
    # metadatos; devuelve lo de 'set_library' y la obra de cada uno (None = sin obra), para
    # las tarjetas cargadas
    changed = set_library_and_link(db, [movie, version], "image")
    assert changed == LibraryChange(
        {movie: ("image", 1), version: ("image", 1)}, {movie: None, version: None}
    ), changed
    assert work_of(movie) is None and work_of(version) is None
    assert count("video_works") == 0 and count("video_people") == 0  # El Padrino, con su B
    changed = set_library_and_link(db, [movie], "video")
    (padrino,) = db.execute("SELECT work_id FROM video_details WHERE media_id = ?",
                            (movie,)).fetchone()  # fmt: skip
    assert changed == LibraryChange(
        {movie: ("video", 1)}, {movie: FileWork(padrino, MOVIE, "El Padrino 1")}
    ), changed
    assert work_of(movie) == ("movie", "El Padrino 1", None, None, None, None)
    # Ya estaba: nada que hacer
    assert set_library_and_link(db, [movie], "video") == LibraryChange({}, {})
    print("Cambiar la biblioteca a mano: se suelta o se enlaza en el momento")

    # El tipo, a mano (VID 2.3): es de la obra, así que un episodio cambia su serie entera;
    # vale para muchas obras a la vez y queda marcado en 'edited_mask'
    first = add("Series/Alonso/Alonso 1x01.mkv")
    second = add("Series/Alonso/Alonso 1x02.mkv")
    race = add("F1/F1 2003 03 Brasil.mp4")
    photo = add("DCIM/IMG_0002.JPG", library="image", media_type="photo")  # sin obra
    assert refresh_video_works(db) == WorksUpdate(linked=3, created=2)

    def kind_of(media_id: int) -> tuple[object, ...]:
        """El tipo de la obra de un archivo y su 'edited_mask'."""
        return db.execute(
            """SELECT w.kind, w.edited_mask FROM video_details AS d
                 JOIN video_works AS w ON w.id = d.work_id WHERE d.media_id = ?""",
            (media_id,),
        ).fetchone()

    assert kind_of(first) == (SERIES, 0) and kind_of(race) == (MOVIE, 0)
    changed = set_work_kind(db, [first, photo], DOCUMENTARY)
    assert changed == {first: DOCUMENTARY, second: DOCUMENTARY}, changed
    assert kind_of(second) == (DOCUMENTARY, EDITED_KIND)
    # Varias obras a la vez; la que ya lo tenía fijado no cuenta
    changed = set_work_kind(db, [first, second, race, movie], SPORTS)
    assert changed == {first: SPORTS, second: SPORTS, race: SPORTS, movie: SPORTS}, changed
    assert set_work_kind(db, [race], SPORTS) == {} and set_work_kind(db, [photo], MOVIE) == {}
    # Elegir el tipo que ya tenía deducido lo fija (como la biblioteca elegida a mano); un
    # episodio nuevo entra en su serie sin tocar su tipo
    joker = add("Películas/Joker.mkv")
    third = add("Series/Alonso/Alonso 1x03.mkv")
    assert refresh_video_works(db) == WorksUpdate(linked=2, created=1)
    assert set_work_kind(db, [joker], MOVIE) == {joker: MOVIE}
    assert kind_of(joker) == (MOVIE, EDITED_KIND)
    assert kind_of(third) == (SPORTS, EDITED_KIND)
    try:
        set_work_kind(db, [race], "Documental")  # el texto, no la clave
    except ValueError:
        pass
    else:
        raise AssertionError("debía rechazar un tipo que no está en la lista")
    print("El tipo, a mano: de toda la obra, en muchas a la vez, y fijado")

    # La obra de cada archivo, para la cuadrícula (VID 3.4a): con lo suyo en ella; los que
    # no tienen obra (una foto, un 'id' que no existe) no salen
    double = add("Series/Alonso/Alonso 1x04-05.mkv")
    refresh_video_works(db)
    works = fetch_file_works(db, [first, double, joker, photo, 9999])
    assert set(works) == {first, double, joker}, works
    alonso = works[first]
    assert (alonso.kind, alonso.title, alonso.year) == (SPORTS, "Alonso", None)
    assert (alonso.season, alonso.episode, alonso.episode_end) == (1, 1, None)
    assert (works[double].work_id, works[double].episode, works[double].episode_end) == (
        alonso.work_id, 4, 5
    )  # fmt: skip
    assert works[joker] == FileWork(works[joker].work_id, MOVIE, "Joker")
    assert fetch_file_works(db, []) == {}
    db.close()
    print("La obra de cada archivo, para la cuadrícula")

    print("Autoprueba finalizada correctamente.")
