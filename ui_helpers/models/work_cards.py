"""Los textos de la tarjeta de una obra (vista «Títulos» de Vídeo; VID 3.5).

Este módulo NO depende de Qt: recibe la fila de una obra ('core/catalog/work_rows.py') y
devuelve sus textos. Lo usa el modelo de la cuadrícula ('MediaGridModel') para los roles de
una tarjeta agrupada, como los de un álbum ('album_cards.py'):

    card_name(row)      el título de la obra, en la banda       «El Padrino 1», «Lucky»
    card_label(row)     la insignia, en lugar de la duración    «18 episodios» o «2:55:10»
    card_count(row)     la segunda, a la derecha de la primera  «2» (varias versiones)
    card_tooltip(row)   el texto emergente                      «El Padrino 1 · Película ·
                                                                 2 versiones · 2:55:10»

Decidido por el autor el 08/12/2026 (docs/MOD_VIDEO.md §10.2, V29): todas las tarjetas de
«Títulos» son iguales, tenga la obra uno o varios archivos. En la banda, solo el título (sin
la versión ni el año); en la insignia, cuántos episodios tiene una serie y, si no tiene, lo
que dura (la suma de sus partes; de sus versiones, una) y, desde el 09/12/2026, si tiene
varias versiones, partes o archivos, a su derecha, otra insignia con cuántos son, solo el
número («2»; las series, solo sus episodios). El texto emergente, igual para todas: el
título con el año, el tipo, lo que son sus archivos si son varios («2 versiones», «2
partes», «2 archivos») o sus episodios, y lo que dura.

1.1.0 'card_count': la segunda insignia, cuántos archivos tiene una obra con varias
      versiones, partes o archivos («2»; pedido por el autor el 09/12/2026).
1.0.0 Primera versión (08/12/2026; docs/MOD_VIDEO.md, paso VID 3.5b).

Prueba rápida (desde la raíz del proyecto):
    python -m ui_helpers.models.work_cards
"""

__version__ = "1.1.0"
__all__ = ["card_count", "card_label", "card_name", "card_tooltip"]

# Librerías estándar
from collections.abc import Mapping
from typing import Any

# Módulos del proyecto
from core.catalog.work_rows import EPISODES, FILES, PARTS, VERSIONS
from core.video.kinds import kind_label
from ui_helpers.inspector.formatting import format_count, format_duration

_SEPARATOR = " · "

# Lo que son los archivos de una obra, en singular y en plural ('work_rows.files_kind')
_COUNT_TEXTS: dict[str, tuple[str, str]] = {
    EPISODES: ("episodio", "episodios"),
    PARTS: ("parte", "partes"),
    VERSIONS: ("versión", "versiones"),
    FILES: ("archivo", "archivos"),
}


def card_name(row: Mapping[str, Any]) -> str:
    """El título de la obra (sin título, que no debería pasar, el nombre del archivo)."""
    work = row.get("work")
    return (work.title if work is not None else "") or str(row.get("file_name") or "")


def card_label(row: Mapping[str, Any]) -> str:
    """La insignia: «18 episodios», «1 episodio»; sin episodios, lo que dura («2:55:10»;
    vacío si no se sabe: la tarjeta va sin insignia)."""
    if row.get("files_kind") == EPISODES:
        return _count_text(EPISODES, int(row.get("episode_count") or 0))
    return format_duration(row.get("duration"))


def card_count(row: Mapping[str, Any]) -> str:
    """La segunda insignia, a la derecha de la duración: cuántos archivos tiene una obra
    con varias versiones, partes o archivos, solo el número («2»; lo que son, en el texto
    emergente). Vacío con un archivo y en las series (sus episodios ya van en
    'card_label')."""
    if row.get("files_kind") in (PARTS, VERSIONS, FILES):
        return format_count(int(row.get("group_count") or 0))
    return ""


