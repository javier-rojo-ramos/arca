"""Datos de los vídeos seleccionados, para las secciones «Vídeo» y «Ficha» del inspector.

Este módulo NO depende de Qt. Como todas las funciones que tocan la base de datos, recibe
la conexión como primer parámetro y no hace 'commit' (solo lee).

Los datos técnicos de cada vídeo los lee el extractor con ffprobe
('core/metadata/video/technical.py', VID 1.1) y están en 'video_details' (el contenedor, el
códec, los fotogramas, la profundidad de color, el HDR y las tasas), en 'media_items' (el
tamaño y la duración) y en 'video_tracks' (una fila por pista de audio y de subtítulos).
Aquí solo se LEEN y, si hay varios vídeos, se juntan:

    - Los CAMPOS del vídeo ('FIELD_KEYS'), con las reglas de
      'selection_metadata.fetch_field_values': EMPTY (ninguno tiene valor), VALUE (todos el
      mismo) o MIXED (valores distintos, o unos con valor y otros sin él: «Varios»).
    - La DURACIÓN se SUMA ('with_duration' dice cuántos la tienen).
    - Las PISTAS, por su tipo y su número («Audio 1», «Subtítulos 2»): cada columna de la
      pista ('TRACK_COLUMNS') con las mismas reglas, contando como «sin valor» los vídeos
      que no tienen esa pista. Así, con tres películas con el audio 1 en español y AC-3,
      cada una con su tasa, el idioma y el códec salen comunes y la tasa, «Varios».
    - 'read': cuántos tienen los datos técnicos leídos. Sin ffprobe, o si no entiende el
      archivo, el extractor deja todo vacío (sin contenedor ni códec): en la interfaz,
      «No disponible». Solo con todos leídos se puede decir que un vídeo sin marca HDR es
      SDR o que no tiene subtítulos.

Solo cuentan los vídeos con sus datos ya leídos por el extractor (una fila en
'video_details'); los demás 'id' se ignoran. Vale para los vídeos de cualquier biblioteca:
qué sección lo enseña lo decide la interfaz.

Claves de 'VideoStats.fields' ('FIELD_KEYS'): 'container', 'video_codec', 'dimensions'
(ancho y alto, ya girados), 'frame_rate', 'bit_depth', 'hdr', 'video_bitrate' y
'overall_bitrate'. El valor de cada una, con VALUE, es la tupla de sus columnas. Aparte,
'VideoStats.resolution_class': la clase de resolución de los vídeos (4K, FHD, HD, SD;
'core/video/resolution.py', VID 3.6), con las mismas reglas: con VALUE, (su clave,); un
vídeo sin tamaño cuenta como sin valor. Así, con tamaños distintos de la misma clase
(1920 × 800 y 1920 × 1080), la clase sale común aunque el tamaño sea «Varios».

La FICHA (VID 3.1b, 'fetch_work_stats') es lo de la obra de cada vídeo ('video_works', por
'video_details.work_id'; la de 'video_works.fetch_file_works') y lo suyo en ella, con las
mismas reglas; un vídeo sin obra cuenta como sin valor. Claves ('WORK_FIELD_KEYS'):
'title', 'kind' y 'year' (de la obra) y 'episode' (la temporada, el número, el último y el
título del episodio, juntos: solo si tiene temporada y número, como en la tarjeta), 'part' y
'edition' (del archivo).

Uso (el inspector lo lanza con 'execute_async'):
    stats = fetch_video_stats(conn, [12, 15])
    stats.count, stats.read, stats.duration_s
    stats.value("video_codec")         # FieldValue(VALUE, ('hevc',)) o MIXED o EMPTY
    for track in stats.tracks_of("audio"):
        track.position, track.present, track.value("language")

    work = fetch_work_stats(conn, [12, 15])
    work.count, work.with_work
    work.value("episode")              # FieldValue(VALUE, (1, 1, None, 'Pilot'))

1.2.0 'VideoStats.resolution_class': la clase de resolución común (VID 3.6).
1.1.0 'fetch_work_stats': la ficha de los vídeos seleccionados (VID 3.1b).
1.0.0 Primera versión (09/12/2026; docs/MOD_VIDEO.md, paso VID 3.1a).

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.video_stats
"""

