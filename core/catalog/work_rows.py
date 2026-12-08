"""Vista «Títulos» de Vídeo: una fila por obra (tarjeta agrupada, como los álbumes; VID 3.5).

Este módulo NO depende de Qt. 'fetch_work_rows' recibe la conexión SQLite como primer
parámetro (para 'CatalogDatabaseManager.execute_async') y solo lee.

Cada fila lleva las claves de 'media_queries.fetch_grid_rows' (lo que pinta una tarjeta, con
la obra en 'work') y las de su grupo:

    id                 el archivo que da la miniatura: el primero de la obra, en el orden de
                       abajo, que tiene miniatura (si ninguno la tiene, el primero)
    group_ids          los archivos de la obra, en ese orden: seleccionar la tarjeta es
                       seleccionarlos, y lo que se haga sobre ella va a todos
    group_count        cuántos son
    group_source       lo que muestra la cuadrícula al entrar en la obra: sus archivos
                       ('grid_source.work_source'); None si es uno solo (con doble clic se
                       abre en la vista individual)
    files_kind         qué son sus archivos, para los textos de la tarjeta: EPISODES (tiene
                       episodios), PARTS, VERSIONS, FILES (varios, de otra forma) o None (uno)
    episode_count      cuántos episodios (un archivo con dos, «S01E01E02», cuenta dos; dos
                       copias del mismo, uno); None si no tiene
    duration           la suma de lo que dura la obra: cada episodio y cada parte, una vez (de
                       sus versiones, la primera que tiene duración); None si no se sabe
    rating, flag, color_label, in_quick_selection
                       el valor común de sus archivos; si difieren, el de «ninguno» (0, 0,
                       None y 0), como en los álbumes
    el resto           (la obra, el tipo, la biblioteca, la disponibilidad...), los del
                       archivo de la miniatura

El orden de los archivos de una obra: los episodios por temporada y número (los especiales,
la temporada 0, al final); después, las partes por número; de las versiones de lo mismo,
primero la que no tiene marca. Lo demás, como en la cuadrícula.

Reglas (acordadas con el autor el 08/12/2026; docs/MOD_VIDEO.md §10.2, V28 y V29):
    - Los archivos son los del origen y el filtro, como en la cuadrícula: una obra cuenta
      solo los suyos que los cumplen.
    - Se agrupan por su obra ('video_details.work_id'). Lo que no tiene obra, en su propia
      fila, tal cual.
    - Las obras, en el orden del desplegable: cada una donde va su primer archivo.

Uso:
    rows = fetch_work_rows(conn, order, source, filters)   # en segundo plano
    rows[0]["work"].title, rows[0]["group_count"], rows[0]["files_kind"]

1.0.0 Primera versión (08/12/2026; docs/MOD_VIDEO.md, paso VID 3.5b).

Prueba rápida (desde la raíz del proyecto):
    python -m core.catalog.work_rows
"""

__version__ = "1.0.0"
__all__ = ["EPISODES", "FILES", "PARTS", "VERSIONS", "WORK_GROUPING", "fetch_work_rows"]

# Librerías estándar
import sqlite3
from collections.abc import Sequence
from typing import Any

# Módulos del proyecto
from core.catalog.grid_orders import NAME_ORDER, GridOrder
from core.catalog.grid_source import ALL_ITEMS, GridSource, work_source
from core.catalog.media_queries import fetch_grid_rows
from core.catalog.smart_rules import RuleSet
from core.catalog.video_works import FileWork

# La agrupación de la vista «Títulos» (la clave que usan el modelo y las vistas)
WORK_GROUPING = "work"

# Qué son los archivos de una obra ('files_kind')
EPISODES = "episodes"  # tiene episodios
PARTS = "parts"  # varias partes, una por archivo («CD1», «CD2»)
VERSIONS = "versions"  # varias versiones, una por archivo (la que no tiene marca, «4K HDR»)
FILES = "files"  # varios archivos, de otra forma (dos copias, partes con versiones...)