def card_tooltip(row: Mapping[str, Any]) -> str:
    """El título con el año, el tipo, sus episodios o lo que son sus archivos si son varios,
    y lo que dura: «Manhunt Unabomber · Serie · 18 episodios · 7:45:12», «El Faro (2020) ·
    Película · 1:39:50» (lo que no tiene, no sale)."""
    work = row.get("work")
    title = card_name(row)
    if work is not None and work.year is not None:
        title = f"{title} ({work.year})"
    parts = [title]
    if work is not None and kind_label(work.kind):
        parts.append(kind_label(work.kind))
    files_kind = row.get("files_kind")
    if files_kind == EPISODES:
        parts.append(_count_text(EPISODES, int(row.get("episode_count") or 0)))
    elif files_kind in _COUNT_TEXTS:
        parts.append(_count_text(files_kind, int(row.get("group_count") or 0)))
    duration = format_duration(row.get("duration"))
    if duration:
        parts.append(duration)
    return _SEPARATOR.join(parts)


def _count_text(files_kind: str, count: int) -> str:
    """«1 episodio», «18 episodios», «1.204 episodios» (con punto de miles)."""
    singular, plural = _COUNT_TEXTS[files_kind]
    return f"1 {singular}" if count == 1 else f"{format_count(count)} {plural}"


if __name__ == "__main__":
    # Autoprueba (sin Qt). Ejecutar desde la raíz:  python -m ui_helpers.models.work_cards
    from core.catalog.video_works import FileWork
    from core.video.kinds import DOCUMENTARY, MOVIE, SERIES

    # Una película de un archivo: la insignia, lo que dura; el texto, con el año
    faro = {"work": FileWork(1, MOVIE, "El Faro", 2020), "files_kind": None, "group_count": 1,
            "duration": 5990.0, "file_name": "El Faro (2020).avi"}  # fmt: skip
    assert card_name(faro) == "El Faro" and card_label(faro) == "1:39:50", card_label(faro)
    assert card_tooltip(faro) == "El Faro (2020) · Película · 1:39:50", card_tooltip(faro)
    assert card_count(faro) == ""  # un archivo: sin la segunda insignia

    # Dos versiones (sin año): la tarjeta, solo con el título; las versiones, en el texto
    padrino = {"work": FileWork(2, MOVIE, "El Padrino 1", edition="4K HDR"),
               "files_kind": VERSIONS, "group_count": 2, "duration": 10510.0}  # fmt: skip
    assert card_name(padrino) == "El Padrino 1" and card_label(padrino) == "2:55:10"
    assert card_tooltip(padrino) == "El Padrino 1 · Película · 2 versiones · 2:55:10"
    assert card_count(padrino) == "2"  # a la derecha de la duración

    # Una serie: la insignia, sus episodios (no sus archivos)
    manhunt = {"work": FileWork(3, SERIES, "Manhunt Unabomber", season=1, episode=1),
               "files_kind": EPISODES, "group_count": 17, "episode_count": 18,
               "duration": 27912.0}  # fmt: skip
    assert card_name(manhunt) == "Manhunt Unabomber" and card_label(manhunt) == "18 episodios"
    assert card_count(manhunt) == ""  # sus episodios ya van en la primera
    assert card_tooltip(manhunt) == "Manhunt Unabomber · Serie · 18 episodios · 7:45:12"
    one = dict(manhunt, episode_count=1, duration=None)
    assert card_label(one) == "1 episodio"
    assert card_tooltip(one) == "Manhunt Unabomber · Serie · 1 episodio", card_tooltip(one)
    many = dict(manhunt, episode_count=1204)
    assert card_label(many) == "1.204 episodios"

    # Partes y archivos; sin duración, sin insignia; otro tipo, su texto
    ben_hur = {"work": FileWork(4, MOVIE, "Ben-Hur", 1959, part=1), "files_kind": PARTS,
               "group_count": 2, "duration": 13340.0}  # fmt: skip
    assert card_tooltip(ben_hur) == "Ben-Hur (1959) · Película · 2 partes · 3:42:20"
    assert card_count(ben_hur) == "2"
    copies = {"work": FileWork(5, DOCUMENTARY, "Cosmos"), "files_kind": FILES,
              "group_count": 3, "duration": None}  # fmt: skip
    assert card_label(copies) == "" and card_tooltip(copies) == "Cosmos · Documental · 3 archivos"
    assert card_count(copies) == "3"  # sin duración, solo el número
    assert card_count(dict(copies, group_count=1204)) == "1.204"
    # Sin título (no debería pasar), el nombre del archivo
    assert card_name({"work": FileWork(6, MOVIE, ""), "file_name": "x.mkv"}) == "x.mkv"
    print("Autoprueba finalizada correctamente.")