__version__ = "1.2.0"
__all__ = [
    "FIELD_KEYS",
    "TRACK_COLUMNS",
    "TRACK_KINDS",
    "WORK_FIELD_KEYS",
    "TrackStats",
    "VideoStats",
    "WorkStats",
    "fetch_video_stats",
    "fetch_work_stats",
]

# Librerías estándar
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

# Módulos del proyecto
from core.catalog.media_types import MediaType
from core.catalog.selection_metadata import (
    EMPTY,
    MIXED,
    VALUE,
    FieldSource,
    FieldValue,
    fetch_field_values,
)
from core.catalog.video_works import FileWork, fetch_file_works
from core.video.resolution import resolution_class

# De dónde sale cada campo (ver 'selection_metadata': 'm.' es 'media_items' y 'video.',
# 'video_details'). Solo de los vídeos
_VIDEO = MediaType.VIDEO.value
_SOURCES: tuple[FieldSource, ...] = (
    FieldSource("container", {_VIDEO: ("video.container",)}),
    FieldSource("video_codec", {_VIDEO: ("video.video_codec",)}),
    FieldSource("dimensions", {_VIDEO: ("m.width", "m.height")}),
    FieldSource("frame_rate", {_VIDEO: ("video.frame_rate",)}),
    FieldSource("bit_depth", {_VIDEO: ("video.bit_depth",)}),
    FieldSource("hdr", {_VIDEO: ("video.hdr",)}),
    FieldSource("video_bitrate", {_VIDEO: ("video.video_bitrate",)}),
    FieldSource("overall_bitrate", {_VIDEO: ("video.overall_bitrate",)}),
)
FIELD_KEYS: tuple[str, ...] = tuple(source.key for source in _SOURCES)

# Los tipos de pista de 'video_tracks', en el orden en que se muestran
TRACK_KINDS: tuple[str, ...] = ("audio", "subtitle")
# Las columnas de cada pista que se juntan (las de 'video_tracks', sin la clave)
TRACK_COLUMNS: tuple[str, ...] = (
    "language",
    "codec",
    "profile",
    "channels",
    "sample_rate",
    "bitrate",
    "is_forced",
    "is_default",
    "title",
)

# Los campos de la ficha (VID 3.1b), en el orden de sus filas: los de la obra y los del
# archivo en ella (ver el docstring del archivo)
WORK_FIELD_KEYS: tuple[str, ...] = ("title", "kind", "year", "episode", "part", "edition")

# SQLite limita las variables de una sentencia (999 en versiones antiguas)
_CHUNK = 500


@dataclass(frozen=True, slots=True)
class TrackStats:
    """Una pista («Audio 1», «Subtítulos 2») de uno o varios vídeos, junta.

    Attributes:
        kind: 'audio' o 'subtitle'.
        position: Su número dentro de su tipo (1, 2...).
        present: Cuántos de los vídeos tienen esa pista.
        fields: Columna ('TRACK_COLUMNS') -> su valor en la selección (un vídeo sin la
            pista cuenta como sin valor: si otros la tienen, «Varios»).
    """

    kind: str
    position: int
    present: int = 0
    fields: Mapping[str, FieldValue] = field(default_factory=dict)

    def value(self, column: str) -> FieldValue:
        """El valor de una columna de la pista (vacío si no se conoce)."""
        return self.fields.get(column, FieldValue())