# Lo que vale una tarjeta cuyos archivos no coinciden en un dato («ninguno»)
_MIXED: dict[str, Any] = {"rating": 0, "flag": 0, "color_label": None, "in_quick_selection": 0}


def fetch_work_rows(
    conn: sqlite3.Connection,
    order: GridOrder = NAME_ORDER,
    source: GridSource = ALL_ITEMS,
    filters: Sequence[RuleSet] = (),
) -> list[dict[str, Any]]:
    """Una fila por obra entre lo que mostraría la cuadrícula (ver el docstring del módulo).

    Args:
        conn: Conexión (la pone el gestor de la base de datos).
        order: El orden del desplegable (el de los archivos: decide el de las obras).
        source: El origen elegido a la izquierda.
        filters: El filtro de la barra de filtros ('GridFilter.rule_sets()').

    Raises:
        TypeError, ValueError: Como 'fetch_grid_rows'.
    """
    groups: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for row in fetch_grid_rows(conn, order, source, filters):
        work = row.get("work")
        key = ("#", row["id"]) if work is None else ("work", work.work_id)
        groups.setdefault(key, []).append(row)  # en el orden de su primer archivo
    return [
        members[0] if kind == "#" else _work_row(work_id, members)
        for (kind, work_id), members in groups.items()
    ]


def _work_row(work_id: int, members: list[dict[str, Any]]) -> dict[str, Any]:
    """La fila de una obra: la del archivo de la miniatura, con los datos del grupo."""
    ordered = sorted(members, key=lambda row: _file_order(row["work"]))  # estable: la cuadrícula
    cover = next((row for row in ordered if row.get("thumbnail_status") == 1), ordered[0])
    works: list[FileWork] = [row["work"] for row in ordered]
    episodes = {
        (work.season, number)
        for work in works
        if work.season is not None and work.episode is not None
        for number in range(work.episode, max(work.episode, work.episode_end or 0) + 1)
    }

    work_row = dict(cover)
    work_row.update(
        group_ids=tuple(row["id"] for row in ordered),
        group_count=len(ordered),
        group_source=work_source(work_id) if len(ordered) > 1 else None,
        files_kind=_files_kind(works, bool(episodes)),
        episode_count=len(episodes) or None,
        duration=_total_duration(ordered),
        has_location=False,
        track_overview=None,
    )
    for field, mixed in _MIXED.items():
        values = {row.get(field) for row in ordered}
        work_row[field] = values.pop() if len(values) == 1 else mixed
    return work_row


def _file_order(work: FileWork) -> tuple[Any, ...]:
    """El orden de los archivos dentro de su obra (ver el docstring del módulo)."""
    return (
        work.season is None, work.season == 0, work.season or 0, work.episode or 0,
        work.part is None, work.part or 0, work.edition is not None,
    )  # fmt: skip


def _segment(work: FileWork) -> tuple[Any, ...]:
    """Lo que tiene el archivo de su obra (un episodio, una parte, la obra entera): dos
    archivos con lo mismo son versiones o copias, y su duración cuenta una vez."""
    return (work.season, work.episode, work.episode_end, work.part)


def _files_kind(works: list[FileWork], has_episodes: bool) -> str | None:
    """Qué son los archivos de la obra ('files_kind'; ver el docstring del módulo)."""
    if has_episodes:
        return EPISODES
    if len(works) == 1:
        return None
    if all(work.part is not None for work in works) and len({w.part for w in works}) == len(works):
        return PARTS
    if all(work.part is None for work in works) and len({w.edition for w in works}) == len(works):
        return VERSIONS
    return FILES


def _total_duration(ordered: list[dict[str, Any]]) -> float | None:
    """Lo que dura la obra: cada episodio y cada parte, una vez (de sus versiones o sus
    copias, la primera que tiene duración); None si no se sabe de ninguno."""
    durations: dict[tuple[Any, ...], float] = {}
    for row in ordered:
        duration = row.get("duration")
        if duration is not None:
            durations.setdefault(_segment(row["work"]), duration)
    return sum(durations.values()) if durations else None