@dataclass(frozen=True, slots=True)
class VideoStats:
    """Los datos técnicos de uno o varios vídeos, juntos (ver el docstring del archivo).

    Attributes:
        count: Vídeos con datos (una fila en 'video_details').
        read: De ellos, cuántos tienen los datos técnicos leídos (ffprobe).
        fields: Clave del campo ('FIELD_KEYS') -> su valor en la selección.
        duration_s: Duración sumada, en segundos (None si ninguno la tiene).
        with_duration: Cuántos tienen duración.
        tracks: Las pistas de audio y después las de subtítulos, cada tipo por su número.
        resolution_class: La clase de resolución de los vídeos (con VALUE, (su clave,):
            'fhd'...; MIXED si difieren o unos no tienen tamaño).
    """

    count: int = 0
    read: int = 0
    fields: Mapping[str, FieldValue] = field(default_factory=dict)
    duration_s: float | None = None
    with_duration: int = 0
    tracks: tuple[TrackStats, ...] = ()
    resolution_class: FieldValue = field(default_factory=FieldValue)

    def value(self, key: str) -> FieldValue:
        """El valor de un campo (vacío si no se ha pedido o no hay vídeos)."""
        return self.fields.get(key, FieldValue())

    def tracks_of(self, kind: str) -> tuple[TrackStats, ...]:
        """Las pistas de un tipo ('audio' o 'subtitle'), por su número."""
        return tuple(track for track in self.tracks if track.kind == kind)


@dataclass(frozen=True, slots=True)
class WorkStats:
    """La ficha de uno o varios vídeos, junta (ver el docstring del archivo).

    Attributes:
        count: Vídeos entre los 'id' pedidos.
        with_work: De ellos, cuántos tienen obra.
        fields: Clave del campo ('WORK_FIELD_KEYS') -> su valor en la selección (con
            VALUE, la tupla de sus columnas: ('Pilot',); el episodio, (1, 1, None, 'Pilot')).
    """

    count: int = 0
    with_work: int = 0
    fields: Mapping[str, FieldValue] = field(default_factory=dict)

    def value(self, key: str) -> FieldValue:
        """El valor de un campo (vacío si no hay vídeos)."""
        return self.fields.get(key, FieldValue())


def fetch_video_stats(conn: sqlite3.Connection, media_ids: Sequence[int]) -> VideoStats:
    """Los datos técnicos, juntos, de los vídeos que haya entre esos 'id' (ver el docstring
    del archivo). Sin ninguno, un 'VideoStats' vacío ('count' = 0)."""
    ids = list(dict.fromkeys(int(media_id) for media_id in media_ids))  # sin repetidos
    videos: list[int] = []  # los que tienen sus datos leídos por el extractor
    read = 0
    duration: float | None = None
    with_duration = 0
    classes = _ColumnTally()  # la clase de resolución de cada uno
    for start in range(0, len(ids), _CHUNK):
        chunk = ids[start : start + _CHUNK]
        marks = ",".join("?" * len(chunk))
        rows = conn.execute(
            f"""SELECT m.id, m.duration,
                       d.container IS NOT NULL OR d.video_codec IS NOT NULL,
                       m.width, m.height
                  FROM media_items AS m
                  JOIN video_details AS d ON d.media_id = m.id
                 WHERE m.media_type = ? AND m.id IN ({marks})""",  # solo se interpolan '?'
            (_VIDEO, *chunk),
        )
        for media_id, row_duration, technical, width, height in rows:
            videos.append(media_id)
            found = resolution_class(width, height)
            classes.add(found.key if found is not None else None)
            read += 1 if technical else 0
            if row_duration is not None and row_duration > 0:
                with_duration += 1
                duration = row_duration if duration is None else duration + row_duration
    if not videos:
        return VideoStats()
    return VideoStats(
        count=len(videos),
        read=read,
        fields=fetch_field_values(conn, videos, _SOURCES),
        duration_s=duration,
        with_duration=with_duration,
        tracks=_fetch_tracks(conn, videos),
        resolution_class=classes.result(len(videos)),
    )


class _ColumnTally:
    """Lo visto de una columna de una pista en los vídeos: cuántos la tienen con valor y
    los valores distintos (como mucho dos: con dos ya es «Varios»)."""

    __slots__ = ("seen", "with_value")

    def __init__(self) -> None:
        self.with_value = 0
        self.seen: list[Any] = []

    def add(self, value: Any) -> None:
        if value is None:
            return
        self.with_value += 1
        if value not in self.seen and len(self.seen) < 2:
            self.seen.append(value)

    def result(self, total: int) -> FieldValue:
        """EMPTY, VALUE o MIXED, con las reglas de 'fetch_field_values'."""
        if self.with_value == 0:
            return FieldValue(EMPTY)
        if len(self.seen) > 1 or self.with_value < total:
            return FieldValue(MIXED)
        return FieldValue(VALUE, (self.seen[0],))


def _fetch_tracks(conn: sqlite3.Connection, videos: Sequence[int]) -> tuple[TrackStats, ...]:
    """Las pistas de esos vídeos, juntas por su tipo y su número (ver 'TrackStats').

    Se leen todas las filas (pocas por vídeo: con Ctrl+A en una colección de 600 películas,
    unas 3 000) y se juntan aquí: así cada columna sabe además qué vídeos no tienen la pista.
    """
    present: dict[tuple[str, int], int] = {}
    tallies: dict[tuple[str, int], dict[str, _ColumnTally]] = {}
    columns = ", ".join(TRACK_COLUMNS)
    for start in range(0, len(videos), _CHUNK):
        chunk = list(videos[start : start + _CHUNK])
        marks = ",".join("?" * len(chunk))
        rows = conn.execute(
            f"""SELECT kind, position, {columns}
                  FROM video_tracks
                 WHERE media_id IN ({marks})""",  # solo se interpolan '?' y nombres fijos
            chunk,
        )
        for kind, position, *values in rows:
            key = (kind, position)
            present[key] = present.get(key, 0) + 1
            tally = tallies.setdefault(key, {column: _ColumnTally() for column in TRACK_COLUMNS})
            for column, value in zip(TRACK_COLUMNS, values, strict=True):
                tally[column].add(value)

    total = len(videos)
    # Primero los tipos conocidos, en su orden; uno desconocido (no debería haberlo), detrás
    order = {kind: index for index, kind in enumerate(TRACK_KINDS)}
    keys = sorted(present, key=lambda key: (order.get(key[0], len(order)), key[0], key[1]))
    return tuple(
        TrackStats(
            kind=kind,
            position=position,
            present=present[(kind, position)],
            fields={column: tally.result(total) for column, tally in tallies[(kind, position)].items()},
        )
        for kind, position in keys
    )


def fetch_work_stats(conn: sqlite3.Connection, media_ids: Sequence[int]) -> WorkStats:
    """La ficha, junta, de los vídeos que haya entre esos 'id' (ver el docstring del
    archivo). Sin ninguno, un 'WorkStats' vacío ('count' = 0)."""
    ids = list(dict.fromkeys(int(media_id) for media_id in media_ids))  # sin repetidos
    videos: list[int] = []
    for start in range(0, len(ids), _CHUNK):
        chunk = ids[start : start + _CHUNK]
        marks = ",".join("?" * len(chunk))
        videos.extend(
            row[0]
            for row in conn.execute(
                f"SELECT id FROM media_items WHERE media_type = ? AND id IN ({marks})",
                (_VIDEO, *chunk),
            )
        )
    if not videos:
        return WorkStats()

    works = fetch_file_works(conn, videos)
    tallies = {key: _ColumnTally() for key in WORK_FIELD_KEYS}
    for work in works.values():
        for key, value in _work_fields(work).items():
            tallies[key].add(value)
    fields: dict[str, FieldValue] = {}
    for key, tally in tallies.items():
        result = tally.result(len(videos))
        # Cada valor ya es la tupla de sus columnas: VALUE la lleva tal cual
        fields[key] = FieldValue(VALUE, result.value[0]) if result.state == VALUE else result
    return WorkStats(count=len(videos), with_work=len(works), fields=fields)


def _work_fields(work: FileWork) -> dict[str, tuple[Any, ...] | None]:
    """Los campos de la ficha de un archivo, cada uno como la tupla de sus columnas (None
    sin valor). El episodio, solo con temporada y número (como en la tarjeta); un texto
    vacío, como sin valor."""
    episode = None
    if work.season is not None and work.episode is not None:
        episode = (work.season, work.episode, work.episode_end, work.episode_title or None)
    values: dict[str, Any] = {
        "title": work.title or None,
        "kind": work.kind or None,
        "year": work.year,
        "part": work.part,
        "edition": work.edition or None,
    }
    fields: dict[str, tuple[Any, ...] | None] = {
        key: (value,) if value is not None else None for key, value in values.items()
    }
    fields["episode"] = episode
    return fields