if __name__ == "__main__":
    # Autoprueba con una base de datos en memoria.
    # Ejecutar desde la raíz del proyecto:  python -m core.catalog.work_rows
    from core.catalog.catalog_schema import apply_migrations, configure_connection
    from core.catalog.grid_orders import GridOrder as Order
    from core.catalog.grid_source import library_source
    from core.catalog.media_queries import source_condition
    from core.catalog.smart_rules import MATCH_ALL, Rule
    from core.video.kinds import MOVIE, SERIES

    db = sqlite3.connect(":memory:")
    configure_connection(db)
    apply_migrations(db)
    db.execute("INSERT INTO storage_locations(name, absolute_path) VALUES ('V', '/tmp/v')")

    def work(title: str, kind: str = MOVIE, year: int | None = None) -> int:
        return db.execute(
            "INSERT INTO video_works(kind, title, year) VALUES (?, ?, ?)", (kind, title, year)
        ).lastrowid

    def video(name: str, work_id: int | None, *, season: int | None = None,
              episode: int | None = None, episode_end: int | None = None,
              part: int | None = None, edition: str | None = None, duration: float | None = 100.0,
              thumbnail: int = 1, rating: int = 0) -> int:  # fmt: skip
        media_id = db.execute(
            "INSERT INTO media_items(storage_location_id, relative_path, file_name, title, "
            "file_extension, media_type, mime_type, file_size, file_mtime_ns, library, rating, "
            "thumbnail_status, duration) "
            "VALUES (1, ?, ?, ?, 'mkv', 'video', 'video/x-matroska', 1, 1, 'video', ?, ?, ?)",
            (name, name, name, rating, thumbnail, duration),
        ).lastrowid
        db.execute(
            "INSERT INTO video_details(media_id, work_id, season_number, episode_number, "
            "episode_end, part_number, edition) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (media_id, work_id, season, episode, episode_end, part, edition),
        )
        return media_id

    # Una serie: los episodios desordenados en la cuadrícula (por nombre), uno doble, un
    # especial, dos copias del mismo episodio y el primero sin miniatura
    lucky = work("Lucky", SERIES)
    l_special = video("a Lucky especial.mkv", lucky, season=0, episode=1, duration=50.0)
    l_s2 = video("b Lucky 2x01.mkv", lucky, season=2, episode=1, duration=40.0)
    l_s1e1 = video("c Lucky 1x01.mkv", lucky, season=1, episode=1, thumbnail=0, duration=30.0)
    l_s1e1_hd = video("d Lucky 1x01 HD.mkv", lucky, season=1, episode=1, edition="HD",
                      duration=31.0)  # fmt: skip
    l_s1e2 = video("e Lucky 1x02-03.mkv", lucky, season=1, episode=2, episode_end=3,
                   duration=60.0)  # fmt: skip
    # Una película con dos versiones (la de la marca, delante en la cuadrícula)
    padrino = work("El Padrino 1")
    p_4k = video("f El Padrino 1 - 4K HDR.mkv", padrino, edition="4K HDR", rating=5)
    p_plain = video("g El Padrino 1.mkv", padrino, rating=5, duration=None)
    # Una película en dos partes, una sola, dos copias y un vídeo sin obra
    ben_hur = work("Ben-Hur", year=1959)
    b2 = video("h Ben-Hur CD2.avi", ben_hur, part=2, duration=70.0)
    b1 = video("i Ben-Hur CD1.avi", ben_hur, part=1, duration=80.0)
    faro = work("El Faro", year=2020)
    f1 = video("j El Faro.mkv", faro)
    copies = work("Copias")
    c1 = video("k Copias.mkv", copies)
    c2 = video("l Copias.mkv", copies)
    loose = video("m suelto.mkv", None)
    videos = library_source("video")

    rows = fetch_work_rows(db, NAME_ORDER, videos)
    assert [r["id"] for r in rows] == [l_s1e1_hd, p_plain, b1, f1, c1, loose], rows
    series, movie, parts, single, twins, alone = rows

    # La serie: en la posición de su primer archivo (el especial); los episodios por
    # temporada y número, el especial al final; la miniatura, la del primero que la tiene
    assert series["group_ids"] == (l_s1e1, l_s1e1_hd, l_s1e2, l_s2, l_special)
    assert series["work"].title == "Lucky" and series["group_count"] == 5
    assert series["files_kind"] == EPISODES
    # Episodios: 1x01 (dos copias, uno), 1x02-03 (dos), 2x01 y el especial: cinco
    assert series["episode_count"] == 5, series["episode_count"]
    # Lo que dura: cada episodio una vez (de las dos copias del 1x01, la primera)
    assert series["duration"] == 30.0 + 60.0 + 40.0 + 50.0, series["duration"]
    assert series["group_source"] == work_source(lucky)

    # Las versiones: primero la que no tiene marca, que da la miniatura; dura lo que la
    # primera que tiene duración (la otra no la tiene); el valor común de sus archivos
    assert movie["group_ids"] == (p_plain, p_4k) and movie["files_kind"] == VERSIONS
    assert movie["duration"] == 100.0 and movie["episode_count"] is None
    assert movie["rating"] == 5 and movie["has_location"] is False

    # Las partes, por número; su duración, la suma
    assert parts["group_ids"] == (b1, b2) and parts["files_kind"] == PARTS
    assert parts["duration"] == 150.0 and parts["id"] == b1

    # Un archivo: también una fila de obra, pero sin origen (doble clic: la vista individual)
    assert single["group_ids"] == (f1,) and single["group_source"] is None
    assert single["files_kind"] is None and single["duration"] == 100.0
    # Dos copias: «archivos»; lo que no tiene obra, su propia fila, tal cual
    assert twins["group_ids"] == (c1, c2) and twins["files_kind"] == FILES
    assert twins["duration"] == 100.0
    assert alone["id"] == loose and "group_ids" not in alone

    # El origen de cada obra muestra sus archivos
    for row in rows[:-1]:
        if row["group_source"] is not None:
            where, params = source_condition(row["group_source"])
            query = f"SELECT m.id FROM media_items AS m WHERE {where}"
            found = {media_id for (media_id,) in db.execute(query, params)}
            assert found == set(row["group_ids"]), (row["work"].title, found)

    # Valores que difieren: «ninguno»
    db.execute("UPDATE media_items SET rating = 3 WHERE id = ?", (b2,))
    assert fetch_work_rows(db, NAME_ORDER, videos)[2]["rating"] == 0

    # El orden del desplegable: por nombre hacia abajo, el suelto primero y la serie al final
    backwards = fetch_work_rows(db, Order("file_name", descending=True), videos)
    assert backwards[0]["id"] == loose and backwards[-1]["work"].title == "Lucky"

    # Con un filtro, solo sus archivos: de la serie, los de una estrella o más
    db.execute("UPDATE media_items SET rating = 1 WHERE id IN (?, ?)", (l_s2, l_special))
    rated = (RuleSet(MATCH_ALL, (Rule("rating", "gte", 1),)),)
    filtered = fetch_work_rows(db, NAME_ORDER, videos, rated)
    lucky_row = next(r for r in filtered if r["work"].title == "Lucky")
    assert lucky_row["group_ids"] == (l_s2, l_special) and lucky_row["episode_count"] == 2
    assert lucky_row["id"] == l_s2
    # Sin nada, ninguna fila
    none = (RuleSet(MATCH_ALL, (Rule("rating", "eq", 4),)),)
    assert fetch_work_rows(db, NAME_ORDER, videos, none) == []
    print("Autoprueba finalizada correctamente.")