if __name__ == "__main__":
    # Autoprueba con una base de datos en memoria.
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.video_stats
    from core.catalog.catalog_schema import apply_migrations, configure_connection

    db = sqlite3.connect(":memory:")
    configure_connection(db)
    apply_migrations(db)
    db.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('V', '/v')")

    def add(
        media_id: int,
        media_type: str,
        details: Mapping[str, Any] | None,
        tracks: Sequence[tuple[Any, ...]] = (),
        **columns: Any,
    ) -> None:
        """Un elemento, su fila de detalles (si se da) y sus pistas: (tipo, número, idioma,
        códec, canales, tasa, forzados, predeterminada)."""
        names = "".join(f", {name}" for name in columns)
        marks = "".join(", ?" for _ in columns)
        db.execute(
            f"""INSERT INTO media_items(id, storage_location_id, relative_path, file_name,
                    title, file_extension, media_type, mime_type, file_size,
                    file_mtime_ns{names})
                VALUES (?, 1, ?, ?, ?, 'mkv', ?, 'x/x', 1, 1{marks})""",
            (media_id, f"v{media_id}", f"v{media_id}.mkv", f"v{media_id}", media_type,
             *columns.values()),
        )  # fmt: skip
        if details is not None:
            keys = "".join(f", {name}" for name in details)
            values = "".join(", ?" for _ in details)
            db.execute(
                f"INSERT INTO video_details(media_id{keys}) VALUES (?{values})",
                (media_id, *details.values()),
            )
        for kind, position, language, codec, channels, bitrate, forced, default in tracks:
            db.execute(
                """INSERT INTO video_tracks(media_id, kind, position, language, codec,
                       channels, bitrate, is_forced, is_default)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (media_id, kind, position, language, codec, channels, bitrate, forced, default),
            )

    # Datos de la muestra del autor (Skyfall y Goldeneye, VID 1.1)
    hevc = {"container": "matroska", "video_codec": "hevc", "frame_rate": 23.976}
    add(1, "video", {**hevc, "bit_depth": 10, "video_bitrate": 1836088, "overall_bitrate": 2477911},
        [("audio", 1, "es", "ac3", 6, 640000, 0, 1), ("subtitle", 1, "es", "subrip", None, None, 1, 1),
         ("subtitle", 2, "es", "subrip", None, None, 0, 0)],
        width=1916, height=800, duration=8589.957)  # fmt: skip
    add(2, "video", {**hevc, "bit_depth": 8, "video_bitrate": 1557136, "overall_bitrate": 2006909},
        [("audio", 1, "es", "ac3", 6, 448000, 0, 1), ("subtitle", 1, "es", "subrip", None, None, 0, 0)],
        width=1920, height=818, duration=7800.472)  # fmt: skip
    # 3: una película 4K HDR con dos audios; 4: un vídeo sin ffprobe (todo vacío); 5: uno
    # sin leer todavía (sin 'video_details'); 6: una foto
    add(3, "video", {"container": "matroska", "video_codec": "av1", "bit_depth": 10,
                     "hdr": "Dolby Vision; HDR10+; HDR10"},
        [("audio", 2, "en", "truehd", 8, None, 0, 0), ("audio", 1, "es", "eac3", 6, 640000, 0, 1)],
        width=3840, height=1600, duration=10000.0)  # fmt: skip
    add(4, "video", {}, width=1280, height=720)
    add(5, "video", None, duration=50.0)
    add(6, "photo", None)

    # --- Uno solo: sus valores, tal cual; sus pistas, por tipo y número
    one = fetch_video_stats(db, [1])
    assert (one.count, one.read, one.duration_s, one.with_duration) == (1, 1, 8589.957, 1)
    assert one.value("container") == FieldValue(VALUE, ("matroska",))
    assert one.value("dimensions") == FieldValue(VALUE, (1916, 800))
    assert one.value("bit_depth") == FieldValue(VALUE, (10,)) and one.value("hdr") == FieldValue(EMPTY)
    assert set(one.fields) == set(FIELD_KEYS)
    assert [(t.kind, t.position) for t in one.tracks] == [("audio", 1), ("subtitle", 1), ("subtitle", 2)]
    audio = one.tracks_of("audio")[0]
    assert audio.present == 1 and audio.value("language") == FieldValue(VALUE, ("es",))
    assert audio.value("bitrate") == FieldValue(VALUE, (640000,))
    assert audio.value("profile") == FieldValue(EMPTY) and audio.value("title") == FieldValue(EMPTY)
    forced = one.tracks_of("subtitle")[0]
    assert forced.value("is_forced") == FieldValue(VALUE, (1,)) and set(forced.fields) == set(TRACK_COLUMNS)

    # --- Dos: lo común y «Varios»; la duración, sumada; una pista que solo tiene uno, «Varios»
    two = fetch_video_stats(db, [2, 1, 1])  # los repetidos no cuentan dos veces
    assert two.count == 2 and two.read == 2 and round(two.duration_s, 3) == 16390.429
    assert two.value("video_codec") == FieldValue(VALUE, ("hevc",))
    assert two.value("frame_rate") == FieldValue(VALUE, (23.976,))
    assert two.value("bit_depth").state == MIXED and two.value("dimensions").state == MIXED
    assert two.value("hdr") == FieldValue(EMPTY)  # los dos, SDR
    audio = two.tracks_of("audio")[0]
    assert audio.present == 2 and audio.value("codec") == FieldValue(VALUE, ("ac3",))
    assert audio.value("channels") == FieldValue(VALUE, (6,)) and audio.value("bitrate").state == MIXED
    first, second = two.tracks_of("subtitle")
    assert first.present == 2 and first.value("is_forced").state == MIXED
    assert first.value("language") == FieldValue(VALUE, ("es",))
    assert second.present == 1 and second.value("language").state == MIXED  # el 2 no la tiene

    # --- Las pistas, en su orden aunque se guarden en otro
    hdr = fetch_video_stats(db, [3])
    assert [(t.kind, t.position) for t in hdr.tracks] == [("audio", 1), ("audio", 2)]
    assert hdr.value("hdr") == FieldValue(VALUE, ("Dolby Vision; HDR10+; HDR10",))
    assert hdr.value("video_bitrate") == FieldValue(EMPTY) and hdr.tracks_of("subtitle") == ()

    # --- Sin datos técnicos (sin ffprobe): cuenta, pero no está leído
    unread = fetch_video_stats(db, [4])
    assert (unread.count, unread.read, unread.tracks) == (1, 0, ())
    assert unread.value("container") == FieldValue(EMPTY) and unread.duration_s is None
    assert unread.value("dimensions") == FieldValue(VALUE, (1280, 720))  # el tamaño, de ExifTool
    mixed = fetch_video_stats(db, [1, 4])
    assert mixed.read == 1 and mixed.value("container").state == MIXED
    assert mixed.tracks_of("audio")[0].value("language").state == MIXED

    # --- Lo que no es un vídeo leído se ignora; sin nada, vacío
    assert fetch_video_stats(db, [1, 5, 6, 999]) == one
    for nothing in ([], [5], [6], [999]):
        empty = fetch_video_stats(db, nothing)
        assert empty == VideoStats() and empty.value("container") == FieldValue(EMPTY), nothing

    # --- Muchos 'id' (más de los que caben en una consulta)
    assert fetch_video_stats(db, [*range(1000, 2500), 1, 2]) == fetch_video_stats(db, [1, 2])

    # --- La clase de resolución (VID 3.6): tamaños distintos de la misma clase, común
    assert one.resolution_class == FieldValue(VALUE, ("fhd",))
    assert two.value("dimensions").state == MIXED
    assert two.resolution_class == FieldValue(VALUE, ("fhd",))
    assert hdr.resolution_class == FieldValue(VALUE, ("uhd",))
    assert unread.resolution_class == FieldValue(VALUE, ("hd",))  # el tamaño, de ExifTool
    assert fetch_video_stats(db, [1, 3]).resolution_class.state == MIXED  # FHD y 4K
    db.execute("UPDATE media_items SET width = NULL WHERE id = 4")
    assert fetch_video_stats(db, [4]).resolution_class == FieldValue(EMPTY)
    assert fetch_video_stats(db, [1, 4]).resolution_class.state == MIXED  # uno, sin tamaño
    assert VideoStats().resolution_class == FieldValue(EMPTY)

    # === La ficha (VID 3.1b) =================================================
    def work(work_id: int, kind: str, title: str, year: int | None = None) -> None:
        db.execute(
            "INSERT INTO video_works(id, kind, title, year) VALUES (?, ?, ?, ?)",
            (work_id, kind, title, year),
        )

    def link(media_id: int, work_id: int, **columns: Any) -> None:
        """Enlaza el vídeo con su obra, con lo suyo en ella (temporada, episodio...)."""
        sets = "".join(f", {name} = ?" for name in columns)
        db.execute(
            f"UPDATE video_details SET work_id = ?{sets} WHERE media_id = ?",
            (work_id, *columns.values(), media_id),
        )

    work(1, "movie", "Skyfall", 2012)
    work(2, "series", "Breaking Bad", 2008)
    link(1, 1, edition="4K HDR")
    link(2, 2, season_number=1, episode_number=1, episode_title="Pilot")
    link(3, 2, season_number=1, episode_number=2, episode_end=3)
    # 4: un vídeo sin obra; 5: sin 'video_details' (sin leer); 6: una foto

    # --- Una película: lo de su obra y su versión; sin episodio ni parte
    movie = fetch_work_stats(db, [1])
    assert (movie.count, movie.with_work) == (1, 1) and set(movie.fields) == set(WORK_FIELD_KEYS)
    assert movie.value("title") == FieldValue(VALUE, ("Skyfall",))
    assert movie.value("kind") == FieldValue(VALUE, ("movie",))
    assert movie.value("year") == FieldValue(VALUE, (2012,))
    assert movie.value("edition") == FieldValue(VALUE, ("4K HDR",))
    assert movie.value("episode") == FieldValue(EMPTY) and movie.value("part") == FieldValue(EMPTY)

    # --- Un episodio: sus cuatro columnas en una tupla; uno doble, sin título
    pilot = fetch_work_stats(db, [2])
    assert pilot.value("episode") == FieldValue(VALUE, (1, 1, None, "Pilot")), pilot.value("episode")
    assert fetch_work_stats(db, [3]).value("episode") == FieldValue(VALUE, (1, 2, 3, None))

    # --- Dos episodios de la serie: la obra, común; el episodio, «Varios»
    series = fetch_work_stats(db, [2, 3, 2])  # los repetidos no cuentan dos veces
    assert (series.count, series.with_work) == (2, 2)
    assert series.value("title") == FieldValue(VALUE, ("Breaking Bad",))
    assert series.value("year") == FieldValue(VALUE, (2008,))
    assert series.value("episode").state == MIXED and series.value("edition") == FieldValue(EMPTY)

    # --- Una película y un episodio: todo «Varios» (la versión, solo uno la tiene)
    both = fetch_work_stats(db, [1, 2])
    assert all(both.value(key).state == MIXED for key in WORK_FIELD_KEYS if key != "part")
    assert both.value("part") == FieldValue(EMPTY)

    # --- Un vídeo sin obra: cuenta, sin valores; con uno con obra, «Varios»
    lone = fetch_work_stats(db, [4])
    assert (lone.count, lone.with_work) == (1, 0)
    assert all(lone.value(key) == FieldValue(EMPTY) for key in WORK_FIELD_KEYS)
    assert fetch_work_stats(db, [1, 4]).value("title").state == MIXED

    # --- Un vídeo sin leer cuenta (sin obra); lo demás se ignora; sin nada, vacío
    assert fetch_work_stats(db, [1, 5]).count == 2
    assert fetch_work_stats(db, [1, 6, 999]) == movie
    for nothing in ([], [6], [999]):
        assert fetch_work_stats(db, nothing) == WorkStats(), nothing
    assert fetch_work_stats(db, [*range(1000, 2500), 2, 3]) == series

    db.close()
    print("Autoprueba finalizada correctamente.")
